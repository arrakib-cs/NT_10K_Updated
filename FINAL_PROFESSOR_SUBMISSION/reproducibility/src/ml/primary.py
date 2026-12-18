"""Conditional proxy comparisons only. No market-file scores or supplied financials in forecasting."""
import hashlib
import numpy as np
import pandas as pd
from scipy.sparse import hstack,csr_matrix
from scipy.special import logit
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier,ExtraTreesClassifier,HistGradientBoostingClassifier
from sklearn.preprocessing import StandardScaler,SplineTransformer
from sklearn.svm import LinearSVC
from sklearn.pipeline import make_pipeline
from sklearn.metrics import log_loss,roc_curve,precision_recall_curve
from sklearn.decomposition import NMF
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from statsmodels.stats.multitest import multipletests
from threadpoolctl import threadpool_limits
from src.ml.benchmarks import data
from src.ml.design import Y,WHEN,MATURE,STRUCTURED,HISTORY
from src.ml.extension import window,deadline,template,latent_design
from src.ml.scoring import cluster_weights,bootstrap_scores,evaluate,intervals
from src.features.primary import fit_scores,RAW,SETS
from src.utils.core import KEY,EVENTS,require,save
SEED=104729
ALG='Logit Ridge Lasso Elastic GAM RF ExtraTrees Histogram XGBoost LightGBM CatBoost SVM'.split()
EDGES=[(a,b,next(iter(set(v)-set(u)))) for a,u in SETS.items() for b,v in SETS.items()
       if set(u)<set(v) and len(v)==len(u)+1]
H=['T_prior_periods','T_n_all','T_mean_delay','history_days']
BASE=H+STRUCTURED
def estimator(name,j):
    from xgboost import XGBClassifier
    from lightgbm import LGBMClassifier
    from catboost import CatBoostClassifier
    c=[.03,.3][j]
    depth=[3,5][j]
    kw=dict(random_state=SEED,n_estimators=64,max_depth=depth,n_jobs=1)
    def lr(**opts):return LogisticRegression(C=c,random_state=SEED,max_iter=3000,**opts)
    return dict(Logit=lambda:LogisticRegression(penalty=None,max_iter=3000),
      Ridge=lr,Lasso=lambda:lr(penalty='l1',solver='liblinear'),
      Elastic=lambda:lr(solver='saga',penalty='elasticnet',l1_ratio=.5),
      GAM=lambda:make_pipeline(SplineTransformer(n_knots=4,degree=2,include_bias=False),lr()),
      RF=lambda:RandomForestClassifier(**kw,min_samples_leaf=12),
      ExtraTrees=lambda:ExtraTreesClassifier(**kw,min_samples_leaf=12),
      Histogram=lambda:HistGradientBoostingClassifier(max_iter=64,max_depth=depth,early_stopping=False,random_state=SEED),
      XGBoost=lambda:XGBClassifier(**kw,learning_rate=.06,tree_method='hist'),
      LightGBM=lambda:LGBMClassifier(**kw,learning_rate=.06,verbosity=-1,force_col_wise=True),
      CatBoost=lambda:CatBoostClassifier(iterations=64,depth=depth,learning_rate=.06,random_seed=SEED,
               thread_count=1,allow_writing_files=False,verbose=False),
      SVM=lambda:LinearSVC(C=c,dual=False,max_iter=3000,random_state=SEED))[name]()

def fit(name,j,a,b,y):
    model=estimator(name,j)
    if name=='SVM':
        # Platt map fitted on an inner temporal tail, never on external test labels.
        cut=int(len(y)*.8)
        model.fit(a[:cut],y[:cut])
        cal=estimator('Ridge',1).fit(model.decision_function(a[cut:])[:,None],y[cut:])
        return cal.predict_proba(model.decision_function(b)[:,None])[:,1],model
    if name=='LightGBM':
        a,b=pd.DataFrame(a),pd.DataFrame(b)
    model.fit(a,y)
    return model.predict_proba(b)[:,1],model

def features(train,test):
    x,z=fit_scores(train,test)
    cols=BASE+['T_raw']
    fill=SimpleImputer(strategy='median',keep_empty_features=True)
    a,b=fill.fit_transform(train[cols]),fill.transform(test[cols])
    l,h=np.quantile(a,[.01,.99],axis=0)
    # Keep rare indicators as observed.
    l[len(H):]=-np.inf
    h[len(H):]=np.inf
    scale=StandardScaler()
    a,b=scale.fit_transform(a.clip(l,h)),scale.transform(b.clip(l,h))
    for v,w in [(x,a),(z,b)]:
        v[BASE]=w[:,:-1]
    sc=StandardScaler().fit(x.drop(columns=BASE))
    for v in (x,z):v[sc.feature_names_in_]=sc.transform(v[sc.feature_names_in_])
    return x,z

