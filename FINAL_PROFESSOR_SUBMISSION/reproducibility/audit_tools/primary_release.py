"""Private evidence reconciliation, aggregate secondary contrasts and regenerated reports."""
from pathlib import Path
import json, hashlib, shutil
import pandas as pd
import numpy as np
from audit_tools import folio
from src.utils.core import KEY,EVENTS,ROOT,AUDIT,require,digest,save
from src.ml.scoring import evaluate,cluster_weights,bootstrap_scores,intervals
P=AUDIT/'primary'
D=folio.D
DOC=ROOT/'docs'
def table(k):return pd.read_csv(P/(k+'.csv'))
def obj(p):return json.loads(p.read_text(encoding='utf8'))
def put(p,s):p.write_text(s.strip()+'\n',encoding='utf8')

def followup():
    claims=pd.read_csv(AUDIT/'verification/sec_candidates.csv',dtype=str,keep_default_na=False)
    require(len(claims)==41073 and not claims.duplicated(['cik','accession']).any() and claims.form.eq('NT 10-K').all(),'universe drift')
    claims=claims[claims.original_count.eq('0')].copy()
    claims['key']=claims.cik+'/'+claims.accession
    claims['hash']=claims.key.map(lambda k:hashlib.sha256(('104729/'+k).encode()).hexdigest())
    claims.sort_values('hash',inplace=True)
    claims['rank']=claims.groupby('notice_year').cumcount()
    cases=claims.sort_values(['rank','notice_year']).head(98)
    log=pd.read_csv(AUDIT/'sec/sources.csv',dtype=str,keep_default_na=False)
    log=log[log.kind.eq('document') & log.key.isin(cases.key)]
    kept=log[log.status.eq('saved')]
    require(len(kept)==len(cases)==kept.key.nunique(),'incomplete follow-up')
    cases=cases.merge(kept[['key','url','sha256','bytes','receipt_sha256']],on='key',validate='1:1')
    for r in cases.itertuples():
        require(digest(ROOT/'data/external/sec/objects'/r.sha256)==r.sha256,'raw source changed')
    idx=cases.notice_doc.eq('True')
    require(cases.loc[idx,'sha256'].equals(cases.loc[idx,'document_sha256']),'provenance mismatch')
    dest=ROOT/'output/restricted_review'
    dest.mkdir(exist_ok=True)
    cases[['key','url','sha256','receipt_sha256','bytes','filed','period','accepted_raw','review_status','review_flags','history_complete','notice_doc','duplicate_period','notice_amendments','annual_amendments']].to_csv(dest/'no_original_review.csv',index=False)
    cases['matched']=idx.astype(int)
    t=cases.groupby('notice_year').agg(retrieved=('key','size'),matched=('matched','sum'))
    t['zero_original_candidates']=claims.groupby('notice_year').size()
    save(t.reset_index(),D/'notice_followup.csv')
    stats=dict(candidate_pool=len(claims),retrieved=len(cases),matched=int(idx.sum()),failed_attempts=int(log.status.eq('failed').sum()),
        requested=int(log.method.eq('GET').sum()),sha256=digest(dest/'no_original_review.csv'),free_gib=round(shutil.disk_usage(ROOT).free/1024**3,1))
    save(stats,D/'followup.json')
    return stats

def bridge():
    y='provisional_over_15'
    new=pd.read_csv(P/'private_predictions.csv',dtype={KEY:str,'gvkey':str})
    prior=pd.read_csv(AUDIT/'extension/predictions.csv',dtype={KEY:str,'gvkey':str}).query("period=='main'")
    merged=prior.merge(new,on=[KEY,'gvkey',y],how='left',validate='1:1',indicator=True)
    common=merged[merged._merge.eq('both')]
    require(len(common)==len(new),'unmatched held-out predictions')
    old=['Ridge_clean','Ridge_chars']
    current=['Ridge_composite_M0','Ridge_composite_M1','overlap','plus_M1','plus_CI','characters']
    records=[]
    for tag,x in [('all',merged),('complete',common),('excluded',merged[merged._merge.ne('both')])]:
        for k in old+(current if tag=='complete' else []):
            records.append(dict(group=tag,forecast=k,firms=x.gvkey.nunique(),**evaluate(x[y],x[k])))
    save(pd.DataFrame(records),D/'common_cohort.csv')
    w=cluster_weights(common.gvkey,1000,104729)
    draws={k:bootstrap_scores(common[y],common[k].values,w) for k in old+current}
    point={k:evaluate(common[y],common[k]) for k in old+current}
    _,paired=intervals(draws,point,[('Ridge_chars','Ridge_clean'),('characters','Ridge_chars'),('plus_M1','Ridge_clean')])
    save(paired,D/'common_changes.csv')
    return pd.DataFrame(records)

