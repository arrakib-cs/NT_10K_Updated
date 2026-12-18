"""One auditable supplementary stage. No promotion of any unvalidated measure."""
import sys,hashlib,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.features.primary import *
from src.econometrics import primary as econ
from src.ml import primary as ml
from scipy.stats import rankdata
from src.utils.core import require,save
from sklearn.metrics import log_loss

def measures(d,out):
    s,_=fit_scores(d,d)
    require(d[KEY].is_unique and len(d)==7460 and (s.M1.isna()==d[RAW].isna().any(axis=1)).all(),'panel coverage')
    save(pd.concat([d[[KEY,*RAW]+[k for k in d if k.startswith(('T_','C_','I_')) and k not in RAW]],s],axis=1),out/'private_scores.csv')
    a=pd.read_csv(ROOT/'data/reference/car_data.csv')
    def unit(v):return (v-v.min())/(v.max()-v.min())
    audit=[]
    for n in (3,4):
        fields=['CREDIBILITY','TIMELINESS','INTEGRITY','CONSISTENCY'][:n]
        diff=(unit(unit(a[fields]).mean(axis=1,skipna=False))-a.Trust_Score_EW).abs()
        audit.append(dict(components=n,n=len(a),compared=int(diff.count()),matched=int((diff<=1e-6).sum()),max_error=diff.max()))
    save(pd.DataFrame(audit),out/'score_archive.csv')
    save(s.describe().T.rename_axis('variable').reset_index(),out/'score_describe.csv')
    sample=s.dropna(subset=['M1'])
    save(sample[['C','T','I','M1','M1_domain','M1_rank','M1_pca']].corr().rename_axis('variable').reset_index(),out/'score_corr.csv')
    roles=['C_plan','C_horizon','I_reason','I_owner','I_status','T_missing','T_no_prior','T_unresolved_history',
         'T_incomplete_history','T_ambiguous','hedged_plan','categorical_plan','severe_issue','no_assurance','qualification',
         'remediation_action','previous_jaccard','cross_firm_share']
    summary=d[roles].agg(['count','mean','sum']).T.rename_axis('indicator').reset_index()
    save(summary,out/'score_cues.csv')
    for g in ['notice_year','ff12']:
        grouped=s.groupby(d[g])
        tab=grouped[['C','T','I','M1']].mean().assign(total=grouped.size(),complete=grouped.M1.count())
        save(tab.reset_index(),out/('score_'+g+'.csv'))
    save(pd.concat([s,d[roles],d[['word_count','lm_uncertainty_share','lm_strong_modal_share']].apply(pd.to_numeric)],axis=1).corr(method='spearman')[['C','T','I','M1']].rename_axis('measure').reset_index(),out/'score_construct.csv')
    save(d[['T_1','T_3','T_5','T_all','T_decay']].describe().T.rename_axis('window').reset_index(),out/'score_windows.csv')
    return len(sample)

def verify(out):
    p=pd.read_csv(out/'private_predictions.csv',dtype={KEY:str,'gvkey':str})
    t=pd.read_csv(out/'ml_metrics.csv')
    pairs=pd.read_csv(out/'ml_paired.csv')
    y=p[ml.Y].values
    require(p[KEY].is_unique and t.n.eq(len(p)).all() and t.sample_sha256.nunique()==1,'sample mismatch')
    require(hashlib.sha256('|'.join(p[KEY]).encode()).hexdigest()==t.sample_sha256.iloc[0],'test IDs')
    n=y.sum()
    for r in t.itertuples():
        v=p[r.model].values
        auc=(rankdata(v)[y==1].sum()-n*(n+1)/2)/(n*(len(y)-n))
        require(abs(r.roc_auc-auc)<1e-10 and abs(r.log_loss-log_loss(y,v))<1e-8,'prediction metric mismatch')
    require(t.query("family!='extra'").groupby(['family','algorithm']).size().eq(8).all() and
        len(t.query("family!='extra'"))==192,'grid coverage')
    require(len(pairs.query("added in ['C','T','I'] and metric=='roc_auc'"))==288,'paired coverage')
    for r in pairs.itertuples():
        z=t.set_index('model')[r.metric]
        require(abs(z[r.model]-z[r.reference]-r.estimate)<1e-10,'increment mismatch')
    return len(t),len(pairs)

if __name__=='__main__':
    out=AUDIT/'primary'
    d=build_panel()
    n=measures(d,out)
    econ.run(d,out)
    ml.run(d,out)
    models,changes=verify(out)
    save(dict(status='EXPLORATORY_ONLY',complete=n,annual=len(d),validated=0,models=models,
        checked_differences=changes,source=digest(EVENTS),market=digest(ROOT/'data/reference/car_data.csv')),out/'summary.json')
    print(n,'complete proxies',models,'predictions checked',changes,'paired checks')
