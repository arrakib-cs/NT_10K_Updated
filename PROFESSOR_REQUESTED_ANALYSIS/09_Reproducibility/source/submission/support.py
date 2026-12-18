"""Post-fit sensitivity only. Never tune, reclassify or merge duplicate events."""
from .econ import *
from scipy.stats import t
def run():
    g=frame()
    s=g[g.main].dropna(subset=list('CTI')).copy()
    s['M1']=scores(s,'CTI')
    dup=set(g.loc[g.duplicated(['gvkey','report_period'],False)|g.duplicated(['gvkey','provided_actual_date'],False),KEY])
    a,b=split(s,2020,2025,list('CTI'))
    q=pd.read_csv(P/'predictions.csv',dtype={KEY:str,'gvkey':str},float_precision='round_trip')
    require(b[KEY].tolist()==q[KEY].tolist() and b.late.tolist()==q.late.tolist(),'forecast alignment')
    z=[]
    for tag,w in [('all',q),('training issuer',q[q.gvkey.isin(a.gvkey)]),('other issuer',q[~q.gvkey.isin(a.gvkey)]),('without ambiguous repeats',q[~q[KEY].isin(dup)])]:
        for model in ['B1','chars','B3','B4','B5','B6']:
            v=evaluate(w.late.values,w[model].values)
            z.append(dict(subsample=tag,model=model,firms=w.gvkey.nunique(),positive=w.late.sum(),n=len(w),
                     loss=v['log_loss'],AUC=v['roc_auc'],AP=v['average_precision'],Brier=v['brier'],last_training_maturity=a.provided_actual_date.max()))
    save(z,'issuer_overlap')
    parts=[]
    for tag,d in [('complete',s),('exclude repeated issuer period or shared annual date',s[~s[KEY].isin(dup)]),
                  ('schedule invariant',s[~s.regime_sensitive]),('no timing alternative',s[s.inferred_days.isna()])]:
        for model in ['LPM','within']:
            v=d if model=='LPM' else d[d.gvkey.duplicated(False)]
            x=fe(v,model=='within');x['M1']=v.M1
            res,V,df=fit(v.late,x,v.gvkey,v.year,model)
            se=np.sqrt(V[-1,-1]);coef=res.params.iloc[-1];margin=se*t.ppf(.975,df)
            parts.append(dict(screen=tag,model=model,n=len(v),issuers=v.gvkey.nunique(),positive=int(v.late.sum()),
                          slope=coef,se=se,lower=coef-margin,upper=coef+margin,p=t.sf(abs(coef/se),df)*2))
    d=pd.DataFrame(parts)
    d['holm']=multipletests(d.p,method='holm')[1]
    save(d,'link_sensitivity')
    print(d[['screen','model','n','slope']].to_string(index=False))
if __name__=='__main__':run()