def evidence(m):
    # Re-read the archived checkpoint, before comparing to the new stage.
    base=ROOT/'output/checkpoints/before_primary/20261218T045102954265Z'
    snap=obj(base/'inventory.json')
    require(not snap['errors'] and digest(base/'private.zip')==snap['zip_sha256'],'checkpoint drift')
    x=pd.read_csv(ROOT/'data/raw/merged_in_.csv',dtype=str,keep_default_na=False,encoding='utf-8-sig')
    n=x.FORM_FKEY.str.upper().str.strip().eq('NT 10-K').sum()
    require(x.shape==(19039,95) and n==7460,'raw source drift')
    z=table('score_archive')
    require(z.matched.tolist()==[1,1] and z.compared.tolist()==[7393,3327],'reassess market version')
    market=pd.read_csv(ROOT/'data/reference/car_data.csv')
    old=market[['CREDIBILITY','TIMELINESS','INTEGRITY','CONSISTENCY']]
    scaled=(old-old.min())/(old.max()-old.min())
    # Distinguish a complete-case refit from available-case row means on the archived range.
    avg=scaled.mean(axis=1,skipna=True)
    errors=((avg-avg.min())/(avg.max()-avg.min())-market.Trust_Score_EW).abs()
    require(errors.max()<1e-6 and errors.count()==7393,'market archive comparison')
    z['rule']='require all then fit outer range on complete scores'
    z.loc[len(z)]=[4,len(market),errors.count(),(errors<1e-6).sum(),errors.max(),'available-component mean then outer range on all rows']
    save(z,D/'archive_rules.csv')
    v=table('ml_metrics')
    require(len(v)==210 and v.n.eq(406).all() and v.sample_sha256.nunique()==1,'test cohort changed')
    p=table('ml_paired')
    require(len(p)==1292 and p.valid_draws.eq(1000).all(),'inconsistent paired audit')
    d=table('private_scores')
    require(d[KEY].nunique()==len(d)==n,'primary row mismatch')
    q=d[['C','T','I']].mean(axis=1,skipna=False)
    np.testing.assert_allclose((q-q.min())/(q.max()-q.min()),d.M1,equal_nan=True,atol=1e-12)
    require(d.M1.notna().sum()==4851,'missingness drift')
    return dict(checkpoint=snap['zip_sha256'],files=len(snap['entries']),new_run=m['run_id'],scores=int(d.M1.count()),
                checked_ml=len(v),contrasts=len(p),reproduced_market=int(z.matched.iloc[-1]))

