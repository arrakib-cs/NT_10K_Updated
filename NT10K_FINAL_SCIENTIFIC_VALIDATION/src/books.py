from .core import *
from professor.tables import makebook
def run():
    m=tab('models',10);v=tab('validation',10);e=tab('econometrics',11)
    p=tab('pairs',12).drop(columns='pair')
    m=m[['model','train','test','firms','positive','roc_auc','pr_auc','log_loss','brier','average_precision','cv_loss',*[c for c in m.columns if c not in 'model train test firms positive roc_auc pr_auc log_loss brier average_precision cv_loss train_hash test_hash prediction_id'.split()]]]
    edges=p[p.component.isin(list('CTI'))]
    pri=m.query("scope=='T2' and algorithm=='Ridge'")
    summary=tab('distribution',5)
    rows=[]
    def sheet(label,d,caption='Exploratory annual notices. All outcome labels are provisional. Blank cells indicate unavailable estimates.'):
        require(len(d)>0,label)
        if 'accuracy' in d and 'policy' not in d:
            caption+=' Classification metrics use 0.5. Selected cutoffs are separate.'
        return label,d,caption
    def t(title,k,i,note=''):
        return sheet(title,tab(k,i),note) if note else sheet(title,tab(k,i))
    def book(name,*s):rows.extend(makebook(dirs[13]/(name+'.xlsx'),s))
    def chosen(title,expr):return sheet(title,m.query(expr),'Compare only like samples. A combines components and B enters each separately. Threshold metrics use 0.5.')
    flow=t('Attrition','flow',2,'Sequential screens. Positive counts before eligibility are scenarios only.')
    support=t('Prior support','coverage',5,'N counts earlier eligible NT years per current notice. Repeated histories overlap. Endpoints are averaged conditional posterior bounds.')
    main=sheet('Ridge main',pri,'Provisional 2020–24 comparison. Use log loss first. A is a composite and B uses separate features.')
    pairs=sheet('Primary comparisons',p[p.primary],'M1 minus reference. Lower loss favors M1. Holm primary covers ten log-loss contrasts. Other intervals are pointwise.')
    select=t('Baseline selection','selection',10,'Sorted by development loss. Inspected 2020–24 metrics did not choose the learner.')
    dist=sheet('Distribution',summary,'Full-sample descriptive bounds only. T3 uses the pre-2020 prior. Observed-history rates require at least one eligible period.')
    controls=chosen('Information sets',"scope in ['B0','B1','B3','B4','B5','B5T']")
    econ=sheet('Estimates',e,'Industry and year effects in pooled models. Firm and year effects within. Issuer clusters. PPML uses days beyond ordinary due date.')
    sens=t('Sensitivity','sensitivity',11,'Mundlak terms without mean prefix are deviations. Two-way covariance clusters by issuer and year.')
    issues=t('Issue register','issues',17,'Inherited decisions apply only within their historical scope. Human and data gates remain active.')
    marginal=t('Average contribution','marginal',12,'Equal mean of the four addition paths per component. Pointwise intervals. A negative loss difference favors adding the component.')
    dec=t('Decisions','decisions',10,'Default rows use 0.5. Development rows use the development-selected threshold. Undefined precision blank. Risk metrics use continuous predictions.')
    book('NT10K_ALL_FINAL_RESULTS',main,pairs,flow,support,dist,controls,select,marginal,econ,sens,t('Pearson','pearson',8),t('Partial','partial',8),issues)
    old=chosen('Matched versions',"scope in ['T1','T2','T3','T_V2'] and spec in ['M1','M6']")
    book('Old_vs_New_Timeliness',support,dist,old,t('Stability','stability',5),chosen('Alternative windows',"scope in ['T_1','T_3','T_5']"))
    book('Old_vs_New_Trust_Score',old,dist,sheet('Differences',p[p.component=='version'],'T2 minus the earlier or alternative version. Hold controls and observations fixed.'))
    book('All_Trust_Score_Alternatives',chosen('Alternatives',"scope=='choice'"),sheet('Against M1',p[p.component=='alternative']),dist)
    book('Trust_Score_Descriptive_Statistics',dist,t('Correlation','pearson',8),t('Rank correlation','spearman',8),t('Indicator dependence','association',8),t('Variance inflation','vif',8),t('Ownership','ownership',4),t('Credibility','items',6),t('Integrity','items',7))
    for f,name in zip('AB',['Composite','Separate_Feature']):
        book('M0_M7_'+name+'_Ablations',chosen(name,f"family=='{f}' and scope in ['T1','T2','T3','T_V2','V2full','current_common']"),sheet('Addition paths',edges[edges.family==f]))
    for c,name in zip('TCI',['Timeliness','Credibility','Integrity']):
        z=edges[edges.component==c]
        book('With_Without_'+name,sheet('Complete versus reduced',z[z.model.str.endswith('.M1')],'With minus without. Lower loss favors inclusion.'),sheet('All paths',z),marginal)
    book('Individual_Component_Results',chosen('Single components',"scope in ['T2','T1','T3','T_V2'] and spec in ['M0','M5','M6','M7']"),marginal)
    book('Incremental_Component_Comparisons',pairs,marginal,sheet('All edges',edges))
    book('ALL_ML_RESULTS',sheet('All estimates',m),dec,t('Legacy replay','archive_replay',17,'Historical prediction series. Distinct outcomes, protocols and sample sizes.'))
    book('ML_Model_Benchmark',select,controls,main,chosen('Model extensions',"scope in ['cal','stack','weighted','strict','novel','seen','unseen','group']"))
    book('Temporal_Validation_Results',t('Rolling folds','folds',10),sheet('Development',v.drop(columns=['train_hash','test_hash'])),t('Tuning','grid',10),t('Ranges','bounds',10))
    book('Cold_Start_Prediction',chosen('Without history',"scope in ['cold','no_prior']"),chosen('Missing flags',"scope=='missing'"),chosen('Available cases',"scope=='available'"),t('Attrition','attrition',2))
    book('Statistical_Comparison_Results',pairs,t('Issuer refits','refit',12),sheet('Paired differences',p),t('Level intervals','intervals',12),t('Year omission','calendar',12))
    book('Calibration_Results',sheet('Calibration',m[['model','n','prevalence','intercept','slope','development_selected_threshold','log_loss','brier']]),dec,t('Reliability bins','calibration',10,'Ascending prediction bins. Identical predictions stay together.'))
    book('ALL_ECONOMETRIC_RESULTS',econ,sens,t('Market archive','market_replay',11,'Quarantined archival results. No verified market study.'))
    book('Robustness_Results',sens,t('Influence','influence',11),t('Feedback','feedback',11),t('History concentration','coverage',5),t('Matched strata','robustness',8))
    book('Data_Quality_Audit',flow,t('Identity','identity',2),t('Labels','transitions',2),t('Financial gates','finances',2),t('Vintages','vintages',2),t('SEC files','evidence',3),t('New headers','additional',3),t('Evidence links','evidence_link',3),t('Eligibility','candidates',3),t('Annotation','review',9),t('Power','joint_power',9))
    book('Final_Research_Issue_Ledger',issues,t('Prior archives','prior_archives',17),t('Refits','refit_check',17))
    put(rows,'workbook_checks',17)
if __name__=='__main__':run()
