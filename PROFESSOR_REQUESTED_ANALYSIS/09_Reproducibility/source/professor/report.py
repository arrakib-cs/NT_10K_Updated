from .tables import *
def key_pdf():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig=plt.figure(figsize=(8.5,11));navy='#173854';teal='#007568'
    def label(x,y,t,size=11,c=navy,b=False):
        fig.text(x,y,t,fontsize=size,color=c,weight='bold' if b else 'normal',linespacing=1.42)
    label(.095,.92,'ANNUAL REPORTING   /   RESEARCH NOTE                                      18 DEC 2026',10,teal,True)
    label(.095,.855,'What does prior filing reliability add?',20,navy,True)
    label(.095,.785,'The reconstructed score improves the point estimate against a simple baseline.\nThe paired interval includes zero, and the gain disappears with history and text.',11.2)
    label(.095,.723,'2,283',19,teal,True);label(.375,.723,'222',19,teal,True);label(.65,.723,'66',19,teal,True)
    for x,t in zip([.095,.375,.65],['matched observations','evaluation notices','conditional positives']):label(x,.696,t,10)
    label(.095,.628,'Change in test log loss',14,navy,True)
    d=get('contrasts')
    ax=fig.add_axes([.40,.39,.48,.20])
    rows=[]
    for i,(alg,source,target) in enumerate([('Ridge','Old','M1'),('Ridge','M0','M1'),('Ridge','M2','M1'),('Strong','M0','M1')]):
        v=d[(d.algorithm==alg)&(d.start==source)&(d.end==target)&(d.metric=='log_loss')&d.family.eq('comparison' if i==0 else 'A')&~d.component.str.startswith('label')].iloc[0]
        ax.plot([v.low,v.high],[3-i,3-i],lw=2,color=navy);ax.scatter(v.difference,3-i,color=teal,s=60,zorder=3)
    ax.set_xticks([-.015,-.010,-.005,0]);ax.set_ylim(-.6,3.6);ax.set_yticks(range(3,-1,-1),['Replace old M1','Add M1 to controls','Add T to C and I','Add M1 to history and text'])
    ax.axvline(0,lw=1,color='#A65828',ls='--');ax.tick_params(length=0,labelsize=10,pad=8)
    for sp in ax.spines.values():sp.set_visible(False)
    label(.095,.328,'Negative favors the change. Bars show paired 95% intervals from 2,000 issuer draws.',10)
    label(.095,.263,'Interpretation',14,navy,True)
    label(.095,.16,'Timeliness has the largest average numerical contribution among the three\ncomponents in structured ridge. The results do not establish an improvement.\nThe pooled slope reverses within firms. Legal deadlines, language validity and\nindependent evaluation all require additional evidence.',11)
    label(.095,.075,'Source   •   Tables 6, 13, 16 and 18     /     Conditional historical labels     /     NT 10-K only',9,teal)
    fig.savefig(EX/'Key_Findings.pdf',metadata={'CreationDate':None});fig.savefig(P/'key_preview.png',dpi=110);plt.close(fig)
