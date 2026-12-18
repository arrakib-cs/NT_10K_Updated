"""Only historical evaluation. No financial features or certified legal claims."""
from .base import *
from TRUST_SCORE_V2.models import transform,proof
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import log_loss
from scipy.sparse import hstack,csr_matrix
from src.ml.scoring import cluster_weights,bootstrap_scores,evaluate,intervals
from src.ml.primary import calibration
from study.analysis import capture
from threadpoolctl import threadpool_limits
from statsmodels.stats.multitest import multipletests
SEED=104729
def frame():
    d=pd.read_csv(P/'labels.csv',dtype={KEY:str,'gvkey':str})
    q=pd.read_csv(P/'signals.csv',dtype={KEY:str})
    text=base()[[KEY,'ff12','notice_year','narrative_clean','PART2_A_CHECK','PART2_C_CHECK','PART4_3_CHECK','word_count','financial_period','latest_notice']]
    g=d.merge(q,on=KEY,validate='1:1').merge(text,on=KEY,validate='1:1')
    for col in ['word_count','PART2_A_CHECK','PART2_C_CHECK','PART4_3_CHECK','notice_year']:
        g[col]=pd.to_numeric(g[col],errors='coerce')
    g['words']=np.log1p(g.word_count)
    g['month']=g.notice_date.str[5:7].astype(int)
    g['H']=np.log1p(g.prior_count)
    g['K']=np.log1p(g.prior_known)
    g['nohistory']=g['T'].isna().astype(int)
    g['delay']=np.log1p(g.prior_delay)
    g['year']=g.notice_date.str[:4].astype(int)
    require(g.year.between(2000,2024).all() and len(g)==7460,'scope')
    return g.sort_values(['notice_date',KEY])
def split(g,start,end,cols):
    cut=(pd.Timestamp(start,1,1)-pd.Timedelta(days=7)).date().isoformat()
    a=g[(g.year<start)&(g.provided_actual_date<cut)].dropna(subset=cols)
    b=g[g.year.between(start,end-1)].dropna(subset=cols)
    if start<2020:b=b[b.provided_actual_date<'2019-12-25']
    require(a.provided_actual_date.max()<cut<b.notice_date.min() and not set(a[KEY])&set(b[KEY]),'embargo')
    return a,b
def learner(name,c):
    if name in ('LR','Ridge','LASSO','Elastic'):
        return LogisticRegression(penalty={'LR':None,'Ridge':'l2','LASSO':'l1','Elastic':'elasticnet'}[name],
            C=c,solver={'LASSO':'liblinear','Elastic':'saga'}.get(name,'lbfgs'),l1_ratio=.5 if name=='Elastic' else None,
            random_state=SEED,max_iter=20000,tol=1e-4)
    if name=='RF':return RandomForestClassifier(n_estimators=100,min_samples_leaf=int(c),max_features='sqrt',n_jobs=2,random_state=SEED)
    if name=='XGB':
        from xgboost import XGBClassifier
        return XGBClassifier(n_estimators=70,learning_rate=.06,max_depth=int(c),n_jobs=2,random_state=SEED,tree_method='hist')
    if name=='LGB':
        from lightgbm import LGBMClassifier
        return LGBMClassifier(n_estimators=70,learning_rate=.06,max_depth=int(c),num_leaves=2**int(c),n_jobs=2,verbosity=-1,random_state=SEED)
    if name=='Cat':
        from catboost import CatBoostClassifier
        return CatBoostClassifier(iterations=70,depth=int(c),learning_rate=.06,verbose=False,allow_writing_files=False,thread_count=2,random_seed=SEED)
    raise ValueError(name)
