"""Private linkage, support and evidence gates."""
from study.evidence import read,table,A,T,P,ROOT,BASE,K,require,np,pd,json,digest
from src.utils.core import KEY
from src.econometrics.survival import risk_cohort
from src.market.verified import calculate,bundle
from src.features.primary import anniversary
from datetime import date
import zipfile
def finance():
    d=read(ROOT/'data/interim/05_public_facts.csv').rename(columns={'notice_accession':'accession'})
    e=read(BASE/'private/checked_fields.csv')
    q=d.merge(e,on=K+['field'],validate='1:1')
    require(len(q)==len(e)==len(d),'fact join')
    q=q[q.reason=='source_clock_value'].copy()
    require(q.unit.eq('USD').all() and (q.period==q.period_end).all() and (q.selected_filed<q.notice_filed).all(),'clock')
    q['age']=(pd.to_datetime(q.notice_period)-pd.to_datetime(q.period_end)).dt.days
    q['prior_year']=q.age.between(335,395)
    q['reissued']=pd.to_numeric(q.versions).gt(1)
    q['revision']=pd.to_numeric(q.original_value,errors='coerce').sub(pd.to_numeric(q.value)).abs().gt(0)
    q['amended']=q.selected_form.str.endswith('/A')
    summary=q.groupby(['field','unit']).agg(n=('value','size'),prior_year=('prior_year','sum'),reissued=('reissued','sum'),
                        differing_value=('revision','sum'),amended=('amended','sum')).reset_index()
    table(summary,'vintages')
    f=read(BASE/'private/finance.csv')
    for k in ['screen_assets','screen_net_income','screen_roa']:
        f[k]=pd.to_numeric(f[k],errors='coerce')
    f=f.dropna(subset=['screen_roa'])
    require(np.allclose(f.screen_roa,f.screen_net_income/f.screen_assets),'denomination')
    tags=q[q.field.isin(['assets','net_income'])].copy()
    a=tags.groupby(K).agg(fields=('field','size'),releases=('release','nunique'),ends=('period','nunique'),
        lag_ok=('prior_year','all'),revised=('revision','any'),amended=('amended','any'),reissued=('reissued','any')).reset_index()
    f=f.merge(a,on=K,validate='1:1',how='left')
    require(f.fields.eq(2).all() and f.releases.eq(1).all() and f.ends.eq(1).all(),'mismatched ratios')
    f['over10']=f.screen_roa.abs().gt(10);f['over1000']=f.screen_roa.abs().gt(1000)
    f['assets_band']=pd.cut(f.screen_assets,[0,1000,1000000,1e20],labels=['up to USD 1000','USD 1000 to 1m','above USD 1m'])
    table(f.groupby('assets_band',observed=True).agg(n=('over10','size'),over10=('over10','sum'),over1000=('over1000','sum'),
        median=('screen_roa','median'),low=('screen_roa','min'),high=('screen_roa','max'),prior_year=('lag_ok','sum'),
        amended=('amended','sum'),reissued=('reissued','sum'),value_revision=('revised','sum')).reset_index(),'roa')
    table(tags.merge(f.loc[f.over10|~f.lag_ok,K],on=K,validate='m:1'),'vintage_review',True)
    return read(BASE/'private/finance.csv')
def no_overlap(w):
    clean=w.status.eq('exploratory')
    for k in ['annual_overlap','security_overlap','annual_status_unknown']:
        clean &= w[k].astype(str).str.lower().isin(['false','0'])
    return w[clean].copy()
def reviewed_history(origin,period,rows):
    """Records already adjudicated for the same issuer. No inference from gaps."""
    keep=[r for r in rows if r['period']<period and r['period']<r['mature']<origin and
          r['class'] in ('timely','breach','other') and r['verified'] is True]
    require(len(keep)==len(set(r['period'] for r in keep)),'competing obligation evidence')
    now=date.fromisoformat(origin)
    out={}
    for w in ['1','3','5','decay','all']:
        pairs=[]
        for r in keep:
            when=date.fromisoformat(r['mature'])
            if w.isdigit() and when<anniversary(now,int(w)):continue
            if r['class']=='other':continue
            pairs.append((r['class']=='timely',2**(-(now-when).days/1095) if w=='decay' else 1))
        out[w]=sum(v*a for v,a in pairs)/sum(a for _,a in pairs) if pairs else None
    return out
def run():
    finance_panel=finance()
    sampled=read(P/'S1_commitments.csv')
    obs=sampled.merge(finance_panel,on=K,how='left',validate='1:1')
    links=read(BASE/'private/links.csv')
    base=read(BASE/'private/analysis_panel.csv')
    require(len(base)==7460 and base.FORM_FKEY.str.strip().str.upper().eq('NT 10-K').all(),'population')
    bridge=links[[KEY,*K]].merge(obs,on=K,validate='m:1')
    attached=base.merge(bridge[[KEY,'draw_key','candidate_actual','pair_screen','horizon','regulatory_box','notice_sha']],on=KEY,how='left',validate='1:1')
    table(attached,'joined_analysis',True)
    table(obs,'S1_evidence',True)
    for role in ['reader_a','reader_b']:
        blank=obs[['draw_key',*K,'notice_sha']].copy()
        for field in ('reviewer','signed_on','identity_source','period','status','status_source','original','actual','annual_source',
             'revisions','obligation','calendar_source','relief_source','conditions','due','notice_limit','extended','available',
             'disseminated','continuous_through','competing_event','review_status','notes'):
            blank[field]=''
        table(blank,role+'_blank',True)
    prior=read(BASE/'private/review_198.csv')
    table(prior.groupby(['group','all_header','decision']).size().reset_index(name='n'),'prior_review')
    d=read(ROOT/'data/processed/10_validated.csv')
    risk=risk_cohort(d)
    market=bundle()
    windows=calculate(d,market) if all(len(v) for v in market.values()) else read(A/'market_verified/notice_windows.csv')
    clean=no_overlap(windows)
    # Join the original equal-weight exploratory version only for diagnostic coverage.
    market_d=clean.merge(base[[KEY,'descriptive_M1']],on=KEY,validate='1:1')
    table(market_d,'market_candidate',True)
    stats=dict(local=len(base),S1=len(obs),S1_unique_leads=bridge.draw_key.nunique(),lead_rows=len(bridge),
        S1_pair_leads=int(bridge.pair_screen.eq('True').sum()),S1_five=int(obs.screen_complete5.eq('True').sum()),
        matched_M1=int(attached.loc[attached.draw_key.notna(),'descriptive_M1'].ne('').sum()),
        signed_pairs=int(obs.reviewed.eq('True').sum()),strict_prediction=int(d.eligible_strict_prediction.isin(['1','True']).sum()),
        survival=len(risk),market_clean=len(market_d),market_inputs={k:len(v) for k,v in market.items()},
        prospective=0)
    require(len(attached)==7460 and not any(stats[k] for k in ('signed_pairs','strict_prediction','survival','market_clean')),
            'New evidence requires fresh scope review')
    (T/'gates.json').write_text(json.dumps(stats,indent=2))
    print(stats)
if __name__=='__main__':run()
