"""Ordinary domestic schedules and explicitly provisional labels."""
from .base import *
from datetime import date,timedelta
from functools import lru_cache
from src.data.calendar_review import holidays
from src.data.timing import annual_deadlines
from collections import Counter
CLOSURES=set(holidays())
DAY=timedelta(days=1)
def roll(d):
    while d.weekday()>4 or d in CLOSURES:d+=DAY
    return d
def term(period,category):
    if category=='large' and period>=date(2006,12,15):return 60
    if category!='regular' and period>=date(2003,12,15):return 75
    return 90
@lru_cache(None)
def calendar(p,n):
    nominal=p+DAY*n;due=roll(nominal)
    return nominal,due,roll(due+DAY),roll(due+15*DAY)
def conditional(due,notice,eligible):
    return roll(due+15*DAY) if eligible is True and notice<=roll(due+DAY) else None
def historical(d):
    out=[]
    for _,g in d.sort_values(['notice_date',KEY]).groupby('gvkey',sort=False):
        past=[]
        for r in g.itertuples():
            visible=[v for v in past if r.gvkey and v.notice_date<r.notice_date and v.report_period<r.report_period and v.report_period<=v.notice_date]
            matured=[v for v in visible if v.provided_actual_date<r.notice_date and v.provided_actual_date>=v.notice_date]
            periods=Counter(v.report_period for v in visible);dates=Counter(v.provided_actual_date for v in matured)
            known=[v for v in matured if v.main and periods[v.report_period]==1 and dates[v.provided_actual_date]==1]
            known.sort(key=lambda v:v.notice_date)
            out.append({KEY:getattr(r,KEY),'prior_count':len(periods),'prior_known':len(known),'prior_open':len(periods)-len(known),
                'prior_last':int(known[-1].late) if known else None,'prior_delay':np.mean([v.days_ordinary for v in known]) if known else None,
                'prior_last_date':max((v.provided_actual_date for v in known),default=''),
                'T':1-np.mean([v.late for v in known]) if known else None,
                'T_lag':1-np.mean([v.late for v in known[:-1]]) if len(known)>1 else None})
            past.append(r)
    x=d.merge(pd.DataFrame(out),on=KEY,validate='1:1')
    require((x.prior_last_date<x.notice_date).all() and x.loc[x.prior_known==0,'T'].isna().all(),'history clock')
    return x
