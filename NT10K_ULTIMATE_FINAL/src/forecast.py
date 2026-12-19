"""Fixed exploratory additions. No search on the historical evaluation period."""
from .common import *
from professor.models import split,inputs,score,join,metrics,BASE,HIST,StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn import metrics as sk
from statsmodels.stats.multitest import multipletests
def extra(g):
    d=matrix().set_index(KEY)
    g=g.join(d[['continuity','disclosure','prior_text_date','prof__CREDIBILITY','prof__TIMELINESS','prof__INTEGRITY']],on=KEY)
    g['gap']=np.log1p((pd.to_datetime(g.notice_date)-pd.to_datetime(g.prior_latest)).dt.days)
    g['partial_history']=(g.prior_missing>0).astype(int)
    a,b=split(g,2020,2025,'CTI');a=a.copy();b=b.copy()
    X,hashes=inputs(a,b,True)
    assert hashes['char']==tab('folds',10).iloc[-1]['char']
    X['text']=tuple(join(join(X['base'][j],X['word'][j]),X['char'][j]) for j in range(2))
    ex=['continuity','disclosure','gap','partial_history']
    ex.append('continuity_missing')
    median=a.continuity.median()
    for z in (a,b):
        z['continuity_missing']=z.continuity.isna().astype(int)
        z['continuity']=z.continuity.fillna(median)
    assert a[ex].notna().all().all() and b[ex].notna().all().all()
    sc=StandardScaler();X['plus']=(join(X['Strong'][0],sc.fit_transform(a[ex])),join(X['Strong'][1],sc.transform(b[ex])))
    rows=[];pred=[];coefs=[];diff=[]
    for name,block in [('history','full'),('text','text'),('language_history','plus'),('vendor_diagnostic','base'),('legacy_diagnostic','base')]:
        l=a.copy();r=b.copy();x,z=X[block]
        if name=='vendor_diagnostic':
            for f in (l,r):f['T']=f.T0
        if name=='legacy_diagnostic':
            cols=['prof__CREDIBILITY','prof__TIMELINESS','prof__INTEGRITY']
            for f in (l,r):f[list('CTI')]=f[cols]
            l=l.dropna(subset=list('CTI')).copy();r=r.dropna(subset=list('CTI')).copy()
            x,z=inputs(l,r)[0]['base']
        rng=np.random.default_rng(104729)
        W=rng.multinomial(r.gvkey.nunique(),np.repeat(1/r.gvkey.nunique(),r.gvkey.nunique()),size=4000)[:,pd.factorize(r.gvkey)[0]]
        W=W/W.sum(1)[:,None]
        for family in 'AB':
            out={}
            for k in SETS:
                key='.'.join([name,'Ridge',family,k])
                u,v,_=score(l,r,k,family)
                fit=LogisticRegression(C=.03,max_iter=3000,random_state=104729).fit(join(x,u),l.late)
                p=fit.predict_proba(join(z,v))[:,1]
                m=metrics(l,r,p,'late');out[k]=p
                rows.append(dict(model=key,baseline=name,family=family,spec=k,classification_metrics_threshold=.5,development_selected_threshold=np.nan,mcc=sk.matthews_corrcoef(r.late,p>=.5),**m))
                pred.append(pd.DataFrame({KEY:r[KEY],'gvkey':r.gvkey,'model':key,'year':r.year,'y':r.late,'p':p,'mature':r.provided_actual_date}))
                if k=='M1':
                    for f,c in zip(BASE+(HIST if block in ('full','Strong','plus') else []),fit.coef_[0]):coefs.append(dict(model=key,feature=f,weight=c))
                    for f,c in zip((ex if block=='plus' else [])+(['M1'] if family=='A' else list('CTI')),fit.coef_[0][x.shape[1]-(len(ex) if block=='plus' else 0):]):coefs.append(dict(model=key,feature=f,weight=c))
            y=r.late.to_numpy()
            def loss(p):return -np.where(y,np.log(p),np.log1p(-p))
            for i,j,c in edges():
                delta=loss(out[j])-loss(out[i]);draw=W@delta
                diff.append(dict(baseline=name,family=family,reference=i,model=j,component=c,n=len(y),firms=r.gvkey.nunique(),loss_delta=delta.mean(),lower=np.quantile(draw,.025),upper=np.quantile(draw,.975),p=(1+(np.abs(draw-delta.mean())>=abs(delta.mean())).sum())/4001,draws=len(draw)))
    res=pd.DataFrame(diff);res['holm']=multipletests(res.p,method='holm')[1]
    save(res,'extra_edges',15);save(rows,'extra_models',12);save(coefs,'feature_weights',12)
    save(pd.concat(pred),'supplement_predictions')