def prepare(frame,start,end,rolling=False):
    train,test,_=window(frame,start,end)
    if rolling:train=train[train[WHEN].dt.year>=start-7]
    if start<2020:test=test[test[MATURE]<deadline(2020)]
    train,test=train.dropna(subset=RAW),test.dropna(subset=RAW)
    require(train[MATURE].max()<deadline(start) and set(train[KEY]).isdisjoint(test[KEY]),'lookahead')
    x,z=features(train,test)
    return train,test,x,z

def calibration(y,p):
    if np.ptp(p)<1e-10 or len(np.unique(y))<2:return np.nan,np.nan
    m=LogisticRegression(penalty=None,max_iter=1000,tol=1e-9).fit(logit(np.clip(p,1e-7,1-1e-7))[:,None],y)
    return float(m.intercept_[0]),float(m.coef_[0,0])

def run(panel,out):
    with threadpool_limits(1): _run(panel,out)

def _run(panel,out):
    frame=data(EVENTS).merge(panel[[KEY,*RAW,*H[:3],'ff12']],on=KEY,how='left',validate='1:1')
    frame['shingles']=frame.text.map(template)
    folds=[prepare(frame,i,k) for i,k in [(2013,2016),(2016,2020),(2020,2025)]]
    train,test,x,z=folds[-1]
    y=test[Y].to_numpy()
    ids=hashlib.sha256('|'.join(test[KEY]).encode()).hexdigest()
    preds,meta,tuning,importance,comparisons,group={},[],[],[],[],[]
    def record(name,p,algorithm,family,spec,choice=None):
        require(name not in preds and len(p)==len(y) and np.isfinite(p).all(),'invalid forecasts')
        preds[name]=p
        ci,cs=calibration(y,p)
        meta.append(dict(model=name,algorithm=algorithm,family=family,spec=spec,choice=choice,
            sample_sha256=ids,firms=test.gvkey.nunique(),calibration_intercept=ci,calibration_slope=cs,**evaluate(y,p)))
    for alg in ALG:
        print(alg,flush=True)
        for fam in ('composite','separate'):
            for spec,subset in SETS.items():
                name=alg+'_'+fam+'_'+spec
                cols=BASE+(([spec] if subset else []) if fam=='composite' else list(subset))
                loss=[]
                for j in range(1 if alg=='Logit' else 2):
                    vals=[]
                    for a,b,u,v in folds[:-1]:
                        p,_=fit(alg,j,u[cols].values,v[cols].values,a[Y].values)
                        vals.append(log_loss(b[Y],p))
                        tuning.append(dict(model=name,trial=j,origin=b[WHEN].dt.year.min(),train=len(a),
                            validation=len(b),latest_outcome=a[MATURE].max().date(),log_loss=vals[-1]))
                    loss.append(np.mean(vals))
                j=int(np.argmin(loss))
                p,m=fit(alg,j,x[cols].values,z[cols].values,train[Y].values)
                record(name,p,alg,fam,spec,j)
                if alg=='Ridge' and spec=='M1':
                    imp=permutation_importance(m,z[cols].values,y,scoring='neg_log_loss',n_repeats=20,random_state=SEED)
                    importance.extend(dict(model=name,feature=f,mean_loss_change=q,sd=r)
                         for f,q,r in zip(cols,imp.importances_mean,imp.importances_std))
            prefix=alg+'_'+fam+'_'
            comparisons.extend((prefix+b,prefix+a,c) for a,b,c in EDGES+[('M0','M1','CTI')])
    def extra(label,cols,block=None,j=0):
        a,b=x[cols].values,z[cols].values
        if block is not None:
            a,b=[hstack([csr_matrix(v),csr_matrix(w)],format='csr') for v,w in zip((a,b),block)]
        p,_=fit('Ridge',j,a,b,train[Y].values)
        record(label,p,'Ridge','extra',label,j)
    record('rate',np.full(len(y),train[Y].mean()),'Mean','extra','rate')
    for k,cols in [('history',H),('history_T',H+['T']),('structured',BASE),('overlap',BASE+['T']),
                   ('plus_M1',BASE+['T','M1']),('plus_CI',BASE+['T','C','I']),('score_only',['M1']),
                   ('PCA',BASE+['M1_pca']),('domain',BASE+['M1_domain']),('rank',BASE+['M1_rank'])]:
        extra(k,cols)
    word,char,svd,hashes=latent_design(train.text,test.text)
    topic=NMF(n_components=10,init='nndsvda',max_iter=500,random_state=SEED)
    topics=topic.fit_transform(word[0]),topic.transform(word[1])
    extra('word_only',[],word,1)
    for k,block in [('words',word),('characters',char),('latent',svd),('topics',topics)]:
        extra(k,BASE+['T','M1'],block)
    record('blend',np.mean([preds[k] for k in ['words','characters','latent','topics','plus_M1']],axis=0),
           'FixedMean','extra','blend')
    a,b,u,v=prepare(frame,2020,2025,True)
    require(b[KEY].equals(test[KEY]),'rolling IDs')
    p,_=fit('Ridge',0,u[BASE+['T','M1']].values,v[BASE+['T','M1']].values,a[Y].values)
    record('rolling',p,'Ridge','extra','rolling',0)
    comparisons.extend([(k,base,k) for k,base in [('history','rate'),('history_T','history'),('overlap','history_T'),
        ('plus_M1','overlap'),('plus_CI','overlap'),('rolling','plus_M1')]+[(k,'plus_M1') for k in ['words','characters','latent','topics','blend']]])
    weights=cluster_weights(test.gvkey,1000,SEED)
    estimates={r['model']:r for r in meta}
    draws={k:bootstrap_scores(y,p,weights)[['roc_auc','log_loss','brier','average_precision']] for k,p in preds.items()}
    levels,pairs=intervals(draws,estimates,[(k,b) for k,b,c in comparisons])
    tags={(k,b):c for k,b,c in comparisons}
    def change(r):
        d=(draws[r.model][r.metric]-draws[r.reference][r.metric]).values
        return (1+np.count_nonzero(np.abs(d-r.estimate)>=abs(r.estimate)))/(1+len(d))
    pairs['added']=[tags[k,b] for k,b in zip(pairs.model,pairs.reference)]
    pairs['p_centered']=[change(r) for r in pairs.itertuples()]
    pairs['p_holm']=multipletests(pairs.p_centered,method='holm')[1]
    cal,curves=[],[]
    for name,p in preds.items():
        for var,s in [('year',test[WHEN].dt.year),('unseen',test.unseen),('novel',test.novel),('industry',test.ff12)]:
            for level,ii in s.reset_index(drop=True).groupby(s.reset_index(drop=True)).groups.items():
                if len(ii)>=10 and len(np.unique(y[ii]))==2:
                    group.append(dict(model=name,group=var,level=level,**evaluate(y[ii],p[ii])))
        if name not in ['Ridge_composite_M0','Ridge_composite_M1','overlap','plus_M1','blend']: continue
        f,t,_=roc_curve(y,p)
        pr,re,_=precision_recall_curve(y,p)
        for key,a,b in [('ROC',f,t),('PR',re,pr)]:
            curves.extend(dict(model=name,curve=key,x=i,y=j) for i,j in zip(a,b))
        for ix in np.array_split(np.argsort(p),5):
            cal.append(dict(model=name,n=len(ix),forecast=p[ix].mean(),observed=y[ix].mean()))
    private=test[[KEY,'gvkey',Y,WHEN,MATURE,'novel','unseen']].reset_index(drop=True)
    save(pd.concat([private,pd.DataFrame(preds)],axis=1),out/'private_predictions.csv')
    for k,d in dict(metrics=meta,paired=pairs,intervals=levels,groups=group,calibration=cal,curves=curves,
             validation=tuning,importance=importance,gates=[dict(algorithm=a,spec=s,eligible=0,
             status='BLOCKED_DATA_REQUIRED',requirement='verified financial vintages, outcomes and score validation')
             for a in ALG for s in SETS]).items():save(pd.DataFrame(d),out/('ml_'+k+'.csv'))
    save(dict(n=len(y),firms=test.gvkey.nunique(),positive=int(y.sum()),train=len(train),forecast_count=len(meta),
        unseen=int(test.unseen.sum()),novel=int(test.novel.sum()),vocabularies=hashes,sample_sha256=ids,
        latest_train_label=str(train[MATURE].max()),first_test_origin=str(test[WHEN].min())),out/'ml_summary.json')
