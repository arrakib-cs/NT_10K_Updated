from .core import *
from professor import econ
from professor.econ import fe,fit,contrast,multipletests,threadpool_limits
from unittest.mock import patch
def leave(d,within,group):
    x=fe(d,within);x['M1']=d.M1;x['target']=d.late
    if within:x=x-x.groupby(d.gvkey).transform('mean')
    a=x.values;total=a.T@a
    for v,ix in d.groupby(group).indices.items():
        q=a[ix];m=total-q.T@q
        yield (np.linalg.pinv(m[:-1,:-1])@m[:-1,-1])[-1]
def run():
    with patch.object(econ,'save',lambda x,k:put(x,k,11)):econ.run()
    old=get('econometrics');new=tab('econometrics',11)
    require((old.ids==new.ids).all() and np.allclose(old.estimate,new.estimate,equal_nan=True),'prior models')
    d=panel();s=d[d.complete].copy();r=s[s.gvkey.duplicated(False)].copy()
    rows=[]
    def effects(v,term,spec,kind='LPM',hybrid=False,controls=()):
        v=v.dropna(subset=[term,*controls]).copy()
        if kind=='within':v=v[v.gvkey.duplicated(False)]
        x=fe(v,kind=='within');x[term]=v[term]
        for h in controls:x[h]=v[h]
        fields=[term]
        if hybrid:
            # Within-year controls and between-year composition. Industry kept in levels.
            cols=[k for k in x if k.startswith('year_')]+[term,*controls]
            avg=x[cols].groupby(v.gvkey).transform('mean')
            x[cols]-=avg
            x=pd.concat([x,avg.add_prefix('mean_')],axis=1);fields+=['mean_'+term]
        base=fields+[k for k in x if k not in fields and not k.startswith(('year_','ff12_','mean_year_'))]
        for col in x:
            if col not in base and np.linalg.matrix_rank(x[base+[col]])>len(base):base.append(col)
        x=x[base]
        m,cov,df=fit(v.late.astype(float),x,v.gvkey,v.year,kind)
        for col in fields:
            t=contrast(m.params,cov,df,(x.columns==col).astype(float))
            rows.append(dict(sample=spec,model=kind,term=col,n=len(v),firms=v.gvkey.nunique(),controls=' '.join(controls),**{k:t[k] for k in ['estimate','lower','upper','p','se']}))
    for term in ['M1','T2','M2','TS_B','T1','C','I']:
        effects(r,term,'Mundlak decomposition',hybrid=True)
        effects(r,term,'Mundlak logit',kind='logit',hybrid=True)
        effects(r,term,'two way clustered',kind='two_way')
    for k in ['M1','TS_B','TS_C','TS_D','TS_E','TS_F','TS_G','T4','T5']:
        for method in ['LPM','within']:
            effects(r,k,'feedback adjusted',method,controls=['prior_last_fail','prior_n','prior_mean_days','words','template','severity'])
    for k,v in [('early years',r[r.year<2010]),('later years',r[r.year>=2010]),('aligned screen',r[r.strict_screen]),('longer histories',r[r.prior_n>=3])]:
        for method in ['LPM','within']:effects(v,'M1',k,method)
    h=pd.DataFrame(rows);h['holm']=multipletests(h.p,method='holm')[1];put(h,'sensitivity',11)
    inf=[]
    for within in (False,True):
        for group in ['gvkey','year']:
            if group=='year' and within:
                # Rebuild absorbed means when removing years.
                vals=[]
                for year in sorted(r.year.unique()):
                    v=r[r.year!=year];v=v[v.gvkey.duplicated(False)]
                    x=fe(v,True);x['M1']=v.M1
                    x=x-x.groupby(v.gvkey).transform('mean')
                    vals.append(np.linalg.lstsq(x,v.late-v.late.groupby(v.gvkey).transform('mean'),rcond=None)[0][-1])
            else:vals=list(leave(r,within,group))
            inf.append(dict(method='within' if within else 'pooled',omit=group,iterations=len(vals),minimum=min(vals),maximum=max(vals),mean=np.mean(vals),positive=sum(t>0 for t in vals)))
    put(inf,'influence',11)
    # Exact update identity only when the immediately preceding measured case is the sole increment.
    prior=r.groupby('gvkey').shift()
    v=r[(r.prior_n==prior.prior_n+1)&(r.prior_success==prior.prior_success+1-prior.late)&(r.prior_latest==prior.provided_actual_date)&(prior.notice_date<r.notice_date)].copy()
    v['change']=v.T2-prior.T2;v['previous_failure']=prior.late
    require(np.allclose(v.change,(1-v.previous_failure-prior.loc[v.index,'T2'])/v.prior_n),'feedback')
    put(v.groupby('previous_failure').agg(n=(KEY,'size'),mean_update=('change','mean'),current_rate=('late','mean')).reset_index(),'feedback',11)
    put(read(PRIOR.parent/'results/market.csv'),'market_replay',11)
if __name__=='__main__':
    with threadpool_limits(1):run()
