"""Joint issuer resampling conditional on supplied histories. Reselect C and refit transformations."""
from .evaluate import *
from professor.models import BASE
from scipy.special import expit
from scipy.stats import rankdata
def solve(x,y,c,z):
    return LogisticRegression(C=c,random_state=SEED,max_iter=3000).fit(x[:,1:],y).predict_proba(z[:,1:])[:,1]
def loss(y,p):return -np.mean(np.where(y,np.log(p),np.log1p(-p)))
def auc(y,p):
    n=y.sum()
    return (rankdata(p)[y==1].sum()-n*(n+1)/2)/(n*(len(y)-n))
def run():
    g=panel()
    firms=g[g.complete].gvkey.unique()
    folds=[]
    for start,end in CFG['folds']:
        pair=[]
        for d in split(g,start,end,'CTI'):
            pair.append((pd.Index(firms).get_indexer(d.gvkey),d[BASE+list('CTI')].values.astype(float),d.late.values))
        folds.append(pair)
    def sample(part,w):
        ids,x,y=part
        return np.repeat(x,w[ids],axis=0),np.repeat(y,w[ids])
    def matrices(fold,w,score=False):
        (x,y),(z,r)=[sample(part,w) for part in fold]
        if score:
            a,b=x[:,-3:],z[:,-3:]
            u=(a-a.min(0))/np.ptp(a,0);s=u.mean(1)
            t=((b-a.min(0))/np.ptp(a,0)).clip(0,1).mean(1)
            x=np.column_stack([x[:,:-3],(s-s.min())/np.ptp(s)])
            z=np.column_stack([z[:,:-3],((t-s.min())/np.ptp(s)).clip(0,1)])
        else:x=x[:,:-3];z=z[:,:-3]
        if np.isnan(x).any() or np.isnan(z).any():
            med=np.nanmedian(x,axis=0)
            x=np.where(np.isnan(x),med,x);z=np.where(np.isnan(z),med,z)
        l=x.mean(0);s=x.std(0);s[s==0]=1
        return np.c_[np.ones(len(x)),(x-l)/s],y,np.c_[np.ones(len(z)),(z-l)/s],r
    rng=np.random.default_rng(SEED);n=len(firms);samples=[]
    for rep in range(2001):
        w=rng.multinomial(n,np.ones(n)/n) if rep else np.ones(n,int)
        grid=[.03,.3];cv=np.zeros(2)
        for fold in folds[:-1]:
            x,y,z,r=matrices(fold,w)
            cv+=[loss(r,solve(x,y,c,z)) for c in grid]
        c=grid[np.argmin(cv)]
        scores=[]
        for flag in [False,True]:
            x,y,z,r=matrices(folds[-1],w,flag)
            p=solve(x,y,c,z)
            scores.append([loss(r,p),auc(r,p),np.mean((r-p)**2)])
        samples.append([c,*(np.array(scores[1])-scores[0])])
    t=pd.DataFrame(samples,columns=['C','log_loss','roc_auc','brier'])
    put(t,'refit_draws',0)
    put([dict(metric=k,point=t[k][0],lower=t[k][1:].quantile(.025),upper=t[k][1:].quantile(.975),draws=len(t)-1,selected_small=(t.C[1:]==.03).sum()) for k in t.columns[1:]],'refit',12)
if __name__=='__main__':run()
