from .panel import *
from submission.econ import fe,fit,contrast,expit,multipletests,threadpool_limits
def run():
    with threadpool_limits(1):estimate()
def estimate():
    g=frame();s=g[g.complete].copy();g=g[g.main]
    out=[]
    def regress(v,sample,spec,col,method='LPM',target='late',control=()):
        within=method=='within'
        v=v.dropna(subset=list(control)+([col] if col else [])).copy()
        if within:v=v[v.gvkey.duplicated(False)]
        X=fe(v,within)
        for c in control:X[c]=v[c]
        if col:X[col]=v[col]
        y=v[target].astype(float)
        r,V,df=fit(y,X,v.gvkey,v.year,method)
        glm=hasattr(r,'deviance')
        row=dict(sample=sample,model=method,spec=spec,term=col or 'none',outcome=target,n=len(v),firms=v.gvkey.nunique(),fixed='firm and year' if within else 'industry and year',cluster='issuer',
            controls=' + '.join(control),fit_type='1 - deviance / null' if glm else 'within R2' if within else 'R2',
            fit=1-r.deviance/r.null_deviance if glm else r.rsquared,ids=fingerprint(v))
        if col:
            t=contrast(r.params,V,df,(X.columns==col).astype(float))
            row.update({k:t[k] for k in ['estimate','se','lower','upper','p']})
            iq=v[col].quantile(.75)-v[col].quantile(.25)
            effect=iq*t['estimate']
            if method=='logit':
                eta=X.values@r.params.values;effect=np.mean(expit(eta+effect)-expit(eta))
            if method=='PPML':effect=np.expm1(effect)
            row.update(iqr=iq,change=effect)
        out.append(row)
    for k in [*SETS,'TIMELINESS_OLD','TIMELINESS_NEW','TRUST_SCORE_OLD','T_V2','TRUST_V2_CONTROL','TIMELINESS_ARCHIVE','TRUST_ARCHIVE_CONTROL']:
        col=None if k=='M0' else k
        for method,target in [('LPM','late'),('within','late'),('logit','late'),('OLS','days_ordinary'),('PPML','days_ordinary')]:
            regress(s,'matched' if 'ARCHIVE' not in k else 'archive diagnostic',k,col,method,target)
        if k in SETS:
            for method in ['LPM','within']:regress(g,'available',k,col,method)
    repeat=s[s.gvkey.duplicated(False)].copy()
    f=repeat.groupby('gvkey')['T'].transform('first')
    repeat['frozen']=f
    # Hold normalization ranges fixed when freezing T.
    b=get('retrospective_bounds').query("model=='M1'").iloc[0]
    repeat['fixed_score']=(((repeat.C_norm+repeat.I_norm+f)/3-b.outer_lo)/(b.outer_hi-b.outer_lo)).clip(0,1)
    for k in ['M1','M2','TIMELINESS_OLD','TIMELINESS_NEW','TRUST_SCORE_OLD','fixed_score']:
        for method in ['LPM','within']:
            regress(repeat,'repeat',k,k,method)
            regress(repeat,'adjusted',k,k,method,control=['prior_last_fail','words','severity','template'])
    for k in ['M1','TRUST_SCORE_OLD']:
        regress(s,'nominal outcome',k,k,target='old')
        regress(s[~s.notice_early],'exclude early',k,k)
        regress(s[~s.regime_sensitive],'invariant term',k,k)
        regress(s[s.SEC_lead],'metadata leads',k,k)
    result=pd.DataFrame(out);m=result.p.notna()
    result.loc[m,'holm']=multipletests(result.loc[m,'p'],method='holm')[1]
    save(result,'econometrics')
    print(result.query("sample=='repeat' and spec in ['M1','TRUST_SCORE_OLD','fixed_score']")[['spec','model','n','estimate','se']])
if __name__=='__main__':run()

