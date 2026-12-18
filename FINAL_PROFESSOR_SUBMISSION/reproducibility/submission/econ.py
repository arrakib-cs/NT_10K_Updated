"""Historical descriptive and sensitivity models, with no causal interpretation."""
from .forecast import *
from src.econometrics.models import fit,contrast
from scipy.special import expit
def scores(g,terms):
    t=g[list(terms)].to_numpy(float)
    require(np.isfinite(t).all(),'component')
    z=(t-t.min(0))/np.ptp(t,axis=0)
    s=z.mean(axis=1)
    return (s-s.min())/np.ptp(s)
def fe(g,within=False):
    cols=['year'] if within else ['year','ff12']
    x=pd.get_dummies(g[cols].astype(str).replace('','unknown'),drop_first=True,dtype=float)
    if not within:x.insert(0,'constant',1.)
    return x
def models():
    g=frame();result=[]
    def estimate(tag,v,method,interest,m='M1',extra=(),y='late',hybrid=False):
        v=v.dropna(subset=[*extra,y]).copy()
        if method=='within':v=v[v.gvkey.duplicated(False)]
        x=fe(v,method=='within')
        if interest:x[interest]=v[interest].astype(float)
        for k in extra:x[k]=v[k].astype(float)
        if hybrid:
            avg=x.iloc[:,1:].groupby(v.gvkey).transform('mean')
            x=pd.concat([x[['constant']],(x.iloc[:,1:]-avg).add_prefix('within_'),avg.add_prefix('between_')],axis=1)
        if np.linalg.matrix_rank(x)<x.shape[1]:
            from scipy.linalg import qr
            # Drop redundant fixed effect columns only, retain target or abort.
            i=[k for k in x if k.startswith(('year_', 'ff12_','within_year_','between_year_','within_ff12_','between_ff12_'))]
            keep=[k for k in x if k not in i]
            for col in i:
                if np.linalg.matrix_rank(x[keep+[col]])>len(keep):keep.append(col)
            x=x[keep]
        res,V,df=fit(v[y].astype(float),x,v.gvkey,v.year,method)
        for col in (['within_'+interest,'between_'+interest] if hybrid else [interest]):
            row=dict(sample=tag,model=method,score=m,term=col or 'baseline',outcome=y,n=len(v),firms=v.gvkey.nunique(),
                     controls=','.join(extra),sample_sha=fingerprint(v),deviance=res.deviance if hasattr(res,'deviance') else res.ssr)
            if col:
                q=contrast(res.params,V,df,(x.columns==col).astype(float))
                iqr=x[col].quantile(.75)-x[col].quantile(.25)
                effect=q['estimate']*iqr
                if method=='logit':
                    lin=x.to_numpy()@res.params.to_numpy();effect=np.mean(expit(lin+effect)-expit(lin))
                elif method=='PPML':effect=np.expm1(effect)
                row.update({k:q[k] for k in ['estimate','lower','upper','se','p']},iqr=iqr,change=effect)
            result.append(row)
    d=g[g.main].copy()
    s=d.dropna(subset=list('CTI')).copy()
    for scope in ['matched','available']:
        for m,terms in SETS.items():
            v=s.copy() if scope=='matched' else d.dropna(subset=list(terms)).copy()
            if terms:v[m]=scores(v,terms)
            for kind,dep in [('LPM','late'),('OLS','days_ordinary'),('logit','late'),('within','late'),('PPML','days_ordinary')]:
                estimate(scope,v,kind,m if terms else None,m,y=dep)
    s['M1']=scores(s,'CTI')
    repeat=s[s.gvkey.duplicated(False)].copy()
    repeat['frozen']=repeat.groupby('gvkey')['T'].transform('first')
    repeat['frozen_score']=(repeat.C+repeat.I+repeat.frozen)/3
    lag=s.dropna(subset=['T_lag']).copy()
    lag['lag_score']=(lag.C+lag.I+lag.T_lag)/3
    for k in ['LPM','within']:
        estimate('reversal',repeat,k,'M1')
        estimate('prior_outcome',repeat,k,'M1',extra=['prior_last'])
        estimate('expanded',repeat,k,'M1',extra=['words','severity','template','prior_last'])
        estimate('frozen',repeat,k,'frozen_score')
        estimate('lagged',lag,k,'lag_score')
        estimate('lag_reference',lag,k,'M1')
    estimate('hybrid',repeat,'LPM','M1',hybrid=True)
    for tag,v in [('assumed',g[g.screen]),('A1',d.assign(C=d.A1)),('SEC_leads',d[d.SEC_lead]),('on_or_after_due',d[~d.notice_early])]:
        v=v.dropna(subset=list('CTI')).copy();v['M1']=scores(v,'CTI')
        estimate(tag,v,'LPM','M1')
    res=pd.DataFrame(result);mask=res.p.notna()
    res.loc[mask,'holm']=multipletests(res.loc[mask,'p'],method='holm')[1]
    save(res,'econometrics')
    save(d.assign(complete=d[ list('CTI')].notna().all(axis=1)).groupby('complete').agg(n=(KEY,'size'),firms=('gvkey','nunique'),proxy=('late','mean'),median_words=('word_count','median'),days=('days_ordinary','mean')).reset_index(),'selection')
    # Exact source links and same score values as the retrospective main specification.
    car=read(ROOT/'data/reference/car_data.csv').rename(columns={'FILE_DATE':'notice_date'})
    links=read(AUD/'17_links.csv')
    v=s.merge(links[[KEY,'link_status','security_code_match','report_within_1_calendar']],on=KEY,validate='1:1')
    y=v[v.link_status.eq('archived_car')].merge(car[['gvkey','notice_date','Trust_Score_EW','car_neg1to1_v','car_neg1to1_e']],on=['gvkey','notice_date'],validate='1:1')
    for dep in ['car_neg1to1_v','car_neg1to1_e']:
        y[dep]=pd.to_numeric(y[dep],errors='coerce')
        for tag,a in [('available',y),('restricted',y[(y.security_code_match=='True')&(y.report_within_1_calendar=='False')])]:
            a=a[(a.Trust_Score_EW!='')&a[dep].notna()]
            if len(a)>50:
                for term in ['Trust_Score_EW','M1']:estimate('CAR_'+tag,a,'OLS',term,m=term,y=dep)
    market=pd.DataFrame(result[len(res):])
    if len(market):market['holm']=multipletests(market.p,method='holm')[1]
    save(market,'market')
    print(res[res['sample'].isin(['reversal','hybrid','prior_outcome','lagged','frozen'])][['sample','term','model','n','estimate']])
    print(market[['sample','outcome','term','n','estimate']])
def run():
    with threadpool_limits(1):models()
if __name__=='__main__':run()

