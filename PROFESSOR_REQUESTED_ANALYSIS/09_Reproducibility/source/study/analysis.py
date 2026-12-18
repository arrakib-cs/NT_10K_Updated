"""Exploratory incremental analyses, independent of S1 label discovery."""
from study.evidence import read,T,P,BASE,A,ROOT,table,require,np,pd,K
from study import measure
from src.features.primary import build_panel,fit_scores
from src.econometrics.primary import score,eligible,design,LAGS,RAW,sample_hash,contrast,fit,TARGET
from src.utils.core import KEY,EVENTS
from src.ml.primary import calibration
from src.ml.scoring import evaluate,cluster_weights,bootstrap_scores,intervals
from phase_next import forecast as f
from scipy.sparse import hstack,csr_matrix
from statsmodels.stats.multitest import multipletests
from threadpoolctl import threadpool_limits

def econometrics(panel,r):
    v=eligible(panel)
    d=score(v.dropna(subset=RAW+LAGS))
    v['included']=v.index.isin(d.index)
    table(v.groupby(['included','repeat_filer']).agg(n=(KEY,'size'),firms=('gvkey','nunique'),screen=(TARGET,'mean'),
           mean_days=('provided_delay','mean'),words=('word_count','median')).reset_index(),'selection')
    d=d.join(r.set_index(KEY)[['severity','claim','accountable_work','detail']],on=KEY,validate='1:1')
    rows=[]
    for adj in [False,True]:
        x=design(d,True,extras=['severity','log_words','claim','accountable_work','detail'] if adj else [])
        for i in range(8):
            k='M'+str(i)
            a=x.join(d[k]) if i else x
            m,V,df=fit(d.provided_delay,a,d.gvkey,d.notice_year,'PPML')
            err=m.resid_response
            require(abs(err.sum())/len(d)<1e-5,'PPML score failure')
            row=dict(controls='expanded' if adj else 'base',model=k,n=len(d),firms=d.gvkey.nunique(),
                 sample_sha256=sample_hash(d),deviance=m.deviance,pearson_dispersion=m.pearson_chi2/m.df_resid)
            if i:
                q=contrast(m.params,V,df,(a.columns==k).astype(float))
                row.update({k:v for k,v in q.items() if k!='stars'})
            rows.append(row)
    result=pd.DataFrame(rows)
    ids=result.p.notna()
    result.loc[ids,'holm']=multipletests(result.p[ids],method='holm')[1]
    table(result,'ppml')
    # Common-case sensitivity to omitted severity and length, no outcome-based filtering.
    fits=[]
    rep=d[d.gvkey.duplicated(keep=False)].copy()
    for kind in ['pooled','within']:
        for covars in [[],['log_words','severity'],['log_words','severity','claim','accountable_work','detail']]:
            x=design(rep,True,within=kind=='within',extras=['M1',*covars])
            m,V,df=fit(rep[TARGET],x,rep.gvkey,rep.notice_year,kind)
            est=contrast(m.params,V,df,(x.columns=='M1').astype(float))
            fits.append(dict(model=kind,added=len(covars),n=len(rep),clusters=df+1,
                             **{k:v for k,v in est.items() if k!='stars'}))
    table(fits,'omissions')

def capture(y,p,W):
    order=np.argsort(-p)
    ix=np.r_[0,1+np.flatnonzero(np.diff(p[order]))]
    counts=np.add.reduceat(W[:,order],ix,axis=1)
    hits=np.add.reduceat(W[:,order]*y[order],ix,axis=1)
    total=counts.sum(axis=1)
    budget=total[:,None]*.1-(counts.cumsum(axis=1)-counts)
    return (np.clip(budget/np.maximum(1,counts),0,1)*hits).sum(axis=1)*100/total
def matrices(train,test):
    x,z=f.dense_design(train,test)
    text=f.token(train,test)
    scores=fit_scores(train,test)
    def stack(d,i,dense):
        a=hstack([csr_matrix(dense),text[i],csr_matrix(d[['box']].to_numpy(float))],format='csr')
        b=hstack([a,scores[i][['M1']].to_numpy()],format='csr')
        return dict(form=a,form_M1=b,form_M1_context=hstack([b,d[['severity','claim','detail','accountable_work']].to_numpy(float)],format='csr'))
    return stack(train,0,x),stack(test,1,z)
