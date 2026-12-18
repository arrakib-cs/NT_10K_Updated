"""Fixed-prediction paired issuer bootstrap, with explicit undefined rates."""
from .models import *
from scipy.special import expit,logit
from statsmodels.stats.multitest import multipletests
from functools import lru_cache
def calibration_draws(y,p,w):
    # Batched two-parameter logistic Newton fits. Exclude separation and unconverged draws.
    x=logit(np.clip(p,1e-7,1-1e-7))
    a=x.mean();s=x.std()
    if s<1e-9:return np.full((2,len(w)),np.nan)
    x=(x-a)/s
    ab=np.zeros((2,len(w)));target=w@y;cross=w@(y*x)
    active=np.arange(len(w));ok=np.zeros(len(w),bool)
    for _ in range(35):
        if not len(active):break
        u,v=ab[:,active];b=w[active]
        z=expit(u[:,None]+v[:,None]*x)
        m=b*z;h=m*(1-z)
        h0=h.sum(1);h1=h@x;h2=h@(x*x)
        ga=target[active]-m.sum(1);gb=cross[active]-m@x
        det=h0*h2-h1*h1
        with np.errstate(invalid='ignore',divide='ignore'):
            step=np.array([(ga*h2-gb*h1)/det,(gb*h0-ga*h1)/det])
        ab[:,active]+=np.clip(step,-5,5)
        good=(det>1e-10)&(np.max(abs(step),axis=0)<1e-7)
        ok[active[good]]=True
        active=active[(~good)&(det>1e-10)]
    ab[:,~ok]=np.nan
    ab[1]/=s;ab[0]-=a*ab[1]
    return ab
def samples(y,p,w):
    u=bootstrap_scores(y,p,w)
    v=w[u.index]
    tp=v@(y*(p>=.5));fn=v@(y*(p<.5));tn=v@((1-y)*(p<.5));fp=v@((1-y)*(p>=.5))
    u['captured_per_100']=capture(y,p,v)
    u['top_decile_recall']=u.captured_per_100/100/u.prevalence
    u['npv']=np.divide(tn,tn+fn,out=np.full(len(v),np.nan),where=tn+fn>0)
    u['tp']=tp;u['tn']=tn;u['fp']=fp;u['fn']=fn
    u['intercept'],u['slope']=calibration_draws(y,p,v)
    return u
def comparisons():
    for alg in ALL:
        for fam in 'AB':
            tag=f'matched.{alg}.{fam}.'
            for a,b,c in EDGES+[('M0','M1','CTI')]:
                yield alg,fam,c,tag+a,tag+b
        tag='matched.'+alg+'.'
        for first,last,desc in [('reference.OldT','A.M6','update T'),('reference.Old','A.M1','update M1'),('A.M0','reference.OldT','old T'),('A.M0','reference.Old','old M1'),('reference.V2','A.M1','update V2'),('reference.V2T','A.M6','update V2 T'),('A.M1','B.M1','separate vs composite'),('nominal.M0','A.M0','label M0'),('nominal.Old','reference.Old','label old M1'),('nominal.M1','A.M1','label M1')]:
            yield alg,'comparison',desc,tag+first,tag+last
    for h in ['T_1','T_3','T_5','T_decay']:
        tag=h+'.Ridge.window.'
        yield 'Ridge','horizon',h,tag+'T',tag+h
def run():
    with threadpool_limits(1):inference()
def inference():
    z=pd.read_csv(P/'predictions.csv',dtype={KEY:str,'gvkey':str},float_precision='round_trip')
    m=get('results').set_index('model')
    groups={k:r for k,r in z.groupby('model',sort=False)}
    levels=[];pairs=[];cache={};ws={};draws={}
    def point(k,metric):return m.at[k,metric]
    for j,(k,r) in enumerate(groups.items()):
        if j%50==0:print('bootstrap',j,flush=True)
        t=fingerprint(r)
        require(t==m.at[k,'test_hash'],'IDs')
        if t not in ws:ws[t]=cluster_weights(r.gvkey,CFG['bootstrap'],SEED).astype(float)
        y=r.y.to_numpy(float);p=r.p.to_numpy(float)
        key=hashlib.sha256(y.tobytes()+p.tobytes()+t.encode()).digest()
        if key not in cache:cache[key]=samples(y,p,ws[t])
        d=draws[k]=cache[key]
        limits=d.quantile([.025,.975])
        for q in d:
            levels.append(dict(model=k,metric=q,estimate=point(k,q),low=limits.at[.025,q],high=limits.at[.975,q],draws=d[q].count()))
    for alg,fam,term,a,b in comparisons():
        require(m.at[a,'test_hash']==m.at[b,'test_hash'] and m.at[a,'train_hash']==m.at[b,'train_hash'],'unmatched')
        delta=draws[b]-draws[a];lim=delta.quantile([.025,.975])
        for q in delta:
            val=point(b,q)-point(a,q);v=delta[q].dropna().to_numpy()
            p=(1+np.count_nonzero(abs(v-val)>=abs(val)))/(len(v)+1) if len(v)>=100 and np.isfinite(val) else np.nan
            pairs.append(dict(algorithm=alg,family=fam,component=term,start=a.split('.')[-1],end=b.split('.')[-1],metric=q,
                       before=point(a,q),after=point(b,q),difference=val,low=lim.at[.025,q],high=lim.at[.975,q],draws=len(v),p=p,reference=a,model=b,n=m.at[b,'test']))
    a=pd.DataFrame(pairs)
    # Prevalence and confusion counts are descriptive, thresholds unchanged.
    a.loc[a.metric.isin(['prevalence','tp','tn','fp','fn']),'p']=np.nan
    ok=a.p.notna()
    a.loc[ok,'global_holm']=multipletests(a.loc[ok,'p'],method='holm')[1]
    for _,g in a[ok].groupby(['algorithm','family']):
        a.loc[g.index,'holm']=multipletests(g.p,method='holm')[1]
    save(a,'contrasts');save(levels,'intervals')
    edges=a[a.family.isin(['A','B']) & a.component.isin(['C','T','I'])]
    save(edges,'edges')
    take=edges[edges.end=='M1'].copy()
    take[['low','high']]=-take[['high','low']].to_numpy()
    take['difference']*=-1
    take=take.rename(columns={'before':'without','after':'with','difference':'removal_change','start':'reduced','end':'full'})
    save(take,'removals')
    # Descriptive balanced mean of four marginal differences, shared bootstrap draws.
    rows=[]
    for (alg,fam,k),group in edges[edges.metric=='log_loss'].groupby(['algorithm','family','component']):
        require(len(group)==4,'edges')
        c=sum(draws[r.model].log_loss-draws[r.reference].log_loss for r in group.itertuples())/4
        est=group.difference.mean()
        rows.append(dict(algorithm=alg,family=fam,component=k,mean_loss_change=est,low=c.quantile(.025),high=c.quantile(.975),p=(1+((c-est).abs()>=abs(est)).sum())/(1+len(c))))
    v=pd.DataFrame(rows);v['holm']=multipletests(v.p,method='holm')[1];save(v,'average_contribution')
if __name__=='__main__':run()

