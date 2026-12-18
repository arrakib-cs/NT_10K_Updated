"""Matched, fixed-family comparisons. No retrospective score columns enter forecasts."""
from .panel import *
from src.ml.primary import ALG,EDGES,estimator,fit,calibration
from src.ml.scoring import evaluate,cluster_weights,bootstrap_scores
from study.analysis import capture
from TRUST_SCORE_V2.models import proof
from sklearn.preprocessing import StandardScaler
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import log_loss
from sklearn.exceptions import ConvergenceWarning
from sklearn.decomposition import TruncatedSVD,NMF
from threadpoolctl import threadpool_limits
from scipy.sparse import csr_matrix,hstack,issparse
import warnings,hashlib
TEXT=['Words','Characters','Strong']
ALL=ALG+TEXT
BASE=['month','PART2_A_CHECK','PART2_C_CHECK','PART4_3_CHECK','words','severity','template']
HIST=['log_n','log_delay','prior_last_fail']
def join(x,w):
    if w is None:return x
    if issparse(x) or issparse(w):return hstack([csr_matrix(x),csr_matrix(w)],format='csr')
    return np.column_stack([x,w])
def score(a,b,spec,family,alt=None):
    cols=list(SETS[spec])
    if not cols:return None,None,{}
    if alt:cols[cols.index('T')]=alt
    u,v,t,z,par=norm(a,b,cols)
    if family=='A':u,v=t[:,None],z[:,None]
    scale=StandardScaler()
    return scale.fit_transform(u),scale.transform(v),par
def inputs(a,b,extras=False):
    versions={}
    for name,cols in [('base',BASE),('history',HIST),('full',BASE+HIST)]:
        for df in (a,b):
            df['log_n']=np.log1p(df.prior_periods);df['log_delay']=np.log1p(df.prior_mean_days)
        med=a[cols].median()
        require(med.notna().all(),'empty baseline')
        sc=StandardScaler()
        versions[name]=(sc.fit_transform(a[cols].fillna(med)),sc.transform(b[cols].fillna(med)))
    marks={}
    if extras:
        for key,kind,rng,cap in [('word','word',(1,2),300),('char','char_wb',(3,4),650)]:
            tf=TfidfVectorizer(analyzer=kind,ngram_range=rng,max_features=cap,min_df=3,sublinear_tf=True)
            versions[key]=tf.fit_transform(a.narrative_clean.fillna('')),tf.transform(b.narrative_clean.fillna(''))
            marks[key]=hashlib.sha256(('\n'.join(tf.get_feature_names_out())).encode()+tf.idf_.tobytes()).hexdigest()
        for name,keys in [('Words',['full','word']),('Characters',['full','char']),('Strong',['full','word','char'])]:
            versions[name]=tuple(hstack([csr_matrix(versions[k][j]) for k in keys],format='csr') for j in [0,1])
    return versions,marks
def predict(alg,j,x,z,y,a):
    with warnings.catch_warnings():
        warnings.simplefilter('error',ConvergenceWarning)
        if alg=='Mean':p=np.full(z.shape[0],y.mean())
        elif alg=='SVM':
            cut=int(.8*len(a));day=a.notice_date.iloc[cut]
            first=(a.provided_actual_date<day).to_numpy()&(np.arange(len(a))<cut)
            model=estimator('SVM',j).fit(x[first],y[first])
            c=estimator('Ridge',1).fit(model.decision_function(x[cut:])[:,None],y[cut:])
            p=c.predict_proba(model.decision_function(z)[:,None])[:,1]
        else:
            try:p,_=fit(alg if alg in ALG else 'Ridge',j,x,z,y)
            except ConvergenceWarning:
                obj=estimator(alg if alg in ALG else 'Ridge',j)
                obj.set_params(max_iter=30000);p=obj.fit(x,y).predict_proba(z)[:,1]
    require(np.isfinite(p).all(),'probability')
    return np.clip(p,1e-12,1-1e-12)
