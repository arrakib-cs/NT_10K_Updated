from .compare import *
from professor import archive,checks
from unittest.mock import patch
from scipy.stats import rankdata
from sklearn.metrics import roc_auc_score
import itertools
def ledger():
    t=read(PRIOR.parent/'results/UPDATED_SCIENTIFIC_AUDIT.csv')
    rows=[];D='BLOCKED_BY_DATA';H='BLOCKED_BY_HUMAN_VALIDATION';R1='BLOCKED_BY_RESEARCH_DECISION';P1='PARTIALLY_RESOLVED'
    mapping={'BLOCKED_DATA_REQUIRED':D,'BLOCKED_HUMAN_VALIDATION':H,'BLOCKED_RESEARCH_DECISION':R1}
    for r in t.itertuples():
        key=r.issue_id
        status=mapping.get(r.status,r.status)
        k=int(key) if key.isdigit() else 0
        file='02_Data_Quality/flow.csv'
        if k in [2,49] or key in ['P05','C11']:file='02_Data_Quality/finances.csv'
        elif k in [1,4,5,25,27,54] or key in ['P03','P06','C05','C07']:file='02_Data_Quality/identity.csv'
        elif 28<=k<=32 or key in ['P01','C09']:file='11_Econometrics/market_replay.csv'
        elif (17<=k<=26 or k in [50,51,52] or key in ['P02','C08']):file='11_Econometrics/sensitivity.csv'
        elif k in [3,14,47] or key=='C12':file='05_Timeliness_Validation/coverage.csv'
        elif k in [10,12,15,16,46,56] or key in ['C02','C03','C06','P04']:file='09_Human_Validation/review.csv'
        elif k in [42,45]:file='08_Construct_Validation/commitments.csv'
        elif k in [6,11,13] or key in ['C01','C04']:file='04_Trust_Score_Methodology/ownership.csv'
        elif k in [41,43,44]:file='src/protocol.md'
        elif k in [20,21,24,48,53] or key=='C10':file='12_Statistical_Tests/primary.csv'
        elif 33<=k<=40 or k in [8,9]:file='10_Machine_Learning/models.csv'
        if k in [20,21,24]:file='12_Statistical_Tests/primary.csv'
        if status=='FIXED_AND_VERIFIED' and k not in [8,33,35,39,40,53,54]:status=P1
        rows.append(dict(issue_id=key,description=r.original_problem,severity='critical' if status in [D,H] else 'material',affected_source=r.affected_files or r.evidence or r.submission_basis,affected_results=r.affected_variables or r.consequence or r.submission_basis,root_cause=r.root_cause or r.cause or r.original_problem,correction=r.implemented_correction or r.correction or 'Retain restriction and report '+r.submission_basis,verification_test=r.validation_method or r.S1_review or 'Cross-check evidence gate and denominator',remaining_limitation=r.remaining_limitation or r.submission_review,evidence_source=file,prior=r.status,final_status=status))
    def add(key,desc,cause,fix,test,limit,file,status=P1):
        rows.append(dict(issue_id=key,description=desc,severity='critical' if status in [D,H] else 'material',affected_source=file,affected_results=desc,root_cause=cause,correction=fix,verification_test=test,remaining_limitation=limit,evidence_source=file,prior='new review',final_status=status))
    gates=[P1,H,H,D,H,D,H,D,D,D,R1,P1]
    refs=['02_Data_Quality/flow.csv','03_SEC_Evidence/evidence_link.csv','02_Data_Quality/transitions.csv','17_Independent_Audit/input_checks.csv','04_Trust_Score_Methodology/ownership.csv','05_Timeliness_Validation/coverage.csv','08_Construct_Validation/commitments.csv','05_Timeliness_Validation/distribution.csv','02_Data_Quality/finances.csv','02_Data_Quality/identity.csv','src/protocol.md','17_Independent_Audit/previous_proof.csv']
    for j,r in enumerate(get('status').itertuples()):add(f'PR{j+1:02}',r.area,r.evidence,'Preserve historical scope. Check current evidence separately','Reconcile against '+refs[j],r.evidence,refs[j],P1 if j==0 else gates[j])
    for i,r in enumerate([
        ('T2 ceiling','Low opportunity count','Beta-binomial and intervals','Replay prior and support bins','Unknown missing years','05_Timeliness_Validation/coverage.csv',P1),
        ('Development threshold','Rare positive calls','OOF balanced accuracy','Compare both confusion matrices','Review cost unknown','10_Machine_Learning/decisions.csv',P1),
        ('Exact text similarity','Recurring templates','Novel-only sensitivity','Fold overlap checks','Short-text cosine is approximate','10_Machine_Learning/folds.csv',P1),
        ('Unsigned SEC supplement','Header quality only','Keep six separate','Hash and header alignment','No legal promotion','03_SEC_Evidence/additional.csv',H),
        ('Sampling uncertainty','Small test','Joint issuer refit','Check no-resample point','Training histories held fixed','12_Statistical_Tests/refit.csv',P1),
        ('Cold-start history','No eligible prior','No T assigned. C and I plus missing flags','Verify cohort keys','Provisional outcomes only','10_Machine_Learning/models.csv',P1),
        ('Independent confirmation','Cohorts inspected','Hold future evaluation','Review temporal design','Independent freeze and future evidence','src/protocol.md',R1),
        ('Threshold trade-off','Prevalence differs','Class weights and OOF calibration','Compare loss against unweighted fits','No operational recommendation','10_Machine_Learning/calibration.csv',P1),
        ('Contradictory slopes','Historical feedback','Freeze T and remove groups','Check Mundlak estimates','No exogenous variation','11_Econometrics/influence.csv',P1),
        ('Sparse rating evidence','Many missing C4 values','Probability and supplemental designs','Verify disjoint groups','Independent returns absent','09_Human_Validation/review.csv',H)]):add(f'NEW{i+1:02}',*r)
    z=pd.DataFrame(rows)
    require(len(t)==74 and z.issue_id.is_unique and z.evidence_source.map(lambda s:(F/s).is_file()).all() and not z.eq('').any().any(),'ledger')
    put(z,'issues',17)