GRID={'LR':[1.],'Ridge':[.03,.1,.3,1.],'LASSO':[.1,1.],'Elastic':[.1,1.],'RF':[5,15],'XGB':[2,4],'LGB':[2,4],'Cat':[3,5]}
def matrices(a,b):
    history=['H','K','T','delay','prior_last','nohistory'];cues=['plan','conditional','denial']
    cols=history+cues+['month','PART2_A_CHECK','PART4_3_CHECK','PART2_C_CHECK','words','severity','template']
    med=a[cols].median()
    require(not med.isna().any(),'empty feature')
    norm=StandardScaler()
    nums=[norm.fit_transform(a[cols].fillna(med)),norm.transform(b[cols].fillna(med))]
    for x,y in zip(nums,[a,b]):
        x[:,4:12]=y[cols[4:12]].fillna(med).to_numpy(float)
        x[:,13:]=y[cols[13:]].fillna(med).to_numpy(float)
    toks=[]
    for kind,grams,limit in [('word',(1,2),300),('char_wb',(3,4),650)]:
        tf=TfidfVectorizer(analyzer=kind,ngram_range=grams,min_df=3,max_features=limit,sublinear_tf=True)
        toks.append([tf.fit_transform(a.narrative_clean),tf.transform(b.narrative_clean)])
    result=[]
    for i,x in enumerate(nums):
        result.append({'B1':x[:,:6],'B2':x[:,:9],'B3':hstack([csr_matrix(x),toks[0][i],toks[1][i]],format='csr'),
            'words':hstack([csr_matrix(x),toks[0][i]],format='csr'),'chars':hstack([csr_matrix(x),toks[1][i]],format='csr')})
    return result
def proba(model,c,a,x,z):
    import warnings
    from sklearn.exceptions import ConvergenceWarning
    with warnings.catch_warnings():
        warnings.filterwarnings('error',category=ConvergenceWarning)
        warnings.filterwarnings('ignore',message='X does not have valid feature names.*')
        return learner(model,c).fit(x,a.late).predict_proba(z)[:,1]
def fingerprint(d):return sha('|'.join(d[KEY]))
def inference(b,pred,out):
    y=b.late.to_numpy(float)
    W=cluster_weights(b.gvkey,2000,SEED)
    sims={}
    for k,p in pred.items():
        s=bootstrap_scores(y,p,W)[['log_loss','brier','roc_auc','pr_auc']]
        s['captured_per_100']=capture(y,p,W)[s.index];sims[k]=s
    pairs=[('B1','B0'),('B2','B1'),('B3','B2'),('B4','B3'),('B5','B3'),('B6','B3'),('B4','B6'),('B4','B2'),('M1','M0')]
    pairs+=[(algo+'_B4',algo+'_B3') for algo in GRID]
    pairs+=[(m,n) for m,v in SETS.items() for n,w in SETS.items() if len(v)==len(w)+1 and set(w)<set(v)]
    levels,dif=intervals(sims,pd.DataFrame(out).set_index('model').to_dict('index'),pairs)
    def pv(r):
        f=sims[r.model][r.metric]-sims[r.reference][r.metric]
        return (1+(abs(f-r.estimate)>=abs(r.estimate)).sum())/(1+len(f))
    dif['centered_p']=[pv(r) for r in dif.itertuples()];dif['holm']=multipletests(dif.centered_p,method='holm')[1]
    save(levels,'ML_intervals');save(dif,'ML_pairs')

def run():
    with threadpool_limits(1):fit_all()