def run():
    tables=base_tables()
    tag=lambda t:('tag',t)
    head=lambda t:('h',t)
    title=lambda t:('title',t)
    sub=lambda t:('sub',t)
    note=lambda t:('note',t)
    def tab(i):return manuscript_table(tables[i-1][1])
    intro=[tag('PROFESSOR BRIEF     /     NT 10-K     •     18 DECEMBER 2026'),title('Filing reliability and the Trust Score'),
    'Replacing a penalty for frequent notices with the fraction of prior eligible filings that met a conditional deadline raises average Timeliness from 0.264 to 0.775. The two measures capture different facts. A frequent filer can still meet each conditional deadline.',
    sub('The forecast comparison'),
    tab(6),note('Structured ridge. Results use the same 2,049 training and 222 evaluation notices. Lower log loss is preferable. Separate means three estimated predictors.'),
    'The old-to-new change in log loss is −0.00657, with a paired 95% interval from −0.01671 to +0.00309. Adding M1 to a stronger history-and-text model changes loss by +0.00056. Neither comparison establishes a predictive gain.',
    'Timeliness has the largest average numerical contribution in the twelve structured ridge additions. The effect varies with the other components. None of the three average contributions is distinguishable from zero.',
    sub('Scope of the finding'),
    'M1 retains equal weights and the same P1 language components. The updated success rate agrees with the latest P1 rate on the matched sample. The supplied filing dates and calendar screen remain provisional. No independently verified breach or honesty judgment is reported.']
    t1=[tag('METHODS     /     01     •     REPORTING HISTORY'),title('Reconstructing Timeliness'),
    'The unit is a supplied NT 10-K notice. An earlier ordinary annual filing is evidence for an opportunity created by an earlier annual notice. We do not add ordinary years to the population. All history is issuer specific.',
    sub('Old measure'),
    'The archived formula is 1 − min(3, max(0, nt_count − 1)) / 3. The stored field cannot be dated reliably. We retain TIMELINESS_ARCHIVE for diagnosis. The controlled comparator TIMELINESS_OLD replaces nt_count − 1 with the number of distinct earlier visible NT annual periods. This preserves the original count penalty and removes reliance on the supplied count.',
    'Only the historical convention gives a first observed issuer a one. The new measure remains missing. All matched comparisons require an observed reliability history, so the maximum raw as-of penalty score in that comparison is two thirds.',
    sub('New measure'),
    'For each origin i let Hᵢ contain only earlier eligible observations with an earlier fiscal end. Define a success as a supplied original annual filing on or before the rolled conditional end.',
    sub('TIMELINESS_NEWᵢ = Σⱼ∈Hᵢ 1[filingⱼ ≤ endⱼ] / |Hᵢ|'),
    'A notice and its matched annual filing must both precede the current notice date. Filing on the origin date remains unavailable. No prior success or failure enters until its match is observable. Exclude repeated fiscal periods, repeated visible accession keys and shared annual match dates. Count unique eligible prior opportunities once per origin. Missing histories stay missing.',
    note('The original count and the reconstructed outcome rate differ in both content and scale. Neither can establish managerial intent.')]
    t2=[tag('METHODS     /     01     •     ELIGIBILITY'),head('Which outcomes enter history?'),
    'Use the frozen P1 calendar ledger. Add the supplied historical term to fiscal year end and roll the ordinary date forward over weekends and recorded closures. Add 15 calendar days to that adjusted date and roll the resulting end again. The next business day after the ordinary date is the modeled notice limit.',
    'Require an ordered original annual form, a nonempty issuer, a term compatible with the historical regime, nonnegative ordinary delay, timely notice and the supplied Part II B response. Exclude the flagged 2020 relief window and identified metadata date conflicts. Eligibility remains an assumption. Neither accession alignment nor a checkbox authenticates all legal conditions.',
    'T_ORDINARY uses the broader unique supported original matches and the rolled ordinary date. It includes prior annual NT events only. A filing can satisfy the conditional end after missing the ordinary date. Every conditional opportunity overlaps the ordinary denominator. We never sum the two. Verified extension and voluntary commitment rates have zero signed opportunities and stay blank.',
    sub('Windows and support'),
    'The all-history rate uses every known eligible opportunity, following the earlier project design. One-, three- and five-year alternatives use the prior notice anniversary inclusive through the day before origin. For decay, the weight is 2 raised to minus age in days divided by 1,095. Normalize by total weight. Effective size is squared weight sum divided by the sum of squared weights.',
    'The matched panel has 6,983 historical uses across 2,283 origins, including 5,326 successes and 1,657 misses. These are repeated uses of earlier events. The mean of issuer-origin rates differs from the pooled ratio.',
    note('Regulatory basis • SEC Exchange Act Rules interpretations 135.03 and 135.04. See the linked primary materials in the reproducibility folder.')]
    t3=[tag('METHODS     /     02     •     CONSTRUCTION'),title('Rebuilding the equal-weight composite'),
    'Credibility and Integrity are the frozen P1 fields for every controlled comparison. Each item averages four binary checks. Each component averages five items. Credibility describes clarity, specificity, checkability, alignment and qualifications. Integrity addresses cause, responsibility, remediation, progress and breadth. A missing required item leaves the score missing.',
    'The archived raw count, the as-of count, nominal V2 reliability and the corrected conditional success rate remain different variables. The old and new controlled composites differ only in the choice of T.',
    sub('MM(x) = (x − training minimum) / training range'),
    'TRUST_SCORE_OLD = MM[(MM(C) + MM(T old) + MM(I)) / 3]',
    'TRUST_SCORE_NEW = MM[(MM(C) + MM(T new) + MM(I)) / 3]',
    tab(5),note('Fields in the table are already normalized. Missing counts refer to the 5,861 screened observations. M0 contains controls and has no score.'),
    'For descriptions we use the matched retrospective reference for M1 and both old comparators. Reduced specifications use their available screened references. For forecasting, every bound is estimated anew on the actual training rows, then frozen. Values are clipped separately to [0,1] before and after averaging. A constant range stops estimation.']
    t4=[tag('METHODS     /     02     •     COMPARABILITY'),head('What the change in score means'),
    tab(3),note('The stored T row inserts the inherited count into the fixed P1 checklist score. It is a diagnostic reconstruction. The archived release with different language definitions remains separate.'),
    'New and as-of old T correlate 0.073. The corresponding composites correlate 0.413. The mean score change is +0.0722. Scaling changes the numerical spread as well as the ordering. No favorable shift was built into a success criterion.',
    'For 2020–24, fitted C and I bounds are [0.05, 0.55] and [0.05, 0.75]. The as-of count penalty ranges from zero to two thirds in training. The conditional rate ranges from zero to one. The outer upper bounds are 0.785714 and 0.952381 respectively, both with a zero lower bound. No matched M1 evaluation values required clipping.',
    'Each composite enters a model as a single standardized predictor. Separate-feature runs standardize each normalized input independently. Standardization uses the training sample. No empirical outcome determines the within-score weights. PCA, rank and earlier domain weights appear only as sensitivities.',
    'The as-of legacy count disagrees with the stored penalty in 1,794 matched observations. This establishes that the count fields are unsuitable substitutes for one another. It does not establish the cause of every discrepancy.']
    ml1=[tag('METHODS     /     03     •     PREDICTION'),title('Matched machine learning experiments'),
    'The target is a supplied annual filing after the rolled conditional end. The nominal sensitivity changes both training and evaluation labels while keeping the same inputs and IDs. Because prevalence changes, the resulting loss difference cannot by itself measure forecast improvement.',
    'Structured controls are month, Parts II A and C, Part IV item 3, log narrative length, severity and template indicators. Part II B defines eligibility. The baseline excludes all C, T and I scores. No financial field, latest-notice snapshot, future outcome, quarterly history or unverified company attribute enters the forecasts.',
    'Words and Characters add log prior period count, log one plus mean prior delay and last prior failure, plus either word or character TF-IDF. Strong includes both. Counts use log one plus the count. Training-only vocabulary uses minimum document frequency three, sublinear weights, 300 word unigrams and bigrams and 650 within-word character 3–4 grams. History can convey overlapping information without including the exact rate.',
    'The structured set covers unpenalized logistic regression, ridge, LASSO, Elastic Net, spline logistic GAM, random forest, Extra Trees, histogram boosting, XGBoost, LightGBM, CatBoost and linear SVM. The three text learners use ridge. Additional checks include SVD, NMF topics, averaging, stacking, calibration, score-only, rolling training and alternative weighting.',
    'Family A appends a single scaled score. Family B fits separate component coefficients or features. Both use the same 12 directed edges. A composite edge can change the relative scale of existing predictors. It is not a structural estimate of a component’s effect.']
    ml2=[tag('METHODS     /     03     •     VALIDATION'),head('Temporal and statistical controls'),
    'Use 2010–12, 2013–15 and 2016–19 validation blocks. Each training set ends before its validation origin and must have observed outcomes strictly before the seven-day embargo. Validation outcomes used in tuning must mature before 25 December 2019. The historical test is 2020–24. Missing baseline controls use training medians. No score is imputed.',
    'Use mean validation log loss for the score-free baseline to choose one trial per learner. Apply that setting to all matched configurations. The inherited two-point grids use inverse penalties 0.03 and 0.3 or tree depths 3 and 5. Logit is fixed. Boosted and forest settings use 64 iterations or trees. SVM calibration reserves a later training tail. Supplementary calibration and stacking also separate the base fit from the later tail. See source for solver-specific settings.',
    'Report ROC-AUC, trapezoidal PR area, average precision, log loss, mean squared probability error and calibration of the outcome on forecast log odds. Threshold metrics use 0.5. If no positive is predicted, precision is reported as zero by convention. NPV is undefined with no predicted negatives. Review capacity covers 10% with fractional allocation for ties.',
    'Seed 104729 fixes 2,000 paired issuer draws per evaluation cohort. Resample complete issuer histories in the test rows and hold the fitted forecasts fixed. Exclude undefined draws by metric. Pointwise percentile intervals accompany centered two-sided bootstrap tests. Holm adjustments apply within algorithm and family and globally to inferential contrasts. Counts and prevalence are descriptive.',
    'Training uncertainty, common calendar shocks and repeated historical inspection remain outside these intervals. Validation scores used for tuning are descriptive. Confirmatory performance requires an independent future cohort.']
    a=[tag('RESEARCH REPORT     /     01     •     SAMPLE'),head('A comparison of reporting histories'),
    'An annual late notice signals a reporting problem, but repeated notices and repeated failures to meet a conditional end are different events. We hold the same text-based evidence fixed and test whether observing earlier resolutions adds useful information beyond notice frequency.',
    tab(1),note('Table 1. Rows overlap. Archived retention is shown for reconciliation. The SEC probability frame and the supplied analytical sample are distinct.'),
    'The 847 stored documents cover 385 sample notices, 346 annual originals, 113 annual amendments and three notice amendments. In the supplied data, 5,001 candidate accessions include 4,979 with aligned period and notice dates. Thirty-six cases pass the separate document pairing screen. These leads support review without authorizing a legal determination.',
    'The 7,393 archived rows reproduce 3,585 nominal positives. Rolling both dates yields 2,371. No separate corrected_labels.csv with independently auditable provenance was available. We use the frozen P1 provisional ledger. Never-filed and censoring conclusions require independently verified follow-up.']
    b=[tag('RESEARCH REPORT     /     02     •     CONSTRUCTS'),head('Evidence and coverage'),
    tab(2),note('Table 2. Common reference population of 2,283. Earlier ordinary years without an NT are outside the primary definition.'),
    'The all-history measure is available for 3,751 of the 5,861 screened observations. There are 1,875 with no earlier annual notice and 235 with earlier notices but no usable opportunity. Among the observed rates, 777 have partial coverage. The first-observed cases remain visible in the ledger.',
    'On matched cases 56.0% of reconstructed rates equal one. An issuer with a single success can receive the same rate as an issuer with many successes. Keep the denominator visible. Windows reduce support substantially and a performance ranking on unmatched samples would be misleading.',
    'The new rate agrees with P1 across the entire matched sample. Across all 7,460 inputs one invalid origin is now excluded from history. Thus the principal reconstruction changes the comparison with the older count penalty. It is not a separate improvement over the latest P1 measure.',
    'The change in construct is material. A high rate describes success among observable prior notice opportunities. It says little about ordinary years or why some companies give more detail.']
    c=[tag('RESEARCH REPORT     /     03     •     PREDICTION'),head('How much information does each component add?'),
    tab(13),note('Table 13. Change in structured ridge log loss. Negative favors the added component. All limits are paired 95% issuer intervals.'),
    'Averaging four edges per component gives −0.00484 for T, −0.00098 for C and +0.00024 for I. The interval for T spans −0.01539 to +0.00525. Separate features give −0.00377, −0.00014 and +0.00011 respectively for T, C and I. The numerical ordering does not establish superiority.',
    'When added to the other two components, T reduces loss by 0.00563, C reduces it by 0.00155 and I increases it by 0.00059. Each interval includes zero. These conditional differences are in Tables 8–10 with the other metrics.']
    e=[tag('RESEARCH REPORT     /     04     •     INFERENCE'),head('Contradictory associations within firms'),
    tab(18),note('Table 18. Conditional exceedance as a binary outcome. Industry and year controls enter pooled models. Within estimates remove issuer means and include year indicators.'),
    'Across 2,283 complete observations the pooled M1 slope is −0.2210, with issuer-clustered SE 0.0726. A 0.155 interquartile move corresponds to −3.43 percentage points. The multiplicity-adjusted p-value is 0.186. The old as-of score slope is +0.0002.',
    'On the same 1,873 repeat observations, the reconstructed pooled slope is −0.2862 and the within-firm slope is +0.8203. Freezing T at its first observed level while retaining the matched scale reduces the within estimate to +0.0461. The corresponding old-score slopes are −0.0451 and +0.0064.',
    'History feeds back because a current delay can enter a later score. Fixed effects remove stable differences but do not remove this dynamic dependence. The PPML coefficient on nonnegative ordinary delay is −0.331 with p = 0.485. No causal explanation is identified.']
    j=[tag('RESEARCH REPORT     /     05     •     CONCLUSION'),head('What survives a stronger benchmark?'),
    'Against the simple baseline, M1 changes ridge log loss from 0.60688 to 0.60143. The difference is −0.00545 with a paired 95% interval of −0.01528 to +0.00358. ROC-AUC rises from 0.55279 to 0.58809. With separate predictors the loss is 0.60307 and AUC is 0.58848.',
    'History and conventional text narrow the comparison. Strong has loss 0.59910 without M1 and 0.59966 with it. The change is +0.00056 with limits −0.00081 and +0.00202. AUC moves from 0.60344 to 0.60577. Ranking and probability accuracy need not move together.',
    'Among factorial runs the lowest validation loss belongs to Words M0. Its test loss is 0.59889 and AUC 0.60130. Among M1 composites Words has the lowest validation loss, followed by test loss 0.59942 and AUC 0.60218. The historical test minimum across the factorial is Characters M6 at 0.59805 with AUC 0.60742. The highest factorial AUC is 0.60859 for GAM M4. These extremes are descriptive.',
    'The count penalty and success rate answer different questions. Timeliness has the largest numerical contribution to the simpler ridge model. The uncertainty, dependence on history and small differences against stronger controls do not support a claim of general incremental predictive value.',
    note('Supporting evidence • Tables 6–17, Figures 7–18 and the paired comparison workbook. All experiments use the previously inspected historical period.')]
    detail=[tag('RESULTS     /     CONTROLLED COMPARISONS'),head('How to interpret the competing tests'),
    tab(16),note('Loss differences are in natural-log units per notice. Label comparisons change the outcome being forecast.'),
    'Nominal and rolled definitions produce 97 and 66 positives respectively on the same 222 notices. Holding M1 fixed, nominal-target training and scoring yield loss 0.67330. Changing the target to the rolled comparison gives 0.60143. Much of a raw change can reflect prevalence. It is not a model improvement estimate.',
    'Within the rolled target, replacing the old score raises ROC-AUC by 0.0430 with limits −0.0405 and +0.1272. Replacing nominal V2 history instead yields a much smaller gain of 0.0013. The baseline definition matters.',
    'The character model with the earlier V2 reliability composite has the lowest observed loss across the wider matched comparison set at 0.59751 and AUC 0.60606. This reference uses the older nominal history. It is not the prespecified primary measure.']
    det2=[tag('RESULTS     /     VALIDATION AND DECISIONS'),head('Discrimination, calibration and review capacity'),
    tab(14),note('Equal-weight mean validation log loss. The final historical evaluation is separate.'),
    'The 222 evaluation notices come from 133 issuers. At the 0.50 threshold, structured ridge M1 identifies zero positives. Accuracy is therefore 156/222 and balanced accuracy is 0.50. The calibration intercept and slope are 0.731 and 1.602. At a top-decile review budget the model captures 3.60 positives per 100 notices, versus 3.96 without the score.',
    'The one-, three- and five-year M1 comparisons use 70, 150 and 171 notices. Against all history on those identical rows the loss changes are −0.00703, −0.00310 and −0.00436. Decay gives −0.00272 on 222. Each interval includes zero. Coverage and the existing design favor retaining all observed history.',
    'The earlier character AUC of 0.64263 is recoverable from 502 archived predictions. It concerns a different cohort and label. The replay table contains 505 historical series. It preserves previous results independently of the new fits.']
    limitations=[tag('EVIDENCE STATUS     /     REMAINING REQUIREMENTS'),head('Limits on interpretation'),
    sub('Filing evidence'),'The input panel is selected on supplied annual matches. Unknown eligibility, historical filer class, relief, notice representations and amendments can change classifications. Reviewers must sign the applicable clock and follow-up for each event. An unmatched report does not establish permanent failure. Ordinary years without notices cannot be inferred from this panel.',
    sub('Information available at prediction time'),'Current form boxes and narrative are assumed to reflect the original notice. Candidate issuer codes and filing dates still require authentication. Financial publication dates and revisions are unresolved. We exclude these controls and retain industry only for retrospective econometrics. No real-time or causal claim follows.',
    sub('Measurement'),'The count provenance is unresolved. P1 language checks can share evidence and favor detailed disclosures. Two readers and independent adjudication must complete the blinded 60-case pilot. No human judgments or verified commitment outcomes were generated. A separate validation sample must follow.',
    sub('Evaluation'),'Repeated historical inspection, the number of models and only 133 evaluation issuers constrain interpretation. Bootstrap intervals omit refitting and common time shocks. Freeze a prospective comparison before viewing further outcomes. Confirmatory status remains unavailable.']
    docs=[(EX/'Professor_Executive_Summary.docx',[intro]),(METH/'Reconstructed_Timeliness_Methodology.docx',[t1,t2]),(METH/'Reconstructed_Trust_Score_Methodology.docx',[t3,t4]),(METH/'ML_Methodology.docx',[ml1,ml2]),(DOC/'Final_Professor_Research_Report.docx',[intro,a,b,c,e,j]),(DOC/'Detailed_Results_and_Interpretation.docx',[detail,det2]),(DOC/'Research_Limitations.docx',[limitations])]
    save([paper(path,pages) for path,pages in docs],'document_checks',AU)
    key_pdf()
if __name__=='__main__':run()