def edges():
    for i,a in SETS.items():
        for j,b in SETS.items():
            if len(b)==len(a)+1 and set(a)<set(b):yield i,j,next(iter(set(b)-set(a)))
    yield 'M0','M1','CTI'
def paths():
    m=tab('models',10)
    t=m[m.scope.isin(['T2','T1','T3','T_V2','V2full','current_common'])].copy()
    t['baseline']=t.scope
    ex=load('extra_models');ex['algorithm']='Ridge'
    z=pd.concat([t,ex]);rows=[];by={frozenset(a):k for k,a in SETS.items()}
    for (scope,alg,fam),d in z.groupby(['baseline','algorithm','family']):
        if set(d.spec)!=set(SETS):continue
        assert len(d)==8 and d.test_hash.nunique()==d.train_hash.nunique()==1
        q=d.set_index('spec')
        for path in itertools.permutations('CTI'):
            for i,c in enumerate(path):
                a=by[frozenset(path[:i])];b=by[frozenset(path[:i+1])]
                rows.append(dict(scope=scope,algorithm=alg,family=fam,path=''.join(path),step=i+1,component=c,reference=a,added=b,n=q.n.iloc[0],firms=q.firms.iloc[0],**{k:q.at[b,k]-q.at[a,k] for k in ['roc_auc','brier','log_loss','average_precision']}))
    r=pd.DataFrame(rows);save(r,'six_paths',12)
    save(r.groupby(['scope','algorithm','family','component'])[['roc_auc','brier','log_loss','average_precision']].mean().reset_index(),'path_average',15)
def replay():
    d=csv(A/'output/incremental_ml/heldout_predictions.csv')
    y=d.long_delay;rows=[]
    for k in d.columns[3:]:
        p=d[k].values
        rows.append(dict(model=k,n=len(d),firms=d.gvkey.nunique(),prevalence=y.mean(),classification_metrics_threshold=.5,development_selected_threshold=np.nan,mcc=sk.matthews_corrcoef(y,p>=.5),roc_auc=sk.roc_auc_score(y,p),average_precision=sk.average_precision_score(y,p),log_loss=sk.log_loss(y,p),brier=sk.brier_score_loss(y,p),recall=sk.recall_score(y,p>=.5)))
    save(rows,'random_replay',3)
    m=tab('models',10);p=csv(V/'Final_Model_Predictions.csv')
    rr=[]
    for k,b in p.groupby('model'):
        r=m.set_index('model').loc[k];y=b.y
        vals=dict(roc_auc=sk.roc_auc_score(y,b.p),average_precision=sk.average_precision_score(y,b.p),brier=sk.brier_score_loss(y,b.p),log_loss=sk.log_loss(y,b.p),recall=sk.recall_score(y,b.p>=.5))
        assert b[KEY].is_unique and len(b)==r.n
        rr.append(dict(model=k,n=len(b),**{j:abs(v-r[j]) for j,v in vals.items()}))
    save(rr,'metric_absolute_errors',20)
    assert pd.DataFrame(rr).iloc[:,2:].max().max()<1e-9
if __name__=='__main__':
    replay();extra(panel());paths()
