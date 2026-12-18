"""Cross-check supervised fits independently against frozen memberships and truth."""
from pathlib import Path
import sys,json
import pandas as pd
import numpy as np
from scipy.special import expit
from scipy.stats import rankdata
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.utils.core import EVENTS, KEY, ROOT, TABLES, AUDIT, DOCS, require, save, digest

def verify_predictions(y,p,ref):
    require(len(y)==ref.n and set(y)=={0,1} and np.isfinite(p).all() and
            np.logical_and(p>=0,p<=1).all(),'Non-paired, invalid or missing predictions')
    a=int(y.sum())
    auc=(rankdata(p)[y==1].sum()-a*(a+1)/2)/(a*(len(y)-a))
    loss=np.mean(-np.log(np.maximum(np.where(y==1,p,1-p),np.finfo(float).eps)))
    require(abs(auc-ref.roc_auc)<1e-9 and abs(loss-ref.log_loss)<1e-8 and
            abs(np.mean((y-p)**2)-ref.brier)<1e-10,'Independent metric mismatch')
    return dict(auc_error=abs(auc-ref.roc_auc),loss_error=abs(loss-ref.log_loss),n=len(y))

def run():
    def df(p):return pd.read_csv(p,dtype={KEY:str,'gvkey':str},low_memory=False)
    data=df(EVENTS).set_index(KEY,verify_integrity=True)
    data=data[data.eligible_prediction.eq(1)]
    label='provisional_over_15'
    require((data.provided_delay.gt(15)==data[label]).all(),'Proxy mismatch')
    results=[]
    for folder in [TABLES/'benchmarks',AUDIT/'extension']:
        pred=df(folder/'predictions.csv')
        roles=df(folder/'membership.csv')
        if folder.name=='extension':
            require(not roles.duplicated([KEY,'origin']).any(),'Duplicate partition ID')
            for year,group in roles.groupby('origin'):
                require(set(group[KEY])==set(data.index),'Incomplete split')
                fit=group.loc[group.role.eq('train'),KEY]
                a=data.loc[fit]
                bound=pd.Timestamp(int(year),1,1)-pd.Timedelta(days=7)
                require(pd.to_datetime(a.outcome_available_date).lt(bound).all() and
                        (a.notice_date<a.provisional_cutoff).all(),'Timing violation')
        for period,metrics in df(folder/'metrics.csv').groupby('period'):
            base=period.removesuffix('_novel')
            if period in ['novel_text','unseen_firm']:base='main'
            d=pred[pred.period.eq(base)].set_index(KEY,verify_integrity=True)
            if period in ['novel_text','unseen_firm']:
                r=roles.loc[roles.period.eq('main') & roles[period].eq(True),KEY]
                d=d.loc[r]
            if period.endswith('_novel'):
                d=d[d.novel]
                require(d.similarity.lt(.8).all(),'Template filter failure')
            original=data.loc[d.index]
            require(original.gvkey.equals(d.gvkey) and (original[label]==d[label]).all() and
                    (d.notice_date==original.notice_date).all(),'Prediction misalignment')
            if folder.name=='extension' or base=='pre_cutoff':
                require((original.notice_date<original.provisional_cutoff).all(),'Cutoff violation')
            require(metrics.model.is_unique,'Duplicate algorithm')
            for row in metrics.itertuples():
                checks=verify_predictions(d[label].to_numpy(),d[row.model].to_numpy(),row)
                results.append(dict(stage=folder.name,period=period,model=row.model,**checks))
    reg=df(DOCS/'MODEL_REGISTRY.csv')
    for prefix,penalty in [('Logit_','l2'),('L1_','l1')]:
        group=reg.loc[reg.model.str.startswith(prefix)]
        require(len(group)>0 and all(json.loads(p)['model__penalty']==penalty for p in group.parameters),
                'Unexpected logistic penalty')
    p=df(TABLES/'ml/predictions.csv').set_index(KEY,verify_integrity=True)
    gap=(p.L1_HSN-p.Logit_HSN).abs().mean()
    require(gap>1e-8,'Identical L1 and L2 predictions')
    gi=df(TABLES/'ml/forest_importance.csv')
    require(gi.gini.ge(0).all() and np.isclose(gi.gini.sum(),1),'Gini interpretation')
    shap=df(TABLES/'ml/xgb_shap_local_log_odds.csv').set_index(KEY,verify_integrity=True)
    error=(expit(shap.loc[p.index].sum(axis=1))-p.XGB_HSN).abs().max()
    require(error<1e-5,'SHAP reconstruction')
    checks=pd.DataFrame(results)
    save(checks,TABLES/'independent/prediction_checks.csv')
    summary=dict(status='SOFTWARE_AND_PROXY_CHECKS_ONLY',checks=len(checks),max_auc_error=checks.auc_error.max(),
        max_loss_error=checks.loss_error.max(),max_shap_error=error,min_gini=gi.gini.min(),
        min_permutation=gi.permutation_auc_drop.min(),mean_L1_L2_distance=gap,source_sha256=digest(EVENTS))
    save(summary,AUDIT/'independent/certification.json')
    print(summary)

if __name__=='__main__':run()

