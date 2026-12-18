"""Exploratory grouped comparisons. All feature construction uses only training origins."""
from .common import *
from .language import panel
from phase_next import forecast as f
from src.features.primary import build_panel
from src.ml.primary import calibration
from src.ml.scoring import evaluate,cluster_weights,bootstrap_scores,intervals
from study.analysis import capture
from scipy.sparse import csr_matrix,hstack
from scipy.stats import rankdata
from statsmodels.stats.multitest import multipletests
from threadpoolctl import threadpool_limits
PARTS=['C','T','I']
def keys(ver,spec):
    return [ver+k for k in SETS[spec]]
def transform(a,b,columns):
    if not columns:return None,None,{}
    x=a[columns].to_numpy(float);z=b[columns].to_numpy(float)
    require(np.isfinite(x).all() and np.isfinite(z).all(),'Missing input')
    lo=x.min(0);hi=x.max(0)
    require((hi>lo).all(),'constant training component')
    s=((x-lo)/(hi-lo)).mean(1);u=np.clip((z-lo)/(hi-lo),0,1).mean(1)
    require(s.max()>s.min(),'constant training combination')
    return (s-s.min())/np.ptp(s),np.clip((u-s.min())/np.ptp(s),0,1),dict(columns='|'.join(columns),
        minima='|'.join(map(str,lo)),maxima='|'.join(map(str,hi)),outer_min=s.min(),outer_max=s.max(),
        clipped_rows=int(((z<lo)|(z>hi)).any(axis=1).sum()),outer_clipped=int(((u<s.min())|(u>s.max())).sum()))
def frame(d,q):
    values=d[[KEY,'C_raw','T_raw','I_raw','PART2_B_CHECK']].copy()
    values.columns=[KEY,'V2C','V2T','V2I','box']
    values['box']=pd.to_numeric(values.box)
    require(values.box.isin([0,1]).all(),'box')
    g=f.data(EVENTS).merge(values,on=KEY,validate='1:1').merge(q[[KEY,'C','I']].rename(columns={'C':'V3C','I':'V3I'}),on=KEY,validate='1:1')
    g['shingles']=g.text.map(f.template)
    return g
def designs(g):
    pairs=[('V2',k) for k in SETS]+[('V3',k) for k in ['M0','M2','M5','M7']]
    for version,spec in pairs:
        yield 'available',version,spec,keys(version,spec)
        yield 'matched',version,spec,['V2C','V2T','V2I','V3C','V3I']
def block(a,b):
    x,z=f.dense_design(a,b)
    ta,tb=f.token(a,b)
    return [hstack([csr_matrix(u),v,csr_matrix(w[['box']].to_numpy(float))],format='csr') for u,v,w in [(x,ta,a),(z,tb,b)]]
def extra(mat,score):return mat if score is None else hstack([mat,csr_matrix(score[:,None])],format='csr')
def proof(y,p,k):
    s=np.argsort(p);cuts=[0]+[i for i in range(40,len(y)-19,40) if p[s[i-1]]!=p[s[i]]]+[len(y)]
    for j,(a,b) in enumerate(zip(cuts,cuts[1:])):
        v=s[a:b];q=p[v];z=y[v];pos=int(z.sum())
        require(len(q)>=20,'small bin')
        yield dict(model=k,bin=j,n=len(v),pos=pos,within=rankdata(q)[z==1].sum()-pos*(pos+1)/2,
                    log_loss=-(z*np.log(q)+(1-z)*np.log1p(-q)).sum(),brier=((z-q)**2).sum(),mean_probability=q.mean())
