"""Alternative arithmetic on threshold counts and tie-grouped gain curves."""
from .core import *
def run():
    a=tab('models',10).set_index('model')
    decisions=tab('decisions',10).set_index(['model','policy'])
    rows=[]
    d=tab('Final_Model_Predictions',0)
    for name,v in d.groupby('model'):
        y=v.y.to_numpy(dtype=int);p=v.p.to_numpy();m=a.loc[name]
        _,ix=np.unique(-p,return_inverse=True)
        n=np.bincount(ix);pos=np.bincount(ix,weights=y)
        recall_step=pos/y.sum();prec=pos.cumsum()/n.cumsum()
        ap=prec@recall_step;pr=(prec+np.r_[1.,prec[:-1]])@recall_step/2
        errors=[abs(ap-m.average_precision),abs(pr-m.pr_auc)]
        for rule in ['default','development']:
            r=decisions.loc[(name,rule)]
            labels=(p>=r.classification_metrics_threshold).astype(int)
            tn,fp,fn,tp=map(float,np.bincount(labels+y*2,minlength=4))
            require([tn,fp,fn,tp]==[r.tn,r.fp,r.fn,r.tp],'cell cross-check')
            den=np.sqrt((tp+fp)*(tp+fn)*(tn+fp)*(tn+fn))
            for x,b in [(r.recall,tp/(tp+fn)),(r.specificity,tn/(tn+fp)),(r.f1,2*tp/(2*tp+fp+fn)),(r.mcc,(tp*tn-fp*fn)/den if den else 0),(r.balanced_accuracy,(tp/(tp+fn)+tn/(tn+fp))/2)]:
                errors.append(abs(x-b))
        for pct in [5,10,20]:
            budget=len(y)*pct/100
            hits=np.dot(np.clip((budget-(n.cumsum()-n))/n,0,1),pos)
            errors.append(abs(hits/budget-m[f'ppv_{pct}']))
        require(max(errors)<1e-10,'prediction metrics')
        rows.append(dict(model=name,n=len(y),largest_error=max(errors)))
    put(rows,'precision_and_decisions',17)
    require(len(rows)==len(a),'all models')
    print(len(rows),'models checked')
if __name__=='__main__':run()