def render(m,out):
    extras=folio.render()
    checks=evidence(m)
    save(checks,D/'checks.json')
    follow=followup()
    match=bridge()
    extras+=['archive_rules.csv','checks.json','notice_followup.csv','followup.json','common_cohort.csv','common_changes.csv']
    def add(name,title,text):
        put(DOC/(name+'.md'),'# '+title+'\n\n'+text+'\n\n[Tables and figures](../output/final/exhibits/index.html) · [Audit](FINAL_RESEARCH_AUDIT.md)')
        out[name]=title
    def lead(name,text):
        p=DOC/(name+'.md')
        h,body=p.read_text(encoding='utf8').split('\n',1)
        put(p,h+'\n\n'+text+'\n\n'+body.strip())
    info=obj(P/'ml_summary.json')
    metrics=table('ml_metrics')
    pairs=table('ml_paired')
    def change(k,b,metric='roc_auc'):
        a=pairs[(pairs.model==k)&(pairs.reference==b)&(pairs.metric==metric)]
        require(len(a)==1,'comparison drift')
        r=a.iloc[0]
        return f'{r.estimate:+.5f} [{r.low:+.5f}, {r.high:+.5f}]'
    def auc(k):return f'{metrics.set_index("model").loc[k,"roc_auc"]:.4f}'
    def old(g):return f'{match[(match.group==g)&(match.forecast=="Ridge_chars")].iloc[0].roc_auc:.4f}'
    ml=change('plus_M1','overlap','log_loss')
    extra=change('plus_M1','overlap')
    receipt=follow['retrieved']
    v=obj(AUDIT/'verification/summary.json')
    check=table('econ_checks')
    add('SEC_VERIFICATION_REPORT','SEC notices with no identified annual original',f"""The baseline pilot conditioned on an observed filing. To examine that selection risk, this run targeted a different stratum. The index contained {follow['candidate_pool']:,} NT 10-K candidates with zero original matches in metadata. Within each notice year we sorted SHA-256 hashes of seed 104729 and the issuer-accession key, then cycled by rank and year. The first 98 targets covered 25 years. This is a diagnostic sample with unequal year weights.

The batch made {follow['requested']} GET attempts. Three HTTP 504 responses concerned one notice. After the retry budget, the other targets proceeded separately and the outstanding notice succeeded on a later single request. {receipt} immutable submissions were checked against their receipts. {follow['matched']} matched the metadata screen, leaving {receipt-follow['matched']} unresolved headers. No missing match was coded as failure to file. See the [annual reconciliation](../output/final/exhibits/notice_followup.csv). The local review inventory is output/restricted_review/no_original_review.csv. Three further plans were prepared but left unexecuted to preserve the evidence snapshot. The offline pipeline makes no live requests.

The combined document catalogue has 198 sources, with {v['matched_notice_documents']} notice and {v['matched_annual_documents']} annual metadata matches. Records in the original paired pilot are reported separately in [sample verification](VERIFIED_SAMPLE_REPORT.md). The full private event ledger is output/audit/verification/sec_candidates.csv. Every unresolved candidate remains visible. It records candidate keys, period, form, filing and acceptance clocks, amendments and duplicates, source links, possible annual match, review state, outcomes and follow-up. Binding eligibility remains empty.

The [SEC deadline transition](https://www.sec.gov/rules-regulations/2005/12/revisions-accelerated-filer-definition-accelerated-deadlines-filing-periodic-reports) distinguishes the 60-day large-accelerated schedule beginning with fiscal years ending on or after December 15, 2006 from the 75-day accelerated schedule. [Rule 12b-25](https://www.law.cornell.edu/cfr/text/17/240.12b-25) conditions deemed timeliness on the notice, representations, required support and filing within the specified period. Review the historical version, issuer status, closures, relief and any required third-party statement. An annual 15-calendar-day interval runs from the applicable due date. The observation clock starts only with evidence of public dissemination.

Duration and resolution become known with a verified original. A missed cutoff requires observation through the applicable cutoff and evidence of eligibility. A promise needs an explicit dated undertaking and observation through that horizon. A severe-delay screen needs adequate follow-up through its stated threshold. Record censoring at a documented observation end and competing exits at their verified dates. Returns need a linked trading window. These clocks remain distinct.""")
    add('FINANCIAL_DATA_AUDIT','Financial controls and public availability',f"""Among 41,073 SEC keys, {v['candidate_financial']:,} have candidate annual facts. There are {v['reviewed_pit']} reviewed point-in-time controls. The [availability table](../output/audit/verification/finance_coverage.csv) reports observed fields, genuine zeros, revisions and dollar ranges among selected filings. Different concepts have different denominators. Of 11,102 selected versions, 10,582 contain assets and 291 report zero. A zero is observable but cannot be used as a divisor.

The [supplied field audit](../output/tables/05_financial.csv) preserves missing counts, invalid values, extremes and release-time gaps. Association models use ranks of supplied lag log assets, ROA, leverage, cash/assets, distress score and Q with industry and year effects. No verified release series supports treating them as historical forecasts. Check price date and share units for Q, accounting bases for ratios, identifier continuity for age, auditor tenure and contemporary industry. Prior reporting history is separate from financial controls.

The forecasting grid therefore substitutes prior notice counts, observation span, earlier delay and structured narrative cues for the unavailable financial benchmark. All 96 requested financial cells remain [explicitly gated](../output/audit/primary/ml_gates.csv). See [financial vintages](FINANCIAL_VINTAGES.md) for dated release evidence. Revisions require their own availability date.""")


    add('TRUST_COMPONENT_ABLATION_REPORT','What changes when each component enters?',f"""M1 is the primary candidate throughout. The historical ridge composite comparison on {info['n']} records gives an AUC of {auc('Ridge_composite_M1')} versus {auc('Ridge_composite_M0')} without the score. The paired change is {change('Ridge_composite_M1','Ridge_composite_M0')}. Both include prior counts, history span, prior mean delay and structured cues. The requested financial benchmark remains blocked.

|Added domain|Four matched changes|
|---|---|
|TIMELINESS|M0 → M6, M5 → M4, M7 → M3, M2 → M1|
|CREDIBILITY|M0 → M5, M6 → M4, M7 → M2, M3 → M1|
|INTEGRITY|M0 → M7, M5 → M2, M6 → M3, M4 → M1|

[Table 7](../output/final/exhibits/T07.csv) contains 12 additions × 12 learners × two representations × four metrics. A change is the larger set minus its reference. The two score constructions differ. The composite changes the weight on retained components. The separate-term comparison gives each term a fitted coefficient. Separate variables change ridge AUC by {change('Ridge_separate_M1','Ridge_separate_M0')}. Regularization can redistribute influence across correlated predictors. No difference identifies an intervention.

**History overlap.** The stronger matched analogue includes T explicitly before M1 enters. Adding M1 changes ROC AUC by {extra} and log loss by {ml}. Adding C and I separately changes ROC AUC by {change('plus_CI','overlap')}. Lower log loss is favorable. Once T is present, entering the linear composite chiefly constrains the residual C and I contributions. Differences in penalty geometry remain. These tests provide little evidence of incremental information.

[Separate regression changes](../output/audit/primary/econ_nested.csv), [joint tests](../output/audit/primary/econ_joint.csv) and [case diagnostics](PRIMARY_ECON.md) test different questions. The strong pooled association does not translate into a reliable forecast gain. Equal weights remain the proposed main measure even where fitted components or principal components rank higher.""")
    add('NLP_BENCHMARK_REPORT','Language beyond the disclosure score',f"""These comparisons use {info['train']:,} training rows and {info['n']} 2020–24 evaluation rows. All text processing is local. The reference includes past history, observed structured cues, T and M1. The vocabulary, inverse-document frequencies, singular vectors and topic basis are training fits. The unigram and bigram representation uses sublinear TF. The character representation uses within-word three- and four-character sequences. SVD is latent semantic analysis. Nonnegative matrix factorization uses ten topics.

|Representation|AUC|Paired change from M1 with T, pointwise 95% interval|
|---|---:|---:|
|Reference|{auc('plus_M1')}|Reference|
|Word TF-IDF|{auc('words')}|{change('words','plus_M1')}|
|Character TF-IDF|{auc('characters')}|{change('characters','plus_M1')}|
|SVD|{auc('latent')}|{change('latent','plus_M1')}|
|Nonnegative topics|{auc('topics')}|{change('topics','plus_M1')}|
|Equal probability blend|{auc('blend')}|{change('blend','plus_M1')}|

The pointwise character interval is favorable. Its centered bootstrap two-sided p-value is about 0.058 and the adjusted value is 1. The percentile and centered tests need not invert one another. There is no multiplicity-resistant result. The word-only fit obtained {auc('word_only')}. The five-way blend averages the reference and four additions before seeing outcomes. The current LM dictionary provides retrospective construct checks only. Its vintage prevents historical use.

**Selection test.** The previous character model scores {old('all')} on 502 cases, {old('complete')} on the 406 with all components and {old('excluded')} on the other 96. On those same 406 records it exceeds the new character model. Their training populations, information sets and tuning differ. A change cannot be attributed solely to M1. See [common rows](../output/final/exhibits/common_cohort.csv) and [paired contrasts](../output/final/exhibits/common_changes.csv).

A template is unfamiliar when maximum earlier word-trigram Jaccard similarity is below 0.8 and the text is usable. {info['novel']} cases qualify. This screen does not resolve issuer dependence. Sentence encoders, financial transformers, fine-tuning and adapter training were withheld because no local model with documented eligible pretraining cutoff and within-fold provenance was supplied. No narrative was sent to an external model.""")
    add('ROBUSTNESS_REPORT','Where the interpretation is fragile',f"""The [full robustness estimates](../output/audit/primary/econ_sensitivity.csv) distinguish weighting, history, alternative thresholds, selection, nonlinearity, heterogeneity and falsification. Keep the primary specification fixed. Among all annual candidates, 2,253 have usable one-year T, 4,157 three-year, 4,494 five-year and 4,869 any earlier history. The recency option keeps those 4,869. Requiring all components yields 4,851. Missing-history flags distinguish first observed cases from unresolved histories. No perfect record is imputed.

The alternative rank, domain and PCA ridge models have AUC {auc('rank')}, {auc('domain')} and {auc('PCA')}. PCA trades off integrity against timeliness in this sample and cannot replace the hypothesized formative construct. The seven-year rolling fit changes AUC by {change('rolling','plus_M1')}. That loss of discrimination cautions against assuming stationarity. The overlap-adjusted M1 forecast has 59 true positives, 49 false positives, 171 true negatives and 127 false negatives at 0.5. A threshold suitable for action requires a loss function.

The same model's AUC moves from 0.630 in 2022 to 0.529 in 2024. Only {info['unseen']} test notices concern issuers absent from eligible pre-2020 observations. On {info['novel']} unfamiliar-template notices, AUC is 0.583. The [subgroup file](../output/audit/primary/ml_groups.csv) excludes cells below ten observations or lacking a class. Differences across groups are descriptive and underpowered. Verified size, reporting regime and stress exposures remain unavailable.

**Feedback.** In all 2,277 eligible consecutive pairs the next T incorporates the current outcome arithmetically. Within transformations then combine historical and later T in the firm mean. Strictly prior construction avoids direct use of today's outcome but does not solve dynamic panel bias. The AUC and coefficient evidence should be evaluated separately. See [the paired sensitivity audit](PRIMARY_ECON.md).""")
    lead('TRUST_SCORE_VALIDATION_REPORT',"""**4,851 candidate M1 values and zero independent validations.** The primary score requires C, T and I. T is unknown on 2,591 records. C and I are unavailable on 24. The complete-case correlations are 0.006 for C with T, approximately zero for C with I, and −0.058 for T with I. These components need not covary in a formative model. This evidence challenges an interchangeable-indicator interpretation.

The Spearman association of I with word count is 0.388 and with issue severity is 0.289. C correlates 0.550 with hedged plans. This pattern is consistent with a measure of checkable language, which can remain uncertain. Validate conditional on narrative length, severity, industry and calendar year. [Construct checks](../output/audit/primary/score_construct.csv) use pairwise available rows. The [industry](../output/audit/primary/score_ff12.csv) and [year](../output/audit/primary/score_notice_year.csv) panels display observed means and joint coverage. Formal invariance, coder reliability, independent convergence and accuracy remain unmeasured.

**Archive provenance.** [Market-file arithmetic](../output/final/exhibits/archive_rules.csv) differs from the three-component research archive. Only one stored market score agrees within 0.000001 with complete C/T/I. With consistency included, 4,066 records lack that extra value. Refit only on 3,327 complete four-component records and just one agrees. Average available normalized items on every row, then rescale across all rows, and 7,393 agree. These are numerical identities, not recovered source code. The earlier [archive review](ORIGINAL_PIPELINE_AUDIT.md) documents inherited-count T, failed certainty replication and a proposed weighted rank agreeing on 7,365 integrity values. Neither missing generator was reconstructed exactly. Keep both historical versions out of prediction.""")
    lead('ECONOMETRIC_RESULTS_REPORT',"""**Primary result.** With supplied historical financial ranks, an interquartile increase in M1 is associated with 7.25 percentage points less delay above the supplied threshold. The within-firm sign reverses. On the same 3,154 observations the pooled slope is −0.2351 versus +0.5436 after firm and year effects. The mechanical history update is a serious rival explanation. [Primary models and feedback](PRIMARY_ECON.md) report denominators, intervals and limitations. [Tables 5–13](../output/final/exhibits/index.html#T05) show all configurations. Financial release dates are uncertified. The earlier individual cue estimates below are secondary.""")
    lead('ML_BENCHMARK_REPORT',f"""**Primary component experiment.** On {info['n']} matched notices from {info['firms']} firms, adding the proposed M1 after explicit T changes mean log loss by {ml} and AUC by {extra}. This is a conditional historical proxy. The verified B4 versus B3 comparison has no eligible rows. See [all 22 exhibits](../output/final/exhibits/index.html), [component additions](TRUST_COMPONENT_ABLATION_REPORT.md) and [language](NLP_BENCHMARK_REPORT.md).

The primary historical comparison uses 186 positives and 220 negatives. All 12 learners use the same 3,861 training cases and 406 evaluation cases for 96 composites and 96 separate-term fits. Eighteen reference and supplementary predictions bring the total to 210. The strongest M1 AUC among the twelve was {auc('SVM_composite_M1')} for a linear SVM. Its rank is exploratory. No finance-only forecast is asserted. The previously inspected 502 and 511 notice evaluations below provide separate context.

**Design.** Training labels mature before the January 2020 origin minus seven days. Exclude cutoff-day notices and require known C/T/I. Inner expansion uses 2013–15 and 2016–19 validation, with labels available before final selection. Choose the first minimum average log loss over the two folds. Training transformations include median filling, 1st and 99th percentile clipping of history controls, scaling, min-max score fits and vocabulary building. Preserve natural prevalence. All matched forecasts are conditional on an eventual observed filing. Their interpretation is retrospective even when model fitting is chronological.

Each penalized linear or additive model compares regularization C of 0.03 and 0.3. The elastic mixture is 0.5. The additive logistic model uses quadratic splines. Trees use 64 rounds or estimators and depth 3 or 5. Unpenalized logistic has one fit per fold. The linear SVM reserves the trailing fifth of its training order for a sigmoid, sharing outer training scaling. Additional ridge contrasts fix C at 0.03 except word-only at 0.3. Tuning is deliberately small. No adaptive search used held-out labels.

The threshold is 0.5. PR AUC uses trapezoids and average precision weights precision by recall steps. Calibration intercept and slope jointly regress the outcome on the logit of the forecast. Constant forecasts lack identifiable slopes. Firm resampling uses 1,000 common draws, seed 104729, conditional on fitted models. Intervals are pointwise. Centered two-sided differences use the plus-one correction and Holm adjustment over 1,292 contrasts. No deployment recalibration uses test labels. [Full diagnostics](../output/audit/primary/ml_metrics.csv) and [paired estimates](../output/audit/primary/ml_paired.csv).""")


    lead('JOURNAL_READINESS_REPORT',"""**Decision for M1.** The proposed measure is defined, auditable and unvalidated. Its predictive contribution remains uncertain and its pooled and within-firm interpretations conflict. Submission as a validated Trust or confirmatory forecasting study is premature. Preserve the negative result. The next falsifiable test is whether validated M1 improves fixed-origin log loss beyond T, verified controls and structured information on untouched observations.""")
    lead('REMAINING_BLOCKERS',"""**First decisions.** Have independent event reviewers reconcile the 50 paired filings and the 98 notices in the new no-original queue, prioritizing the three unmatched headers. Keep their work separate from the blinded 60-case language pilot. Obtain historical data releases and a documented issuer crosswalk before testing the financial grid. Complete and independently timestamp the validated specification before starting a genuinely untouched cohort. Delay accrual if the proposed window has already begun.""")
    lead('REPRODUCIBILITY_REPORT',f"""The new primary score analysis is in [the research exhibits](../output/final/exhibits/index.html). The immediate pre-M1 checkpoint contains {checks['files']} files with private ZIP SHA-256 `{checks['checkpoint']}`. Its previous manifest reconciled 4 inputs, 481 supporting files, 131 code and protocol files and 298 outputs before revision. The previously expanded suite contained 237 passing tests. See the [current audit](../output/final/exhibits/checks.json). The stage 20 script rechecks AUC by ranks, all 210 forecast denominators and log losses, and all 1,292 paired point differences. {len(check)} cluster covariance checks compare standard errors with independent calculations. The separate release recomputes M1 and reconciles earlier and current test IDs, market versions and 98 public receipts.

For exact private reproduction keep output/checkpoints/before_primary/20261218T045102954265Z and the current source receipts in addition to the files below. Use run_evaluation.ps1 from the project root. New numerical work is in output/audit/primary. Two private files contain event-level scores and forecasts. Only aggregate results enter the package. The first trial combining dense and sparse text arrays failed before output. Explicit sparse conversion fixed it. An available-case arithmetic check was added separately after the complete-case archive test exposed missing CONSISTENCY. Installation used locked Windows wheels for CatBoost, LightGBM and their dependencies. The review archive uses a separate checksum inventory for reports and graphics.""")
    lead('FINAL_RESEARCH_AUDIT',f"""**The primary three-component score gives no clear incremental forecast improvement.** TS_PRIMARY = MinMax((CREDIBILITY + TIMELINESS + INTEGRITY) / 3), using normalized components. After controlling for T explicitly, the exploratory change in log loss was {ml}. The 95% interval includes no effect. The pooled association reverses with firm effects. Independent measurement, financial and regulatory evidence is still missing.

[Open the 22 tables and figures](../output/final/exhibits/index.html) · [Primary ablations](TRUST_COMPONENT_ABLATION_REPORT.md) · [SEC follow-up](SEC_VERIFICATION_REPORT.md) · [Financial evidence](FINANCIAL_DATA_AUDIT.md) · [NLP](NLP_BENCHMARK_REPORT.md) · [Robustness](ROBUSTNESS_REPORT.md)

|Measure|Previous rebuild|Current evidence|
|---|---:|---:|
|Software tests passed|237|{m['tests']['passed']}|
|SEC originals stored|100|198|
|Documents matching submission metadata|96|191|
|Eligible verified forecast cases|0|0|
|Equal-weight candidate M1 values in this design|0|4,851|
|Independent human validations|0|0|
|Composite and separate learner cells in this design|0|96 + 96 exploratory|
|Earlier character model AUC, same 502 cases|0.6426|{old('all')}|
|Original scoped issue dispositions|56|56|

The new 406-case comparisons do not supersede the earlier historical estimates. [Three additional findings](PRIMARY_ISSUES.md) concern market-score versions, feedback and sample selection. They remain open. No original disposition is upgraded for running extra models.

## Earlier reconstruction and its baseline
""")
    add('PRIMARY_ISSUES','Additional scientific issues',"""The original [56-item ledger](RESEARCH_AUDIT_TRACKER.csv) is preserved. Additional findings have separate identifiers.

|Issue and cause|Threat|Correction and evidence|Remaining limitation|Disposition|
|---|---|---|---|---|
|P01. A market file and the historical research series have different component and missingness rules.|Substituting the market series changes the construct.|Isolated both. The [arithmetic check](../output/final/exhibits/archive_rules.csv) recovers all 7,393 market values with the available mean over four possible terms.|Original component generators and linked historical source versions are missing.|PARTIALLY_RESOLVED|
|P02. Firm means include later T updated by the current outcome.|Within estimates can reverse mechanically.|Earlier-only T construction and [feedback check](../output/audit/primary/econ_feedback.csv) covering 2,277 transitions, with a comparison excluding T.|A defensible dynamic specification needs longer independent histories and identifying assumptions.|BLOCKED_RESEARCH_DECISION|
|P03. Complete M1 requires past observable experience.|The 406 complete records select a different forecast distribution.|Re-scored fixed earlier forecasts on [the same rows and exclusions](../output/final/exhibits/common_cohort.csv).|Coverage outside this matched sample and performance in a genuinely new cohort are unknown.|PARTIALLY_RESOLVED|""")
    p=DOC/'LITERATURE_AND_NOVELTY_REPORT.md'
    text=p.read_text(encoding='utf8').split('## Primary score follow-up')[0].replace('eleven sources','twelve sources')
    put(p,text.rstrip()+"""

## Primary score follow-up

The December 18 update adds [Gu, Kelly and Xiu](https://doi.org/10.1093/rfs/hhaa009) as a comparison of learners under a common financial prediction design. Their return-prediction evidence supplies no filing AUC target. Bartov and Konchitchki already study stated expectations and the filing deadline. Ahn examines narrative prediction for a different subsequent disclosure. Here the proposed contribution is narrower. Test a fixed, formative three-part measure after accounting for the same historical performance it contains, then distinguish composite reweighting from separately estimated language terms.

The theoretical claim concerns testable expectations, past delivery and explanatory coverage. The measurement contribution is a disclosed scoring rule with explicit missing-history treatment. The empirical contribution so far is evidence of selection and sign instability. The predictive contribution is an inconclusive paired historical comparison. A novel validated construct or generalizable performance gain cannot yet be claimed.""")
    out['PRIMARY_ECON']='Econometric design and feedback'
    save(dict(**checks,delta_auc=extra,delta_log_loss=ml,eligible=info['n'],firms=info['firms'],
         baseline_auc=auc('overlap'),augmented_auc=auc('plus_M1'),notice_check=follow),D/'primary.json')
    return extras+['primary.json']