def run():
    with patch.object(archive,'save',lambda x,k:put(pd.DataFrame(x).assign(classification_metrics_threshold=0.5),k,17)):archive.run()
    with patch.object(checks,'AU',dirs[17]):checks.run()
    put(get('input_checks'),'input_checks',17)
    ledger()
    d=predictions();groups={k:v for k,v in d.groupby('model')};rows=[]
    res=tab('models',10).set_index('model')
    for name,r in res.iterrows():
        v=groups[name];y=v.y.values;p=v.p.values
        require(fingerprint(v)==r.test_hash and y.sum()==r.positive and len(v)==r.n and v.gvkey.nunique()==r.firms,'identity')
        q=p>=.5
        require(np.array_equal(np.bincount(2*y+q,minlength=4),[r.tn,r.fp,r.fn,r.tp]),'confusion')
        h=(rankdata(p)[y==1].sum()-y.sum()*(y.sum()+1)/2)/y.sum()/(len(y)-y.sum())
        a=[h,-np.where(y,np.log(p),np.log1p(-p)).mean(),((p-y)**2).mean()]
        diff=np.max(np.abs(np.array(a)-[r.roc_auc,r.log_loss,r.brier]))
        require(diff<1e-10,'point')
        rows.append(dict(model=name,n=len(y),max_error=diff))
    put(rows,'point_checks',17)
    p=tab('pairs',12)
    for k,t in p.groupby('metric'):require(np.allclose(res.loc[t.model,k].values-res.loc[t.reference,k].values,t.delta),'difference')
    # Independently rebuild primary draws using pairwise concordance and direct per-case loss.
    v=groups['T2.Ridge.A.M1'];g=v.gvkey.to_numpy()
    labs=np.unique(g);w=np.random.default_rng(SEED).multinomial(len(labs),np.ones(len(labs))/len(labs),4050)[:4000,np.searchsorted(labs,g)].astype(float)
    y=v.y.to_numpy().astype(bool);pos=w[:,y];neg=w[:,~y];den=pos.sum(1)*neg.sum(1)
    def calc(m):
        z=groups[m].p.to_numpy()
        mat=(np.sign(z[y,None]-z[None,~y])+1)/2
        return {'roc_auc':((pos@mat)*neg).sum(1)/den,'log_loss':(w@-np.where(y,np.log(z),np.log1p(-z)))/w.sum(1)}
    a=calc('T2.Ridge.A.M1');checks_ci=[]
    for x in p[p.primary&p.metric.isin(['log_loss','roc_auc'])].itertuples():
        s=a[x.metric]-calc(x.reference)[x.metric];lo,hi=np.quantile(s,[.025,.975])
        require(np.allclose([lo,hi],[x.lower,x.upper]),'intervals')
        checks_ci.append(dict(reference=x.reference,metric=x.metric,lower=lo,upper=hi))
    put(checks_ci,'ci_checks',17)
    for r in tab('refit',12).itertuples():require(np.isclose(r.point,p[(p.reference=='T2.Ridge.A.M0')&p.primary&(p.metric==r.metric)].delta.item(),atol=1e-9),'refit')
    print('verified',len(rows),len(p),len(checks_ci))
if __name__=='__main__':run()
