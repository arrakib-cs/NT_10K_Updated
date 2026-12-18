"""Chronological recalibration, fixed average and stacking sensitivities."""
from .uncertainty import *
from sklearn.linear_model import LogisticRegression
def run():
    with threadpool_limits(1):build()
def build():
    g=frame();points=[];preds=[];dev=[];proofs=[];paired=[];levels=[];sim={}
    for i,(start,end) in enumerate(CFG['folds']):
        a,b=split(g,start,end,'CTI');a=a.copy();b=b.copy()
        cut=int(len(a)*.8);day=a.notice_date.iloc[cut]
        h=a[a.provided_actual_date<day].copy()
        tail=a.iloc[cut:].copy()
        require(h.provided_actual_date.max()<tail.notice_date.min() and tail.provided_actual_date.max()<b.notice_date.min(),'stack clock')
        test=pd.concat([tail,b])
        x,z=inputs(h,test)[0]['base']
        w=cluster_weights(b.gvkey,CFG['bootstrap'],SEED).astype(float) if i==3 else None
        for k in ['M0','M1']:
            u,v,_=score(h,test,k,'A')
            xx,zz=join(x,u),join(z,v)
            base_alg=['Ridge','Elastic','GAM','ExtraTrees','Histogram','RF','XGBoost']
            mat=np.column_stack([predict(alg,0,xx,zz,h.late.to_numpy(),h) for alg in base_alg])
            q={}
            for j,alg in enumerate(base_alg):
                vals=logit(mat[:,j:j+1])
                q[alg+'_cal']=LogisticRegression(C=.3,max_iter=3000).fit(vals[:len(tail)],tail.late).predict_proba(vals[len(tail):])[:,1]
            q['Stack']=LogisticRegression(C=.3,max_iter=3000).fit(mat[:len(tail)],tail.late).predict_proba(mat[len(tail):])[:,1]
            q['Average']=mat[len(tail):].mean(1)
            for name,p in q.items():
                key='post.'+name+'.'+k
                row=dict(model=key,algorithm=name,family='post',scope='matched',spec=k,origin=start,base_train=len(h),calibration=len(tail),**metrics(a,b,p,'late'))
                if i<3:dev.append(row);continue
                points.append(row)
                preds.append(pd.DataFrame({KEY:b[KEY],'gvkey':b.gvkey,'p':p,'y':b.late,'model':key}))
                proofs.extend(proof(b.late.to_numpy(),p,key))
                s=samples(b.late.to_numpy(float),p,w);sim[key]=s
                for field in s:
                    levels.append(dict(model=key,metric=field,estimate=row[field],low=s[field].quantile(.025),high=s[field].quantile(.975),draws=s[field].count()))
    m=pd.DataFrame(points).set_index('model')
    for name in q:
        ka='post.'+name+'.M0';kb='post.'+name+'.M1'
        delta=sim[kb]-sim[ka]
        for field in delta:
            diff=m.at[kb,field]-m.at[ka,field]
            d=delta[field].dropna()
            p=(1+((d-diff).abs()>=abs(diff)).sum())/(1+len(d)) if np.isfinite(diff) and len(d)>100 else np.nan
            paired.append(dict(algorithm=name,metric=field,difference=diff,low=d.quantile(.025),high=d.quantile(.975),p=p,draws=len(d)))
    z=pd.DataFrame(paired);ok=z.p.notna()
    z.loc[ok,'holm']=multipletests(z.loc[ok,'p'],method='holm')[1]
    save(z,'supplement_pairs');save(proofs,'supplement_proof');save(levels,'supplement_intervals')
    save(dev,'supplement_validation');save(pd.concat(preds),'supplement_predictions',P)
    save(m.join(pd.DataFrame(dev).groupby('model').agg(cv_loss=('log_loss','mean'),cv_auc=('roc_auc','mean'))).reset_index(),'supplement')
if __name__=='__main__':run()