def benchmark(panel,r):
    sample=f.data(EVENTS).merge(panel[[KEY,*RAW,*f.H[:3]]],on=KEY,validate='1:1').merge(
        r[[KEY,'PART2_B_CHECK','severity','claim','detail','accountable_work']].rename(columns={'PART2_B_CHECK':'box'}),on=KEY,validate='1:1')
    sample['shingles']=sample.text.map(f.template)
    old=pd.read_csv(BASE/'private/matched_predictions.csv',dtype={KEY:str,'gvkey':str})
    dev=[]
    for start,stop in [(2010,2013),(2013,2016),(2016,2020),(2020,2025)]:
        a,b,_=f.window(sample,start,stop)
        if start<2020:b=b.loc[b[f.MATURE]<f.deadline(2020)]
        a=a.dropna(subset=RAW);b=b.dropna(subset=RAW)
        x,z=matrices(a,b)
        if start<2020:
            for k in x:
                for c in f.GRID:
                    dev.append(dict(model=k,C=c,loss=f.log_loss(b[f.Y],f.predict(a,x[k],z[k],c)),start=start,ntrain=len(a),nvalid=len(b),
                        train_sha=f.fingerprint(a),valid_sha=f.fingerprint(b),max_fit=a[f.MATURE].max().date(),max_validation=b[f.MATURE].max().date()))
            continue
        q=pd.DataFrame(dev)
        chosen=q.groupby(['model','C']).loss.mean().unstack().idxmin(axis=1)
        q['chosen']=q.C.eq(q.model.map(chosen));table(q,'form_development')
        meta=read(BASE/'tables/matched_metrics.csv').set_index('model').loc['tuned_M0']
        require(f.fingerprint(a)==meta.train_sha256 and f.fingerprint(b)==meta.test_sha256 and list(b[KEY])==list(old[KEY])
                and np.array_equal(old[f.Y],b[f.Y]),'pairing failure')
        for k in x:old[k]=f.predict(a,x[k],z[k],chosen[k])
    table(old,'expanded_predictions',True)
    y=old[f.Y].to_numpy(float)
    W=cluster_weights(old.gvkey,2000,104729)
    models=['tuned_M'+str(i) for i in range(8)]+['tuned_numeric','tuned_numeric_M1','tuned_context',*chosen.index]
    estimates={};draws={};rows=[]
    for k in models:
        pred=old[k].to_numpy()
        inter,slope=calibration(y,pred)
        ev=evaluate(y,pred)
        sim=bootstrap_scores(y,pred,W)[['log_loss','brier','roc_auc','pr_auc']]
        captured=capture(y,pred,np.vstack([np.ones(len(y)),W]))
        ev['captured_per_100']=captured[0];sim['captured_per_100']=captured[1:][sim.index]
        estimates[k]=ev;draws[k]=sim
        rows.append(dict(model=k,fit_n=len(a),test_n=len(b),clusters=old.gvkey.nunique(),intercept=inter,slope=slope,
                         **{key:ev[key] for key in sim}))
    pairs=[('form','tuned_M0'),('form_M1','form'),('form_M1_context','form_M1'),('tuned_M1','tuned_M0'),
           ('tuned_numeric_M1','tuned_numeric'),('tuned_context','tuned_M1')]
    pairs.extend([('tuned_'+k,'tuned_'+j) for k,s in f.SETS.items() for j,t in f.SETS.items() if set(t)<set(s) and len(s)==len(t)+1])
    levels,delta=intervals(draws,estimates,pairs)
    def pvalue(r):
        x=draws[r.model][r.metric]-draws[r.reference][r.metric]
        return (1+(abs(x-r.estimate)>=abs(r.estimate)).sum())/(1+len(x))
    delta['p_centered']=[pvalue(r) for r in delta.itertuples()]
    delta['holm']=multipletests(delta.p_centered,method='holm')[1]
    table(rows,'benchmark');table(delta,'paired');table(levels,'levels')
    bins=[]
    for k in chosen.index:
        for i,ii in enumerate(np.array_split(np.argsort(old[k].to_numpy()),10)):
            bins.append(dict(model=k,decile=i+1,n=len(ii),events=int(y[ii].sum()),mean_forecast=old[k].iloc[ii].mean()))
    table(bins,'forecast_groups')
def run():
    with threadpool_limits(1):
        d=build_panel()
        r=measure.run(d)
        econometrics(d,r)
        benchmark(d,r)
if __name__=='__main__':run()
