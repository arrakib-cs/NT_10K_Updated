"""Matched ridge experiments with a fixed historical bridge. No prospective cohort access."""
import hashlib
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix,hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import log_loss
from sklearn.preprocessing import StandardScaler
from statsmodels.stats.multitest import multipletests
from src.ml.extension import window,template,deadline,dense_design,learner,CFG
from src.ml.benchmarks import FULL,data
from src.ml.design import HISTORY,STRUCTURED,Y,MATURE
from src.ml.primary import BASE,H,features
from src.ml.scoring import evaluate,cluster_weights,bootstrap_scores,intervals
from src.features.primary import RAW,SETS
from src.utils.core import EVENTS,KEY,save,require,AUDIT
from phase_next.measurement import C,I
GRID=[.03,.1,.3,1.]
PATH=['classic','changed_history','no_style','raw_history','explicit_T','current_M1']
def token(train,test,extended=False):
    v=TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5 if extended else 4),sublinear_tf=True,
                       max_features=6000 if extended else CFG['char_terms'],min_df=CFG['min_df'])
    return v.fit_transform(train.text),v.transform(test.text)

def block(a,b):
    x,z=dense_design(a,b)
    u,v=features(a,b)
    tok=token(a,b)
    more=token(a,b,True)
    detail=C+I
    norm=StandardScaler()
    ctx=norm.fit_transform(np.log1p(a[detail])),norm.transform(np.log1p(b[detail]))
    # Transform the alternative history with the same numerical recipe as the original.
    h,j=a[H].values,b[H].values
    require(np.isfinite(h).all() and np.isfinite(j).all(),'history missing')
    l,r=np.quantile(h,[.01,.99],axis=0)
    hist=StandardScaler()
    hh=hist.fit_transform(np.log1p(h.clip(l,r))),hist.transform(np.log1p(j.clip(l,r)))
    def design(i,old,new):
        def cat(*xs):return hstack([csr_matrix(t) for t in xs],format='csr')
        style=old[:,len(HISTORY):]
        structured=old[:,len(HISTORY)+1:len(HISTORY)+1+len(STRUCTURED)]
        raw=new[BASE].values
        require(np.allclose(structured,new[STRUCTURED].values),'different structured cues')
        require(np.ptp(style[:,0])==0 and abs(style[0,0])<1e-9,'nonconstant missing indicator')
        mat=dict(classic=cat(old,tok[i]),changed_history=cat(hh[i],style,tok[i]),
                 no_style=cat(hh[i],structured,tok[i]),raw_history=cat(raw,tok[i]),
                 explicit_T=cat(raw,new[['T']].values,tok[i]),
                 current_M1=cat(raw,new[['T','M1']].values,tok[i]),
                 numeric=cat(old),numeric_M1=cat(old,new[['M1']].values),context=cat(old,new[['M1']].values,tok[i],ctx[i]),
                 wider=cat(old,new[['M1']].values,more[i]),separate=cat(old,new[['C','T','I']].values,tok[i]))
        for k in SETS:
            mat[k]=mat['classic'] if k=='M0' else cat(old,new[[k]].values,tok[i])
        return mat
    return design(0,x,u),design(1,z,v)

def predict(a,x,z,c):
    return learner('Ridge_chars',c).fit(x,a[Y]).predict_proba(z)[:,1]

