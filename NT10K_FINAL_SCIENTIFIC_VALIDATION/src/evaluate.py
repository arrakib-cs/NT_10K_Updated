from .learn import *
from src.ml.scoring import cluster_weights,bootstrap_scores,evaluate
from statsmodels.stats.multitest import multipletests
def predictions(name='Final_Model_Predictions'):return pd.read_csv(V/(name+'.csv'),dtype={KEY:str,'gvkey':str},float_precision='round_trip')
def threshold(y,p):
    f,t,h=sk.roc_curve(y,p,drop_intermediate=False)
    if np.ptp(p)<1e-10:return .5
    return h[1:][np.argmax((t-f)[1:])]
def decision(y,p,cut):
    a=p>=cut
    tn,fp,fn,tp=sk.confusion_matrix(y,a,labels=[0,1]).ravel()
    return dict(classification_metrics_threshold=cut,tn=tn,fp=fp,fn=fn,tp=tp,recall=tp/(tp+fn),specificity=tn/(tn+fp),precision=rate(tp,tp+fp),accuracy=np.mean(y==a),balanced_accuracy=sk.balanced_accuracy_score(y,a),mcc=sk.matthews_corrcoef(y,a),f1=sk.f1_score(y,a))
def budget(y,p,f):
    n=len(p)*f;v=np.sort(p)[-int(np.ceil(n))]
    hits=y[p>v].sum()+y[p==v].mean()*(n-(p>v).sum())
    return hits/n,hits/y.sum()
def run():
    raw=predictions('fold_predictions');m=tab('metrics_raw',0)
    # XGBoost emits float32. CSV stores its shortest round-tripping decimal.
    # Recover the native binary value before using double-precision scoring.
    native=raw.model.str.contains('.XGBoost.',regex=False)
    raw.loc[native,'p']=raw.loc[native,'p'].astype('float32').astype('float64')
    from .extra import supplement
    aux,preds=supplement()
    extra=[preds];new=aux.to_dict('records')
    for k in ['M0','M1']:
        for scope,models in [('cal',['nested.Ridge.A.'+k]),('stack',['nested.'+a+'.A.'+k for a in ['Ridge','Strong','RF']])]:
            use=raw[raw.model.isin(models)]
            d=use[use.model==models[0]].copy().reset_index(drop=True)
            X=logit(use.pivot(index=KEY,columns='model',values='p').loc[d[KEY]].values.clip(1e-6,1-1e-6))
            name=f'{scope}.Ridge.A.{k}'
            for i in [2,3]:
                start=CFG['folds'][i][0]
                tr=(d.fold<i)&(d.mature<(pd.Timestamp(start,1,1)-pd.Timedelta(days=7)).date().isoformat())
                idx=d.fold==i;v=d[idx].copy()
                obj=LogisticRegression(C=.3,max_iter=2000).fit(X[tr],d.y[tr])
                p=obj.predict_proba(X[idx])[:,1]
                v['model']=name;v['p']=p;extra.append(v)
                orig=m[(m.model==models[0])&(m.origin==start)].iloc[0].to_dict()
                from src.ml.primary import calibration
                v1,v2=calibration(v.y.values,p)
                new.append(dict(orig,model=name,scope=scope,algorithm='Ridge',meta_train=tr.sum(),**dict(evaluate(v.y,p),intercept=v1,slope=v2)))
    raw=pd.concat([raw,*extra],ignore_index=True)
    m=pd.concat([m,pd.DataFrame(new)],ignore_index=True)
    m['classification_metrics_threshold']=0.5
    val=m[m.origin<2020].copy()
    for f in ['npv','captured_per_100','top_decile_recall']:val.drop(columns=f,inplace=True)
    put(val,'validation',10)
    res=m[m.origin==2020].copy().set_index('model')
    cv=val.groupby('model').agg(cv_loss=('log_loss','mean'),cv_auc=('roc_auc','mean'),cv_folds=('origin','size'))
    res=res.join(cv)
    curves=[];decs=[];proofs=[];cvcurves=[]
    for name,v in raw.groupby('model'):
        if name not in res.index:continue
        dev=v[v.fold<3];t=v[v.fold==3]
        y=t.y.values;p=t.p.values
        require(dev.mature.max()<'2019-12-25' and fingerprint(t)==res.at[name,'test_hash'],'identity')
        cut=threshold(dev.y.values,dev.p.values)
        res.at[name,'development_selected_threshold']=cut
        res.at[name,'mcc']=sk.matthews_corrcoef(y,p>=.5)
        res.at[name,'npv']=rate(res.at[name,'tn'],res.at[name,'tn']+res.at[name,'fn'])
        res.at[name,'period']='2020–24'
        res.at[name,'prediction_id']=hashlib.sha256(p.tobytes()).hexdigest()[:18]
        for label,c in [('default',.5),('development',cut)]:decs.append(dict(model=name,policy=label,development_selected_threshold=cut,**decision(y,p,c)))
        for f in [5,10,20]:
            pp,rc=budget(y,p,f/100)
            res.at[name,f'ppv_{f}']=pp
            if f==10:
                res.loc[name,['top_decile_recall','captured_per_100','lift']]=rc,100*pp,pp/y.mean()
        # Grouped reliability points with no split ties.
        if len(y)>=20:
            rows=list(proof(y,p,name));proofs.extend(rows)
            for r in rows:curves.append(dict(model=name,bin=r['bin'],n=r['n'],mean=r['mean_probability'],observed=r['pos']/r['n']))
        else:curves.append(dict(model=name,bin=0,n=len(y),mean=p.mean(),observed=y.mean()))
    put(res.reset_index(),'models',10);put(decs,'decisions',10);put(curves,'calibration',10);put(proofs,'proof',17)
    put(raw[raw.fold==3],'Final_Model_Predictions',0)
    x=res.reset_index().query("scope=='T2' and spec=='M0' and family=='A'").sort_values('cv_loss')
    put(x,'selection',10)
    old=get('results').query("scope=='matched' and family in ['A','B','reference']").copy()
    def rename(r):
        if r.family!='reference':return r.model.replace('matched.','T2.')
        return ('T1' if r.spec.startswith('Old') else 'T_V2')+'.'+r.algorithm+'.A.'+('M6' if r.spec.endswith('T') else 'M1')
    old['new']=old.apply(rename,axis=1)
    chk=old[['model','new','roc_auc','log_loss','brier']].copy()
    for k in ['roc_auc','log_loss','brier']:chk[k+'_delta']=res.loc[old.new,k].values-old[k]
    put(chk,'refit_check',17)
    print('models',len(res),'maximum replay difference',chk.filter(like='delta').abs().max())
if __name__=='__main__':run()