def metrics(a,b,p,target):
    y=b[target].to_numpy(int)
    r=evaluate(y,p);i,s=calibration(y,p)
    caught=capture(y,p,np.ones((1,len(y))))[0]
    return dict(train=len(a),train_firms=a.gvkey.nunique(),train_positive=int(a[target].sum()),test=len(b),firms=b.gvkey.nunique(),
        positive=int(y.sum()),negative=int(len(y)-y.sum()),last_maturity=a.provided_actual_date.max(),train_hash=fingerprint(a),test_hash=fingerprint(b),
        **r,npv=rate(r['tn'],r['tn']+r['fn']),intercept=i,slope=s,captured_per_100=caught,top_decile_recall=caught/100/y.mean())
def job():
    g=frame()
    folds=[]
    matrices=[];vocab=[];tune=[];dev=[];final=[];private=[];proofs=[];refs=[];held=[]
    for i,(start,end) in enumerate(CFG['folds']):
        a,b=split(g,start,end,'CTI')
        a=a.copy();b=b.copy()
        blocks,marks=inputs(a,b,True)
        vocab.append(dict(start=start,train=fingerprint(a),**marks))
        folds.append((a,b,blocks))
        for name,mat in [('SVD',TruncatedSVD(n_components=16,random_state=SEED)),('Topics',NMF(n_components=10,init='nndsvda',max_iter=1000,random_state=SEED))]:
            x,z=blocks['word']
            with warnings.catch_warnings():
                warnings.simplefilter('error',ConvergenceWarning)
                u,v=mat.fit_transform(x),mat.transform(z)
            blocks[name]=tuple(join(arr,m) for arr,m in zip(blocks['full'],[u,v]))
        for k in list(SETS)[1:]+['Old','OldT','V2','V2T']:
            alt={'Old':'TIMELINESS_OLD','OldT':'TIMELINESS_OLD','V2':'T_V2','V2T':'T_V2'}.get(k)
            cols=list(SETS[k]) if not alt else [alt] if k.endswith('T') else ['C',alt,'I']
            u,v,t,s,par=norm(a,b,cols)
            refs.append(dict(scope='matched',start=start,spec=k,**par))
            if start==2020:
                held.append(pd.DataFrame({KEY:b[KEY],'spec':k,'scaled_score':s,**{col:v[:,m] for m,col in enumerate(cols)}}))
    def record(alg,fam,k,trial,idx,a,b,p,target='late',scope='matched'):
        model='.'.join([scope,alg,fam,k])
        entry=dict(model=model,scope=scope,algorithm=alg,family=fam,spec=k,trial=trial,target=target,origin=CFG['folds'][idx][0],**metrics(a,b,p,target))
        if idx<3:dev.append(entry);return
        final.append(entry)
        y=b[target].to_numpy(int)
        proofs.extend(proof(y,p,model))
        private.append(pd.DataFrame({KEY:b[KEY],'gvkey':b.gvkey,'model':model,'y':y,'p':p}))
    def block(alg,blocks):return blocks[alg] if alg in TEXT else blocks['base']
    selected={}
    for alg in ALL:
        print('fitting',alg,flush=True)
        loss=[]
        for j in range(1 if alg=='Logit' else 2):
            values=[]
            for i,(a,b,blocks) in enumerate(folds[:-1]):
                p=predict(alg,j,*block(alg,blocks),a.late.to_numpy(),a)
                ll=log_loss(b.late,p)
                tune.append(dict(algorithm=alg,trial=j,origin=CFG['folds'][i][0],loss=ll))
                values.append(ll)
            loss.append(np.mean(values))
        j=int(np.argmin(loss));selected[alg]=j
        for i,(a,b,blocks) in enumerate(folds):
            x,z=block(alg,blocks);y=a.late.to_numpy()
            cache={}
            for fam in 'AB':
                for k,t in SETS.items():
                    tag=(fam if len(t)>1 else 'A',k)
                    if tag not in cache:
                        u,v,_=score(a,b,k,fam)
                        cache[tag]=predict(alg,j,join(x,u),join(z,v),y,a)
                    record(alg,fam,k,j,i,a,b,cache[tag])
            for key,alt,k in [('Old','TIMELINESS_OLD','M1'),('OldT','TIMELINESS_OLD','M6'),('V2','T_V2','M1'),('V2T','T_V2','M6')]:
                u,v,_=score(a,b,k,'A',alt)
                record(alg,'reference',key,j,i,a,b,predict(alg,j,join(x,u),join(z,v),y,a))
            # Hold score inputs and cohort fixed, change the target separately.
            for k in ['M0','M1','Old']:
                u,v,_=score(a,b,'M1' if k=='Old' else k,'A','TIMELINESS_OLD' if k=='Old' else None)
                record(alg,'nominal',k,j,i,a,b,predict(alg,j,join(x,u),join(z,v),a.old.to_numpy(),a),'old')
    for i,(a,b,blocks) in enumerate(folds):
        j=selected['Ridge'];y=a.late.to_numpy()
        record('Mean','check','rate',0,i,a,b,np.full(len(b),y.mean()))
        u,v,_=score(a,b,'M1','A')
        h,t,_=score(a,b,'M6','A')
        text=[]
        for k in ['history','full','full_T','overlap_M1','score_only','word','SVD','Topics','Words','Characters']:
            x,z=blocks.get(k,blocks['full'])
            if k=='score_only':x,z=u,v
            if k in ('full_T','overlap_M1'):x,z=join(x,h),join(z,t)
            if k in ('overlap_M1','SVD','Topics','Words','Characters'):x,z=join(x,u),join(z,v)
            p=predict('Ridge',j,x,z,y,a)
            if k in ('overlap_M1','SVD','Topics','Words','Characters'):text.append(p)
            record('Ridge','check',k,j,i,a,b,p)
        record('FixedMean','check','blend',j,i,a,b,np.mean(text,axis=0))
        from src.features.primary import fit_scores
        def adapt(d):return d[['C','T','I']].set_axis(['C_raw','T_raw','I_raw'],axis=1)
        m,n=fit_scores(adapt(a),adapt(b))
        for k in ['M1_pca','M1_domain','M1_rank']:
            x,z=blocks['base'];scale=StandardScaler()
            p=predict('Ridge',j,join(x,scale.fit_transform(m[[k]])),join(z,scale.transform(n[[k]])),y,a)
            record('Ridge','check',k,j,i,a,b,p)
        for k,parts in SETS.items():
            aa,bb=split(g,*CFG['folds'][i],parts)
            aa=aa.copy();bb=bb.copy()
            x,z=inputs(aa,bb)[0]['base']
            u,v,par=score(aa,bb,k,'A')
            refs.append(dict(scope='available',start=CFG['folds'][i][0],spec=k,**par))
            record('Ridge','A',k,j,i,aa,bb,predict('Ridge',j,join(x,u),join(z,v),aa.late.to_numpy(),aa),scope='available')
        # Matched rolling sensitivity, alternative horizons compared on own common samples.
        for horizon in ['T_1','T_3','T_5','T_decay','rolling']:
            aa=a.copy();bb=b.copy()
            if horizon=='rolling':aa=aa[aa.year>=CFG['folds'][i][0]-7].copy()
            else:aa=aa.dropna(subset=[horizon]);bb=bb.dropna(subset=[horizon])
            x,z=inputs(aa,bb)[0]['base']
            for alt in (['T'] if horizon=='rolling' else ['T',horizon]):
                u,v,par=score(aa,bb,'M1','A',alt)
                refs.append(dict(scope=horizon,start=CFG['folds'][i][0],spec=alt,**par))
                record('Ridge','window',alt,j,i,aa,bb,predict('Ridge',j,join(x,u),join(z,v),aa.late.to_numpy(),aa),scope=horizon)
    for row in tune:row['selected']=row['trial']==selected[row['algorithm']]
    save(tune,'tuning');save(vocab,'vocabulary');save(dev,'validation');save(refs,'bounds')
    save(pd.concat(held),'training_scaled_holdout',P)
    save(pd.concat(private),'predictions',P);save(proofs,'proof')
    result=pd.DataFrame(final)
    require(result.model.is_unique and result.query("scope=='matched'").test_hash.nunique()==result.query("scope=='matched'").train_hash.nunique()==1,'identity')
    cv=pd.DataFrame(dev).groupby('model').agg(cv_loss=('log_loss','mean'),cv_auc=('roc_auc','mean'),cv_brier=('brier','mean'),cv_AP=('average_precision','mean'),cv_folds=('model','size')).reset_index()
    save(result.merge(cv,on='model',validate='1:1'),'results')
    print('fits',len(final),len(dev))
def run():
    with threadpool_limits(1):job()
if __name__=='__main__':run()