def fingerprint(d):return hashlib.sha256('|'.join(d[KEY]).encode()).hexdigest()
def run(panel,context,out,private):
    f=data(EVENTS).merge(panel[[KEY,*RAW,*H[:3]]],on=KEY,validate='1:1').merge(context,on=KEY,validate='1:1')
    f['shingles']=f.text.map(template)
    validation=[]
    for start,stop in [(2010,2013),(2013,2016),(2016,2020)]:
        a,b,_=window(f,start,stop)
        a=a.dropna(subset=RAW);b=b.loc[b[MATURE]<deadline(2020)].dropna(subset=RAW)
        x,z=block(a,b)
        for name in x:
            if name=='M0':continue
            for c in GRID:
                pred=predict(a,x[name],z[name],c)
                validation.append(dict(start=start,model=name,C=c,loss=log_loss(b[Y],pred),n_train=len(a),n_valid=len(b),
                   latest_fit=a[MATURE].max().date(),latest_valid=b[MATURE].max().date(),train_sha256=fingerprint(a),valid_sha256=fingerprint(b)))
    dev=pd.DataFrame(validation)
    chosen=dev.groupby(['model','C']).loss.mean().unstack().idxmin(axis=1).to_dict()
    chosen['M0']=chosen['classic']
    dev['chosen']=dev.C.eq(dev.model.map(chosen))
    save(dev,out/'development.csv')
    save(chosen,out/'development_choices.json')
    # Historical full fit is the only intentionally different training sample.
    train,test,_=window(f,2020,2025)
    a=train.dropna(subset=RAW);b=test.dropna(subset=RAW)
    xx,zz=dense_design(train,test)
    ta,tb=token(train,test)
    anchor=predict(train,hstack([csr_matrix(xx),ta],format='csr'),hstack([csr_matrix(zz),tb],format='csr'),1.)
    def agreed(path,k,d,ref):
        old=pd.read_csv(path,dtype={KEY:str})
        if 'period' in old:old=old[old.period.eq('main')]
        old=old.set_index(KEY).loc[d[KEY]]
        require(np.array_equal(old[Y],d[Y]) and np.max(np.abs(old[k].values-ref))<1e-7,'forecast drift '+k)
    agreed(AUDIT/'extension/predictions.csv','Ridge_chars',test,anchor)
    preds={'original':pd.Series(anchor,index=test.index).loc[b.index].values}
    x,z=block(a,b)
    for k in x:
        if k!='M0':preds['tuned_'+k]=predict(a,x[k],z[k],chosen[k])
        if k in PATH:preds[k]=predict(a,x[k],z[k],1.)
    preds['tuned_M0']=preds['tuned_classic']
    preds['current_fixed']=predict(a,x['current_M1'],z['current_M1'],.03)
    agreed(AUDIT/'primary/private_predictions.csv','characters',b,preds['current_fixed'])
    pairs=list(zip(PATH+['current_fixed'],['original']+PATH))+[('current_fixed','original'),('tuned_classic','classic'),
       ('tuned_current_M1','current_fixed'),('tuned_current_M1','tuned_classic'),('tuned_M1','tuned_numeric_M1'),
       ('tuned_M0','tuned_numeric'),('tuned_numeric_M1','tuned_numeric'),('tuned_separate','tuned_M1'),
       ('tuned_context','tuned_M1'),('tuned_wider','tuned_M1'),('tuned_M1','tuned_M0')]
    pairs += [('tuned_'+k,'tuned_'+j) for k,s in SETS.items() for j,t in SETS.items() if set(t)<set(s) and len(s)==len(t)+1]
    y=b[Y].values
    W=cluster_weights(b.gvkey,2000,104729)
    detail={k:evaluate(y,v) for k,v in preds.items()}
    draws={k:bootstrap_scores(y,v,W)[['roc_auc','log_loss','brier']] for k,v in preds.items()}
    levels,delta=intervals(draws,detail,pairs)
    def pval(r):
        z=(draws[r.model][r.metric]-draws[r.reference][r.metric]).values
        return (1+np.sum(np.abs(z-r.estimate)>=abs(r.estimate)))/(len(z)+1)
    delta['p_centered']=[pval(r) for r in delta.itertuples()]
    delta['holm']=multipletests(delta.p_centered,method='holm')[1]
    metrics=[]
    for k,t in detail.items():
        v=train if k=='original' else a
        metrics.append(dict(model=k,train=len(v),train_sha256=fingerprint(v),test_sha256=fingerprint(b),firms=b.gvkey.nunique(),
             C=chosen[k[6:]] if k.startswith('tuned_') else (.03 if k=='current_fixed' else 1.),**t))
    save(pd.DataFrame(metrics),out/'matched_metrics.csv')
    save(levels,out/'matched_intervals.csv')
    save(delta,out/'matched_differences.csv')
    save(pd.concat([b[[KEY,'gvkey',Y]].reset_index(drop=True),pd.DataFrame(preds)],axis=1),private/'matched_predictions.csv')
    return pd.DataFrame(metrics)