def labels():
    d=base().merge(read(ROOT/'output/historical/historical_disposition.csv')[[KEY,'historical_status']],on=KEY,validate='1:1')
    sec=read(AUD/'verification/sec_candidates.csv')
    require(sec.form.eq('NT 10-K').all() and not sec.duplicated(['cik','accession']).any(),'SEC keys')
    lead=read(N/'private/links.csv')[[KEY,'cik','accession']]
    s1=read(S/'private/sample_panel.csv')
    source=sec[['cik','accession','period','filed','original_filed','metadata_pair','original_count','annual_amendments','transitions','reviewed_followup','verified_original']].merge(
        s1[['cik','accession','pair_screen','candidate_actual','status_candidate','regulatory_box']],how='left',on=['cik','accession'],validate='1:1')
    save(source,'SEC_population',True)
    save(source.groupby(['original_count','metadata_pair','verified_original','reviewed_followup']).size().reset_index(name='n'),'SEC_coverage')
    d=d.merge(lead.merge(source,on=['cik','accession'],how='left',validate='m:1'),on=KEY,validate='1:1')
    rows=[]
    for r in d.itertuples():
        p,nt,act=map(date.fromisoformat,[r.report_period,r.notice_date,r.provided_actual_date])
        n=int(r.DeadlineDays)
        nominal,due,by,end=calendar(p,n)
        require(nominal.isoformat()==r.provided_deadline and (act-nominal).days==int(r.provided_delay),'supplied dates inconsistent')
        scenarios={term(p,k) for k in ('regular','accelerated','large')}
        if r.AC_FORM_FKEY.startswith('10KSB'):scenarios={90}
        plausible=[j for j in scenarios if calendar(p,j)[1]<=nt<=calendar(p,j)[2]]
        inferred=plausible[0] if len(plausible)==1 and n!=plausible[0] else None
        valid=r.annual_class in ('ordinary','historical') and p<=nt<=act and r.gvkey!=''
        relief=date(2020,3,1)<=due<=date(2020,7,1)
        clash=r.metadata_pair=='True' and r.original_filed!=r.provided_actual_date
        screen=valid and n in scenarios and act>=due and not relief and not clash
        main=screen and nt<=by and r.PART2_B_CHECK=='1'
        rows.append(dict(nominal=nominal,ordinary=due,notice_limit=by,conditional_end=end,days_ordinary=(act-due).days,
            days_conditional=(act-end).days,duration=(act-nt).days,late=int(act>end),old=int((act-nominal).days>15),
            notice_timely=nt<=by,notice_early=nt<due,assumed_B=r.PART2_B_CHECK=='1',schedule_supported=n in scenarios,
            inferred_days=inferred,inferred_late=int(act>calendar(p,inferred or n)[3]),regime_sensitive=len({act>calendar(p,j)[3] for j in scenarios})>1,
            holiday_shift=nominal!=due,extension_roll=end!=due+15*DAY,relief_window=relief,original_supplied=valid,
            SEC_lead=r.metadata_pair=='True',SEC_disagree=clash,sec_pair=r.pair_screen=='True',screen=screen,main=main,
            applicable_deadline='',days_applicable=None,extension_miss=None,verified_actual='',unresolved=True,
            confidence='paired documents provisional' if r.pair_screen=='True' else 'metadata provisional' if r.metadata_pair=='True' else 'supplied only',
            eligibility='unverified',label_source='10_events and historical calendar scenario'))
    d=pd.concat([d,pd.DataFrame(rows)],axis=1)
    d=historical(d)
    keep=[KEY,'gvkey','notice_date','report_period','provided_deadline','provided_actual_date','AC_FORM_FKEY','DeadlineDays','historical_status',
          'cik','accession','original_filed','candidate_actual','status_candidate','regulatory_box',*rows[0].keys(),'prior_count','prior_known','prior_open','prior_last_date','prior_delay','prior_last','T','T_lag']
    save(d[keep],'labels',True)
    save(d[d.inferred_days.notna()][keep],'inference_review',True)
    save(d.groupby(['historical_status','confidence','main','old','late','inferred_late']).size().reset_index(name='n'),'label_transitions')
    save(d.loc[d.inferred_days.notna()].groupby(['historical_status','inferred_days','SEC_lead','SEC_disagree','sec_pair','status_candidate'],dropna=False).size().reset_index(name='n'),'inference_checks')
    summaries=[];audit=[]
    for name,g in [('all',d),('archive',d[d.historical_status=='retained']),('main',d[d.main]),('assumed',d[d.screen])]:
        summaries.append(dict(scope=name,n=len(g),original=g.old.sum(),rolled=g.late.sum(),inferred_count=g.inferred_days.count(),
            rolled_with_inference=g.inferred_late.sum(),became_on_time=((g.old==1)&(g.late==0)).sum(),became_late=((g.old==0)&(g.late==1)).sum(),
            metadata_pairs=g.SEC_lead.sum(),document_pairs=g.sec_pair.sum(),future_financial_period=(g.financial_period>g.notice_date).sum(),
            future_latest_notice=(g.latest_notice>g.notice_date).sum(),after_status=(g.accel_period>g.notice_date).sum(),verified=0))
        for k in ['holiday_shift','extension_roll','notice_early','notice_timely','assumed_B','schedule_supported','regime_sensitive','relief_window','original_supplied','SEC_disagree','screen','main']:
            audit.append(dict(scope=name,test=k,yes=g[k].sum(),no=(~g[k]).sum()))
    save(summaries,'label_counts');save(audit,'label_errors')
    save(d.groupby('notice_year').agg(n=(KEY,'size'),main=('main','sum'),proxy=('old','sum'),rolled=('late','sum'),known_history=('T','count')).reset_index(),'year_flow')
    fields=d.columns.tolist()
    financial=fields[fields.index('at'):fields.index('cyear')]
    save([dict(variable=f,populated=int(d[f].ne('').sum()),later_linked_period=int((d[f].ne('')&(d.financial_period>d.notice_date)).sum()),
        period_scope='linked row only, lag origin unresolved' if f.startswith('lag_') else 'linked financial row',
        original_public_time='unverified',accession_status='unverified',mapping='unreviewed',restatement='unknown',units_currency='unverified',
        denominator='unverified',authorized_for_prediction=False) for f in financial],'financial_audit')
    print(pd.DataFrame(summaries).to_string(index=False))
if __name__=='__main__':labels()