def fit_all():
    g=frame();g=g[g.main]
    held=[];bounds=[];dev=[];out=[];pred={};proofs=[]
    for start,end in [(2010,2013),(2013,2016),(2016,2020),(2020,2025)]:
        a,b=split(g,start,end,list('CTI'))
        x,z=matrices(a,b)
        for m in list(SETS)[1:]:
            u,w,par=transform(a,b,list(SETS[m]))
            bounds.append(dict(scope='matched',spec=m,start=start,**par))
            x[m]=hstack([x['B3'],u[:,None]],format='csr');z[m]=hstack([z['B3'],w[:,None]],format='csr')
            if start==2020:
                held.append(pd.DataFrame({KEY:b[KEY],'spec':m,'score':w,'scope':'matched'}))
        x['B4']=x['M1'];z['B4']=z['M1']
        print('window',start,len(a),len(b),flush=True)
        if start<2020:
            for algo,grid in GRID.items():
                for stage in ['B3','B4']:
                    for c in grid:
                        p=proba(algo,c,a,x[stage],z[stage])
                        dev.append(dict(algorithm=algo,stage=stage,c=c,start=start,n=len(a),validation=len(b),train=fingerprint(a),
                            valid=fingerprint(b),max_maturity=a.provided_actual_date.max(),loss=log_loss(b.late,p)))
            continue
        choice=pd.DataFrame(dev)
        selected=choice.groupby(['algorithm','stage','c']).loss.mean().unstack().idxmin(axis=1)
        choice['chosen']=[r.c==selected.loc[(r.algorithm,r.stage)] for r in choice.itertuples()]
        save(choice,'development')
        for algo in GRID:
            for stage in ['B3','B4']:
                pred[algo+'_'+stage]=proba(algo,float(selected.loc[(algo,stage)]),a,x[stage],z[stage])
        for m in ['B1','B2','B3','words','chars',*list(SETS)[1:]]:
            pred[m]=proba('Ridge',.1,a,x[m],z[m])
        pred['B0']=np.full(len(b),a.late.mean())
        pred['M0']=pred['B3'];pred['B4']=pred['M1']
        def cat(mat,add):return hstack([mat,csr_matrix(add)],format='csr')
        pred['B5']=proba('Ridge',.1,a,cat(x['B3'],a[list('CTI')].values),cat(z['B3'],b[list('CTI')].values))
        # Staged filing reliability is the estimated chance of meeting the screen. No in-sample labels in meta-training.
        oof=np.full(len(a),np.nan)
        for yr in sorted(a.year.unique()):
            past=a[(a.year<yr)&(a.provided_actual_date<(pd.Timestamp(yr,1,1)-pd.Timedelta(days=7)).date().isoformat())]
            mask=a.year.eq(yr)
            if past.late.nunique()<2:continue
            cols=['H','K','T','delay','prior_last','nohistory','plan','conditional','denial']
            sc=StandardScaler()
            train,valid=sc.fit_transform(past[cols]),sc.transform(a.loc[mask,cols])
            train[:,4:]=past[cols[4:]].values
            valid[:,4:]=a.loc[mask,cols[4:]].values
            oof[mask]=1-proba('Ridge',.1,past,train,valid)
        # Hold unavailable initial folds at a neutral zero contribution after centering. Never fill Trust.
        center=np.nanmean(oof)
        pred['B6']=proba('Ridge',.1,a,cat(x['B3'],np.nan_to_num(oof-center)[:,None]),cat(z['B3'],(1-pred['B2']-center)[:,None]))
        save(pd.DataFrame({KEY:a[KEY],'oof':oof}),'reliability',True)
        def record(k,scope,a,b,p):
            y=b.late.to_numpy(float)
            p=np.clip(p,1e-12,1-1e-12)
            inter,slope=calibration(y,p)
            ev=evaluate(y,p)
            ev['captured_per_100']=capture(y,p,np.ones((1,len(y))))[0]
            out.append(dict(scope=scope,model=k,train=len(a),test=len(b),positive=int(y.sum()),firms=b.gvkey.nunique(),
                train_hash=fingerprint(a),test_hash=fingerprint(b),intercept=inter,slope=slope,**ev))
            proofs.extend(proof(y,p,scope+'_'+k))
        pred={k:np.clip(p,1e-12,1-1e-12) for k,p in pred.items()}
        for k,p in pred.items():record(k,'matched',a,b,p)
        save(pd.concat([b[[KEY,'gvkey','late']].reset_index(drop=True),pd.DataFrame(pred)],axis=1),'predictions',True)
        inference(b,pred,out)
    cache={}
    for m,parts in SETS.items():
        a,b=split(g,2020,2025,list(parts))
        key=fingerprint(a),fingerprint(b)
        if key not in cache:cache[key]=matrices(a,b)
        xx,zz=[mat['B3'] for mat in cache[key]]
        if parts:
            u,w,par=transform(a,b,list(parts))
            bounds.append(dict(scope='available',spec=m,start=2020,**par))
            xx=cat(xx,u[:,None]);zz=cat(zz,w[:,None])
            held.append(pd.DataFrame({KEY:b[KEY],'spec':m,'score':w,'scope':'available'}))
        record(m,'available',a,b,proba('Ridge',.1,a,xx,zz))
    save(out,'ML');save(bounds,'bounds');save(proofs,'proof');save(pd.concat(held),'held_scores',True)
    save(pd.concat(held).groupby(['scope','spec']).score.describe().reset_index(),'score_distributions')
if __name__=='__main__':run()