def predict(g):
    dev=[];bounds=[];predictions={};samples={};points=[];scores=[];proofs=[]
    # Cache only within a fold and identical complete-case masks.
    for start,end in CFG['dev']+[CFG['evaluation']]:
        train,test,_=f.window(g,start,end)
        if start<2020:test=test.loc[test[f.MATURE]<f.deadline(2020)]
        else:
            loss=pd.DataFrame(dev)
            chosen=loss.groupby(['model','C']).loss.mean().unstack().idxmin(axis=1)
            loss['selected']=loss.model.map(chosen).eq(loss.C)
            save(loss,'development')
        cache={}
        for cohort,v,m,cols in designs(g):
            name='_'.join([cohort,v,m])
            a=train.dropna(subset=cols);b=test.dropna(subset=cols)
            ids=(f.fingerprint(a),f.fingerprint(b))
            require(len(b)>=20 and a[f.MATURE].max()<f.deadline(start),'origin')
            if ids not in cache:cache[ids]=block(a,b)
            x,z=cache[ids]
            u,w,bound=transform(a,b,keys(v,m))
            meta=dict(model=name,start=start,train=len(a),test=len(b),train_sha=ids[0],test_sha=ids[1],
                      latest_training_label=str(a[f.MATURE].max().date()))
            bounds.append({**meta,**bound})
            x=extra(x,u);z=extra(z,w)
            if start<2020:
                for c in CFG['C']:
                    p=f.predict(a,x,z,c)
                    dev.append({**meta,'C':c,'loss':f.log_loss(b[f.Y],p)})
                continue
            p=f.predict(a,x,z,chosen[name])
            y=b[f.Y].to_numpy(float)
            require((p>0).all() and (p<1).all(),'boundaries')
            estimates=evaluate(y,p)
            auc_check=(rankdata(p)[y==1].sum()-y.sum()*(y.sum()+1)/2)/(y.sum()*(len(y)-y.sum()))
            require(abs(estimates['roc_auc']-auc_check)<1e-10,'AUC')
            i,slope=calibration(y,p)
            top=capture(y,p,np.ones((1,len(y))))[0]
            estimates['captured_per_100']=top
            points.append({**meta,'version':v,'spec':m,'cohort':cohort,'firms':b.gvkey.nunique(),'C_ridge':chosen[name],
                           **estimates,'cal_intercept':i,'cal_slope':slope})
            predictions[name]=p;samples[name]=b
            proofs.extend(proof(y,p,name))
            scores.append(pd.DataFrame({KEY:b[KEY].to_numpy(),'model':name,'score':np.nan if w is None else w,
                 'prediction':p,'proxy':y}))
    save(bounds,'normalization');save(pd.concat(scores),'forecasts',True);save(proofs,'prediction_proof')
    allrows=pd.DataFrame(points)
    save(allrows,'M0_M7_ABLATION_RESULTS')
    old=read(S/'tables/benchmark.csv').set_index('model').loc['form_M1']
    ref=allrows.set_index('model').loc['available_V2_M1']
    require(abs(ref.roc_auc-float(old.roc_auc))<1e-7 and abs(ref.log_loss-float(old.log_loss))<1e-7,'bridge drift')
    matched=allrows[allrows.cohort=='matched']
    require(matched.train_sha.nunique()==matched.test_sha.nunique()==1,'common support')
    base='matched_V2_M0'
    q=samples[base];y=q[f.Y].to_numpy(float)
    W=cluster_weights(q.gvkey,CFG['bootstrap'],CFG['seed'])
    sims={}
    for k in matched.model:
        p=predictions[k]
        s=bootstrap_scores(y,p,W)[['roc_auc','pr_auc','brier','log_loss']]
        s['captured_per_100']=capture(y,p,W)[s.index]
        sims[k]=s
    pairs=[(k,base) for k in matched.model if not k.endswith('M0')]
    pairs+=[('matched_V3_'+m,'matched_V2_'+m) for m in ['M2','M5','M7']]
    pairs+=[('matched_V2_'+m,'matched_V2_'+n) for m,u in SETS.items() for n,v in SETS.items() if set(v)<set(u) and len(v)==len(u)-1]
    pairs+=[('matched_V3_M2','matched_V3_'+m) for m in ('M5','M7')]
    levels,gaps=intervals(sims,matched.set_index('model').to_dict('index'),list(dict.fromkeys(pairs)))
    def pval(r):
        z=sims[r.model][r.metric]-sims[r.reference][r.metric]
        return (1+(abs(z-r.estimate)>=abs(r.estimate)).sum())/(1+len(z))
    gaps['centered_p']=[pval(r) for r in gaps.itertuples()]
    gaps['holm']=multipletests(gaps.centered_p,method='holm')[1]
    save(gaps,'paired');save(levels,'intervals')
    prior=pd.read_csv(A/'ml_metrics.csv')
    oldpred=pd.read_csv(A/'private_predictions.csv')
    results=[]
    for row in prior[prior.family.eq('composite')].to_dict('records'):
        y=oldpred[f.Y].to_numpy();p=oldpred[row['model']].to_numpy()
        require(abs(evaluate(y,p)['log_loss']-row['log_loss'])<1e-8,'learner drift')
        results.append({**row,'captured_per_100':capture(y,p,np.ones((1,len(y))))[0]})
    save(results,'legacy_learners')
def run(d,q):
    with threadpool_limits(1):predict(frame(d,q))
if __name__=='__main__':
    run(build_panel(),pd.read_csv(P/'ordinal.csv',dtype={KEY:str}))

