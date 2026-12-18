"""Market coverage diagnostics. Do not pool archived scores into new research."""
import json
import numpy as np
import pandas as pd
import statsmodels.api as sm
from src.utils.core import ROOT, AUDIT, KEY, TABLES, EVENTS, save, require, strings, digest


def daily_car(panel, start, end, factors=(), estimation=(-250,-30)):
    """One security, independently verified relative trading days. Arithmetic CAR in decimals.
    For factor models factors include excess market, not raw market. Input returns include delisting adjustment."""
    require(panel.t.is_unique and end>=start and estimation[1]<start,'Ambiguous trading windows')
    p=panel.set_index('t')
    test=p.loc[list(range(start,end+1))]
    if not factors:
        require(np.isfinite(test[['ret','market']]).all().all(),'Missing returns')
        return (test.ret-test.market).sum()
    train=p.loc[list(range(estimation[0],estimation[1]+1))]
    fields=['ret','rf',*factors]
    require(np.isfinite(pd.concat([test,train])[fields]).all().all(),'Incomplete factor panel')
    x=sm.add_constant(train[list(factors)],has_constant='add')
    require(len(x)>x.shape[1] and np.linalg.matrix_rank(x)==x.shape[1],'Factor rank')
    fit=sm.OLS(train.ret-train.rf,x).fit()
    expected=fit.predict(sm.add_constant(test[list(factors)],has_constant='add'))
    return (test.ret-test.rf-expected).sum()


def run():
    c=strings(ROOT/'data/reference/car_data.csv').rename(columns={'FILE_DATE':'notice_date'})
    d=strings(EVENTS)
    key=['gvkey','notice_date']
    require(not c.duplicated(key).any(),'CAR key collision')
    cols=[s for s in c if s.startswith('car_neg')]
    for col in cols:
        c[col]=pd.to_numeric(c[col].replace('',np.nan),errors='raise')
    c['car_available']=c.car_neg1to1_v.notna()
    c['security_code_match']=c.cusip.ne('')&c.cusip8.eq(c.cusip)
    rows=[]
    for col in cols:
        x=c[col].dropna()
        rows.append([col,len(x),len(c)-len(x),x.mean(),x.median(),x.std(),x.min(),x.max()])
    save(pd.DataFrame(rows,columns='archived_window n missing mean median sd min max'.split()),TABLES/'17_archived_windows.csv')
    # Limit linkage to unique exact source keys. No fabricated leading zeroes or inferred periods.
    d['ambiguous']=d.duplicated(key,keep=False)
    e=d.loc[~d.ambiguous].merge(c[key+['permno','date','security_code_match','car_available','cusip8','delay_days']],
        how='left',on=key,suffixes=('','_car'),validate='one_to_one',indicator=True)
    e['link_status']=np.select([e._merge.eq('left_only'),e.cusip8.ne(e.cusip8_car),
        pd.to_numeric(e.delay_days,errors='coerce').ne(pd.to_numeric(e.provided_delay)),e.car_available.eq(True)],
        ['no_archive','identifier_conflict','delay_conflict','archived_car'],'archived_missing')
    e=pd.concat([e,d.loc[d.ambiguous].assign(link_status='ambiguous_source')],ignore_index=True)
    require(e[KEY].is_unique and len(e)==len(d),'Market audit row loss')
    e['days_to_report']=pd.to_numeric(e.provisional_resolution_days)
    # Calendar-day screen is a lower bound on possible trading-window contamination.
    for w in (1,2,5,10,20,30):
        e[f'report_within_{w}_calendar']=e.days_to_report.between(0,w)
    e['word_count']=pd.to_numeric(e.word_count,errors='coerce')
    e['repeat_filer']=pd.to_numeric(e.repeat_filer)
    e['recorded_delay']=pd.to_numeric(e.provided_delay)
    settings=[k for k in e if k.startswith('report_within')]
    save(e[[KEY,'link_status','permno','date','security_code_match','car_available','days_to_report',*settings]],AUDIT/'17_links.csv')
    selection=e.groupby('link_status').agg(rows=(KEY,'size'),firms=('gvkey','nunique'),median_words=('word_count','median'),
        mean_delay=('recorded_delay','mean'),median_delay=('recorded_delay','median'),repeat_share=('repeat_filer','mean'),
        **{k:(k,'sum') for k in settings}).reset_index()
    save(selection,TABLES/'17_selection.csv')
    save(e.groupby(['notice_year','ff12','link_status']).size().rename('n').reset_index(),TABLES/'17_coverage.csv')
    have=c.permno.ne('')
    summary=dict(archive_n=len(c),permno=int(have.sum()),date_equal=int(c.date.eq(c.notice_date).sum()),
        exact_security_code=int(c.security_code_match.sum()),firm_multi_permno=int(c.loc[have].groupby('gvkey').permno.nunique().gt(1).sum()),
        permno_multi_firm=int(c.loc[have].groupby('permno').gvkey.nunique().gt(1).sum()),
        archived_one=int(c.car_available.sum()),archived_five=int(c.car_neg5to5_v.notna().sum()),
        populated_daily_return=int(c.ret.ne('').sum()),verified_panel=False,independent_car='BLOCKED_DATA_REQUIRED',
        event_types=['NT announcement','commitment revision','regulatory breach','commitment breach','annual filing'],
        selection=selection.set_index('link_status').rows.to_dict())
    from src.utils.archives import locations
    cfg=locations(ROOT)
    prior=ROOT/cfg['canonical']/'data/processed/data_with_trust_score.csv'
    if prior.exists() and prior.with_name('clean_data.csv').exists():
        legacy=strings(prior)
        # Forensic archive bridge only. Validate shared fields, never assign an SEC event.
        bridge=['gvkey','year','delay_days','PART2_B_CHECK']
        clean=strings(prior.with_name('clean_data.csv'))
        clean['notice_date']=pd.to_datetime(clean.FILE_DATE,format='%m/%d/%Y').dt.strftime('%Y-%m-%d')
        legacy=legacy.merge(clean[bridge+['notice_date']],on=bridge,validate='one_to_one')
        # Detect why a superficially unique firm-year would create false agreement.
        conflict=c[bridge+['notice_date']].merge(clean[bridge+['notice_date']],on=['gvkey','year'],
            suffixes=('_car','_clean'),validate='one_to_one',how='outer',indicator=True)
        conflict=conflict.loc[conflict.notice_date_car.ne(conflict.notice_date_clean)]
        save(conflict,AUDIT/'17_archive_date_conflicts.csv')
        summary['legacy_date_conflicts']=len(conflict)
        comp=c.merge(legacy,on=bridge+['notice_date'],suffixes=('_car','_master'),validate='one_to_one')
        summary.update(legacy_sha256=digest(prior),legacy_matched=len(comp))
        for term in ['Trust_Score_EW','CREDIBILITY','TIMELINESS','TRANSPARENCY','INTEGRITY','CONSISTENCY']:
            u,v=[pd.to_numeric(comp[term+'_'+s],errors='coerce') for s in ['car','master']]
            summary[term+'_different']=int((~np.isclose(u,v,rtol=0,atol=1e-6,equal_nan=True)).sum())
    save(summary,AUDIT/'17_market.json')
    print(summary)
