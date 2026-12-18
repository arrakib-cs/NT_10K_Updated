from .base import *
import shutil
F=DEST/'10_Final_Tables_and_Figures'
L=DEST/'11_Literature_and_References'
H=DEST/'14_Human_Validation_Package'
V=DEST/'15_Test_and_Verification_Evidence'
R=DEST/'reproducibility'
def csvs():
    ml=get('ML')
    x=ml[ml.model.isin(SETS)].copy()
    x.insert(2,'components',x.model.map(SETS).replace('','none'))
    x['evidence']='P1 provisional'
    x['verified_V3_T_available']=False
    x.to_csv(DEST/'07_M0_M7_Ablation_Results.csv',index=False)
    rows=read(OLD/'results/TRUST_SCORE_VERSION_COMPARISON.csv')
    rows=pd.concat([rows,pd.DataFrame([dict(version='P1',definition='Corrected disclosure and prior NT outcomes',model=k,components=v or 'none',status='exploratory',reason='Conditional supplied schedule and provisional links',validated=False) for k,v in SETS.items()])])
    rows.to_csv(DEST/'06_Trust_Score_Version_Comparison.csv',index=False)
    a=get('label_counts')
    a['source']='10_events. Original uses supplied term. Rolled assumes eligibility. Inferred substitutes unique alternative schedule only for sensitivity.'
    a['verified_applicable']=0
    a.to_csv(DEST/'05_Corrected_Label_Audit.csv',index=False)
    defs="""source_record_id|Private unique supplied observation. Preserve repeated firms and periods
notice_date|Supplied NT 10-K date. Exact dissemination timestamp unavailable
report_period|Supplied fiscal end
nominal|Period plus supplied DeadlineDays in calendar days
ordinary|Nominal rolled to next open business day if closed
notice_limit|First open business day strictly after ordinary
conditional_end|Ordinary plus 15 calendar days rolled forward if closed
provided_actual_date|Supplied annual match. Annual form and sequence checked separately
original_supplied|Permitted annual form family and ordered period, notice, supplied match and nonempty issuer
days_ordinary|Supplied match minus ordinary in calendar days
days_conditional|Supplied match minus conditional end in calendar days
duration|Supplied match minus notice in calendar days
old|Supplied match more than 15 days after nominal
late|Supplied match strictly after conditional end. Provisional target
inferred_days|Unique different historical term compatible with a notice on the due date or next business day
inferred_late|Alternative screen with inferred_days when present. No substitution in main
regime_sensitive|Candidate historical terms give different conditional labels
screen|Valid supplied sequence, possible term, nonnegative ordinary delay, no flagged relief or metadata date conflict
main|Screen plus notice no later than limit and Part II B equals one
applicable_deadline|Reserved for reviewed applicable date. Missing throughout
days_applicable|Original date minus verified applicable deadline. Missing throughout
extension_miss|Reviewed eligible missed extension. Missing throughout
verified_actual|Signed original observation date. Missing throughout
unresolved|No independent legal resolution
confidence|Mechanical document lead, metadata lead or supplied only
label_source|Local events plus calendar scenario
prior_count|Distinct prior annual NT periods visible before current date and earlier fiscal end
prior_known|Unique prior periods with unique matured supplied annual matches passing main
prior_open|Prior count less prior known. Includes exclusions and uncertain links
prior_last|Most recent qualifying proxy by notice chronology
prior_delay|Average prior qualifying ordinary delay in days
C|Mean C1 through C5, strict missing rule
I|Mean I1 through I5
T|One minus average late over prior known. Missing with no such records
T_lag|Same calculation omitting last qualifying prior notice
A1|Average C1 C2 C3 C5 only in prespecified single-position screen, otherwise C
M1|Outer MinMax of the equal mean of separately normalized C T I
B2 reliability|One minus fitted conditional screen risk, chronological cross-fitting for B6
severity|Any inherited severity dictionary match. Separate binary covariate
template|Inherited boilerplate dictionary match
words|Natural log of one plus supplied narrative word count
ff12|Supplied industry group for descriptive models only
year|Calendar year of notice
testable|One unambiguous dated nonrevised affirmative position without condition and a supplied ordered match
provisional_met|Supplied annual date on or before testable stated target
verified_met|Independent fulfillment reserved and empty
captured_per_100|Cases caught per 100 notices under fractional top tenth allocation with split boundary ties"""
    pd.DataFrame([v.split('|') for v in defs.splitlines()],columns=['variable','definition']).to_csv(DEST/'04_Variable_Definitions.csv',index=False)
    issues=read(OLD/'results/UPDATED_RESEARCH_AUDIT.csv')
    lookup=['label_counts','tests','INDICATOR_OWNERSHIP_MATRIX','econometrics','market','ML_pairs','commitments','selection','recomputed']
    issues['submission_basis']=[lookup[next(i for i,cap in enumerate([5,9,16,27,32,40,44,48,56]) if int(k)<=cap)] if k.isdigit() else dict(P01='market',P02='econometrics',P03='selection',P04='ADVERSARIAL_TEST_RESULTS',P05='financial_audit',P06='inference_documents')[k] for k in issues.issue_id]
    issues['submission_review']='Preserve prior disposition within its original scope only. No independent evidence promotion.'
    more=[
        ('C01','Indicator duplication remains','I5','PARTIALLY_RESOLVED'),
        ('C02','Relations, revisions and task scope need readers','ADVERSARIAL_TEST_RESULTS','BLOCKED_HUMAN_VALIDATION'),
        ('C03','Strict versus A1 C4 applicability','C4_transition','BLOCKED_HUMAN_VALIDATION'),
        ('C04','Rank dependence persists after matching','robustness','PARTIALLY_RESOLVED'),
        ('C05','Independent obligations and dated opportunities absent','verified_support','BLOCKED_DATA_REQUIRED'),
        ('C06','Qualified independent readers and held-out precision','joint_power','BLOCKED_HUMAN_VALIDATION'),
        ('C07','Legal deadline and relief review','label_errors','BLOCKED_DATA_REQUIRED'),
        ('C08','Historical lead association and selection','falsification','PARTIALLY_RESOLVED'),
        ('C09','Security returns and signed events','market','BLOCKED_DATA_REQUIRED'),
        ('C10','Historical prediction only','ML_pairs','PARTIALLY_RESOLVED'),
        ('C11','Unverified financial vintages','financial_audit','BLOCKED_DATA_REQUIRED'),
        ('C12','Prospective approval and untouched outcomes','cohort_audit','BLOCKED_RESEARCH_DECISION')]
    extra=[dict(issue_id=k,category='Submission correction',original_problem=v,status=z,submission_basis=a,submission_review='Retain gate. See sections 12 and 16.',scientific_promotion='No') for k,v,a,z in more]
    save(pd.concat([issues,pd.DataFrame(extra)]),'UPDATED_SCIENTIFIC_AUDIT')
def reports():
    for p in [F,L,H,V,R]:p.mkdir(parents=True,exist_ok=True)
    csvs()
    write(DEST/'03_Trust_Score_Final_Methodology.md',"""# Disclosure Trust | P1, historical research candidate

TS_PRIMARY = MinMax((CREDIBILITY_NORMALIZED + TIMELINESS_NORMALIZED + INTEGRITY_NORMALIZED) / 3)

The professor’s specification remains M1. Each included component receives the same weight. V1 retains archived arithmetic. V2 retains the earlier benchmark. V3 is the ordinal research proposal with reviewed history. Full V3 M1, M3, M4 and M6 remain unavailable. P1 applies the corrected candidate extraction with a clearly provisional historical NT component. No component has independent reader validation.

## Construction

Read the ownership matrix and the ordered rubric in section 14 together. Each binary check contributes one quarter to its item, irrespective of frequency. C averages claim clarity, factual specificity, checkability, internal alignment and conditions. I averages cause, responsibility, response, progress and coverage. An unreadable narrative yields no score. Indeterminate C4 disables C. A zero for readable evidence means no recognized support. A missing score is never replaced with a neutral or perfect value.

T is the share meeting the conditional end among earlier, strictly observed NT outcomes. Same date, current period, unresolved matches and ambiguous duplicates cannot contribute outcomes. An earlier public notice with an unobserved outcome can still count in frequency. T excludes ordinary years. Absence of a prior NT is not evidence of a perfect record. Date and company links remain provisional.

For each component subtract the reference minimum and divide by the reference range. Average included results and repeat the transformation on the mean. A zero reference range stops computation. Descriptive models use their specified estimation population before the repeat restriction. For forecasts fit both sets of bounds within training at each origin, clipping held values to [0,1] at each stage. The 2020 matched bounds are [0.05,0.55], [0,1], [0.05,0.75] and outer [0,0.95238095]. See bounds.csv for exact decimal values. Neither step changes the weights to optimize performance.

M0 has no score. M1 through M7 include CTI, CI, TI, CT, C, T and I respectively. The available population varies by configuration. The paired population requires all three. M0 in predictive comparisons starts from B3. M0 in regressions retains the fixed effects and has no score coefficient.

## Estimation details

B0 uses the training prevalence because no authorized dated financial set cleared review. B1 includes log one plus prior count, known count and average ordinary days, T, prior outcome and a no-history indicator. Missing baseline covariates on wider samples use training medians only. This preprocessing never fills a score. B2 adds affirmative plan, condition and denial. B3 adds month, Part II A/C, Part IV 3, log length, severity, template and sublinear TF-IDF word unigrams/bigrams and word-boundary character 3–4 grams, minimum document frequency three, caps 300 and 650. Vocabulary and IDF are training only.

B4 adds M1. B5 adds raw C, T and I individually. B6 adds predicted filing reliability, one minus B2 risk. Fit earlier years only for each training year, center available predictions and use zero incremental contribution before both classes exist. The test feature comes from the development fit. This alternative repackages B2 information. No verified commitment history enters it.

Matched ablations use fixed logistic ridge C = 0.1. The separate learner grid in forecast.py minimizes unweighted mean log loss across three chronological windows independently for B3 and B4. The local lock fixes folds, primary comparison and uncertainty. It does not constitute external registration of the detailed grid. Temporal splits admit returning firms. These estimates concern historical observations with supplied outcomes. Conditioning on eventual matching precludes a real-time performance claim.

Log loss uses natural logs and probabilities clipped at 10⁻¹² and 1 − 10⁻¹² for reported risks. PR-AUC integrates precision over recall by trapezoids. AP is reported separately. The constant prediction has only two PR endpoints. The resulting trapezoidal area of 0.649 is an interpolation artifact. Use AP of 0.297 for the constant baseline. Classification uses 0.5 and zero for undefined positive precision. Calibration regresses the outcome on the forecast logit where identified. Top-decile allocation splits ties. Paired intervals resample supplied issuer clusters with replacement, holding fitted predictions fixed. Holm adjustment covers all reported paired rows, including aliases. The economic models use issuer-clustered covariance with a finite-sample correction. Reported coefficient intervals are pointwise. Holm is separate for the main regression family, archived returns, and falsification checks.
""")
    write(T/'SEMANTIC_EXTRACTION_AUDIT.md',"""# Evidence attribution and scope

The frozen GROUPS mapping contains 40 slots. C1 and I5 reuse claim_object. C2 and I1 reuse issue. C3 and I2 reuse owner_act. I5 additionally reuses causal_issue, owner_object and stage_object within I. Each slot carries nominal weight 0.05 within its domain before range scaling. I5 has no independent primitive indicator. Preserving it rewards breadth twice. Without I5 the C–I rank association falls from 0.290 to 0.115 across 4,758 jointly observed rows. I ranks correlate 0.965 with their leave-one-out versions. Both series remain sensitivities pending content review.

The corrected parser requires a filing predicate and annual report object. A dated target must attach directly to that predicate’s report. Tax, quarterly, auditor-task and unsupported amendment dates do not qualify. Passive constructions preserve an unknown agent. Relative horizons, incomplete dates, alternatives, conditional wording, reversals, statutory statements and denials keep separate flags. The progress rule compares actor, normalized action and affected work. Contradictions suspend disputed progress and consistency. Remaining-work language can identify a task without proving responsibility. Local evidence in spans.csv retains the literal offsets and whether a flag survived suppression. Some joint inferences span the full text.

In the supplied texts 140 single, affirmative, unqualified expectation dates passed a provisional comparison screen. Supplied matches were on or before 104. No explicit voluntary promise passed that screen. These are algorithmic statements, with no verified fulfillment denominator. SEC language is reported separately, preserving notice amendments.

All named adversarial fixtures are synthetic. The finite patterns still miss paraphrases and cross-sentence links. A scope rule can count two facts within one clause. Repeated task nouns, passive ownership, double negatives, aliases and ambiguous conditions require review. No support was found for same_actor or ordered_work. Inspect failures as well as apparent hits. No estimate of real-world sensitivity follows from fixture performance.
""")
    write(T/'LENGTH_SEVERITY_ROBUSTNESS.md',"""# Length and severity

Within the 4,205 jointly scorable old and corrected cases, rank both sides then remove the group mean for each exact match stratum with at least two cases. The residual C–I correlations are 0.304 for word count (4,057), 0.323 for binary severity (4,205) and 0.302 for their intersection (3,916). The earlier joint-stratum value was 0.577. Within severity strata C and log length still correlate 0.218, I and log length 0.069.

Regressing the ranks separately on log length, binary severity, template, year and industry yields residual correlations 0.307 and 0.585 for corrected and earlier measures. This is a descriptive adjustment on common support. Severity is a coarse lexical proxy. Missingness, unobserved complexity and shared evidence prevent an interpretation of construct independence. No score is residualized for use in a model.

Repetition, boilerplate, unrelated material, added distress, paraphrase and verbosity fixtures preserve the scored items in the specified examples. Review the exact sentences and expected states in ADVERSARIAL_TEST_RESULTS.csv.
""")
    write(T/'MISSINGNESS_AND_APPLICABILITY_REPORT.md',"""# C4 and coverage

The earlier 1,351 missing C observations comprise 24 unusable records plus 350 conflict screens and 977 insufficient records. Retaining the other four earlier items and allowing C4 anywhere in [0,1] gives group mean bounds of [0.385,0.585] and [0.049,0.249]. These are arithmetic limits on the original omissions, without assuming missingness is random.

The new parser recovers 553 of the 1,327 readable omissions but loses 1,904 previously scored cases. Strict C now covers 4,758. Of these, 4,072 are assessable with no recognized C4 evidence and 686 have support. The exclusions comprise 2,498 with unknown scope, 179 with conflict or ambiguity, one structurally inapplicable screen and 24 unusable texts. A screen cannot establish a true absence.

Local lock.json specified a sensitivity before the corrected comparison. For one isolated affirmative position or identified completed task with no qualifying exception, average the other four items. Keep all other unknowns missing. A1 adds one observation. Its pooled estimate is −0.2200 versus −0.2210. The lock is local and the historical data were already familiar. This comparison has little leverage over the broader missingness problem.

In the screened population, 2,283 complete cases have a 28.21% proxy rate versus 23.09% among 3,578 excluded cases. Their median narrative lengths are 66 and 62 words. P1 describes a selected population. Include explicit missingness in coverage analysis and preserve the available-case models. Never recode unknown as absent.
""")
    write(T/'VERIFIED_HISTORY_INPUT_CONTRACT.md',"""# Review-only historical data contract

The frozen release stays unresolved. Use the two blank schemas in section 14 privately under output/submission/private/review_staging as obligations.csv and origins.csv. Use ISO dates, UTC-offset instants, ten-digit issuer strings and canonical dashed SEC accessions. Retain a separate signed register of every obligation, gap, transition and exit. The staging module accepts supported domestic annual form families in 1999–2024. Route unsupported regimes, mixed relief and uncertain dates to exception review.

Each issuer and fiscal period must be unique. Verify original filing identity separately from every amendment and NT accession. Provide two distinct reviewer codes, a signature date, signed factual availability, effective ordinary date before special relief, any independently authorized replacement due date, eligibility and end, any unique voluntary promise target, continuous observation end and earlier competing exit. Enter yes, no or unknown where specified. Keep missing dates empty. Date-only outcomes mature conservatively at the next day boundary. Use available for the latest public evidence required, never the date of retrospective review.

Place authenticated evidence files in proofs and their SHA-256 values in each corresponding hash field. The origin register binds each forecast to an independently reviewed coverage register. Only mark complete after verifying every required reporting period. A custodian must authenticate signatures and dates offline. The loader checks attestations and hashes only. It cannot authenticate humans or determine the law.

Create approved.json with purpose equal to review_only, independent_signatures_checked set to true and keys obligations.csv and origins.csv containing the two input SHA-256 values. A separate custodian must pin that JSON digest out of band. In the locked environment use python -m submission.evidence --pin followed by that digest. The output staged digest file remains separate. No script promotes evidence or reopens V3.

T1 counts prior supported annual opportunities on the ordinary clock, T2 eligible extensions, T3 unique voluntary dates. Each ratio counts original filings by the relevant bound over successes and fully observed matured misses. Exclude exits before or at the bound, incomplete misses and observations with availability or maturity at or after origin. A missing denominator stays missing. Each dimension counts at most once per period. Periods and shared_periods expose reuse. Report dimension counts, wins, effective sample sizes and one-, three-, five-year, full and decay windows as configured. Only complete histories with all three dimensions can produce a staged average. Currently all three denominators are zero and overlap is unknown.
""")

    write(DEST/'12_Research_Audit_and_Remaining_Limitations.md',"""# Research audit | What the evidence permits

The updated ledger carries all 56 original issues and six supplements with their prior scope. It adds twelve correction entries. Its nine inherited FIXED_AND_VERIFIED dispositions concern bounded tasks in earlier releases. The new analysis promotes no scientific status. The contents of submission_basis refer to CSV stems in section 10 or 15. Earlier paths refer to the frozen project.

## Outcome validity

No corrected_labels.csv with an auditable key and provenance was located. The private labels.csv is a new keyed reconstruction. The source panel retains 7,460 annual notices, without consolidating firms or years. Reconcile dates to the supplied term and delay before applying any adjustment. The 7,393 historical subset is solely a reconciliation population.

Conditional due date calculations use domestic scenarios. Allow a 90-day ordinary schedule, 75 days for accelerated periods ending from 15 December 2003 and 60 days for large accelerated periods ending from 15 December 2006. Keep small-business forms on their separate historical screen. Apply the local observed holiday calendar and recorded closures to both ends. Check notice timing against the next business day. Exclude possible broad relief from the main model when ordinary dates fall from 1 March to 1 July 2020. This deliberately conservative exclusion does not determine entitlement. Other issuer-specific relief and complete closure exceptions remain open. Recheck historical filer transitions, period changes, exhibits, actual representations, availability and all relief before using a legal label. No supplied date was overwritten.

On all rows, 340 supplied terms fall outside the period scenarios. Conditional classification varies across plausible schedules for 3,295. Among 5,861 screened notices, 1,105 precede the modeled due date. Excluding those leaves 1,855 scored rows with pooled slope −0.1891. Another sensitivity relaxes the notice and Part II B screens, leaving 2,538 scored rows and slope −0.2124. Neither identifies legal compliance.

The separate SEC register contains 41,073 notice keys, 34,739 metadata pairs and 4,943 without a candidate original. All remaining cases remain traceable. No unmatched case is assigned permanent nonfiling. The frozen probability draw includes 385 notices, 346 original documents, 113 annual amendments and three notice amendments. The 279 mechanical pairs, 44 sampled cases without an original and 96 sampled cases with amendments refer to different criteria. Only 36 mechanical document leads overlap the supplied population. Six of 894 alternative-term cases have a sampled pair. All six original dates agree with supplied matches. Four cover screens support the timing alternative. One cover is unknown and one large-filer classification predates that category in the reviewed schedule. All six lack a usable regulatory box in the SEC extraction. No unreviewed cover classification authorizes substitution. Preserve the earlier 50-pair and 98-notice reviews separately, including overlap. Use signed continuous follow-up and exit evidence before any survival or competing-risk model.

## Selection, inputs and identification

Later linked financial periods affect 4,818 of 7,393 archived observations (65.17%). This is a period comparison, not a count of precisely dated releases. The local historical stock and ratios lack authenticated availability, denominator, scale, currency, original accession, restatement history or entity mapping. The auxiliary public-facts review found 410 of 414 ratios above ten in absolute value in the smallest asset band. Compare annual periods, denominators, revisions and release dates before considering any ratio. No such financial field enters the forecasts. No complete feature set is certified point in time.

The latest-notice field points forward for 6,623 archived rows. This establishes a dangerous field, without proving its use in a particular archived score. It and later filer snapshots are excluded from forecast inputs. Notice language and form boxes are assumed observable on filing, subject to document-version confirmation. The cohort itself conditions on retrospective availability of an original. No deployment claim follows.

Two further diagnostics hold the complete-sample scaling fixed. Removing nine rows that share a company and annual period or supplied annual match date with another source record leaves 2,274 rows with slope -0.2093. The within estimate is +0.8239 on 1,864 repeats. Restricting to the 1,110 scored cases where the classification agrees under every applicable candidate term leaves -0.2025 pooled and +0.7644 within on 766 repeats. These restrictions alter selection. See link_sensitivity.csv for pointwise intervals and Holm adjustment within this supplementary family.

Of 133 evaluation issuers, 83 also contribute training rows. The other 50 account for 70 notices. Adding M1 increases estimated log loss slightly in both partitions. These small post-fit partitions are descriptive. Other issuers can have prior history even without a matched estimation row. Last training maturity is 14 November 2019. See issuer_overlap.csv.

The lead regression is a feedback diagnostic only. Within estimators may absorb a firm's typical level while retaining endogenous variation from a lagged outcome. The last-outcome adjustment, frozen T and leave-last-out estimates do not resolve dynamic-panel bias. Uneven gaps, selected repeats and no defensible exclusion restrictions undermine an instrumental-variables or dynamic GMM interpretation. Unobserved distress is a plausible common cause.

## Remaining inputs

1. Independent filing reviewers must sign keys, period, original and amendments, class, applicable relief, eligibility, commitments, follow-up and exits. Retain unresolved cases and inclusion weights. Use the existing document hashes and sampling ledger before collecting additional targeted records.
2. Two independent readers and a blinded third reader must return the pilot, followed by a distinct powered validation. Do not expose outcomes.
3. Obtain authorized dated financial histories and any independent security/return panel with timestamps, exchange sessions, delistings, factors and non-overlap checks. Separate pre-notice, immediate, subsequent and annual-release windows. No verified market or survival analysis is available.
4. Freeze definitions, eligibility, paired loss as primary endpoint, development selection, calibration, secondary metrics, dependence and multiplicity before prospectively sealing predictions. Follow the prior study design and obtain independent registration. Hold follow-up separately until maturity. No new cohort was opened. Existing storage sufficed for this release.
""")
    write(DEST/'13_Reproducibility_Instructions.md',r"""# Reproduce the local correction

From the authorized project root with the original inputs, predecessor releases, manifest-checked upstream outputs and the locked 64-bit CPython 3.12 environment, run one PowerShell command.

~~~powershell
.\run_submission.ps1
~~~

The wrapper runs the complete tests in a fresh temporary directory, rebuilds keyed labels and text checks, prepares the pilot, verifies power calculations, fits the historical models, checks the critical statistics and builds both archives. Use a clean working copy for replays. Existing predecessor releases stay untouched. The runner does not transmit material, fetch new data or authorize historical evidence. Put reviewer returns through the separate workflow.

The source subfolder mirrors project-relative paths. The public package supports independent integrity and aggregate metric checks without private inputs. With the archive extracted, run the standard-library script reproducibility/submission/verify.py with the ZIP path as its argument. It validates paths, CRC, member hashes, grouped rank sums, log losses, squared errors and paired differences. Use manifest SHA-256 and the companion digest to detect changes. Office byte metadata can differ on re-creation. Compare numerical tables with tolerance 10⁻⁸. Machine-specific logs, row keys, labels, predictions, identities, input documents and quotes remain private.

Read section 10 as the numerical source. Section 15 supplies input hashes, tests and prior evidence. The two workbooks are static research snapshots. Missing entries are intentionally blank. Matched analyses share IDs by design. Available-case comparisons describe different populations. This archive does not confer vendor redistribution rights or permit re-estimation without authorized inputs.
""")
    write(DEST/'16_Before_vs_After_Research_Report.md',"""# Reconciliation with the earlier study

|Question|Archived or reported|Correction and disposition|
|---|---|---|
|Target|3,585 positives, proposed 1,647 and 334 inferred|The historical 7,393 reproduce 3,585 from nominal delay over 15. Rolling both ends gives 2,371, with 1,214 switches to zero and none to one. A different explicit timing screen identifies 891 alternatives and 2,014 positives after substitution. The 1,647 and 334 counts lack an auditable file and rule. No inferred replacement enters the primary screen.|
|Main population|Multiple earlier filters|7,460 unique source rows. 6,817 pass the broad screen, 5,861 add notice timing and box B. Of these, 1,470 exceed the conditional end. All legal outcomes remain open.|
|Feedback|−0.2351 pooled versus +0.5436 within on 3,154|Corresponding P1 estimates are −0.2862 and +0.8203 on a different 1,873. Conditioning on prior outcome shifts pooled toward zero. Hold history fixed and within falls to +0.0304.|
|Future Trust|Archived lead beta −0.5954, p ≈ 1.17 × 10⁻⁷|The falsification fails. Next calendar year’s selected P1 is also associated with current log duration. Never use the lead prospectively.|
|Reverse direction|Archived delay indicator −0.05452 and days −0.0001761, p ≈ 0.0000414 for days|A small per-day unit does not rule out endogeneity. P1 on days gives −0.000031 with p = 0.510. Neither regression identifies direction.|
|PCA|Replay coefficient 1.7399 with p = 0.53195, 7,231 rows and variance share 0.419|Withdraw the significance claim. The new standardized PC1 sensitivity also fails to distinguish its log-duration slope from zero. Keep equal weighting.|
|Consistency|Reported in earlier discussion and tested as an interaction|Archived imputation of 0.5 and a repeat interaction produced −0.2497 and +0.3736. Preserve both in legacy_replay. A separate similarity component needs a prior comparable narrative. It was outside the approved three-component score. Within-text C4 has a different meaning.|
|Figure 1|Annual counts described as a broad trend|Rebuilt counts refer to supplied notices, including multiple observations per issuer. The peak was 508 in 2005. The 2024 count was 115. Coverage changes preclude an incidence trend.|
|Table 10|First-only heading included a first-time indicator and interaction|A constant group dummy cannot identify that slope in the named subsample. Separate archived log-delay slopes were −0.5553 and −1.0853 on 3,035 and 4,196. No new first-observed M1 is defined. Use available narrative components.|
|ML|Historical character AUC 0.6426 on 502|No verified 1,353-case key list or same-design cohort. 2020–24 contains 594 supplied, 590 retained, 434 screened and 222 complete. On the 222, character-only text with the same structured features gives 0.5954, word-only 0.5844 and both 0.5876. No causal attribution across cohorts.|
|CAR|Claimed +0.054 to +0.004|The identical 443 linked observations give +0.04084 to −0.02032 for archived value-weighted [−1,+1] returns, with both intervals crossing zero. Remove investor-pricing language.|

The extracted older manuscript has 15,254 whitespace tokens including tables. This is not a journal body word count. The replacement counts are recorded with section boundaries in section 15. Dates distinguish notice, fiscal period, filing and maturity. Unmatched citations and unsupported benchmark comparisons were removed. The curated sources match the new manuscript.

The initial narrow relation implementation left only 157 scorable C records and two evaluation cases. Review of missing language exposed omitted inability statements and task descriptions. Those patterns were expanded and the earlier output retained privately. LASSO convergence required the liblinear solver. Elastic Net uses the longer iteration cap. The probability clipping convention was aligned across uncertainty calculations and the B6 cross-fit now uses the same indicator scaling as the B2 reference. These are disclosed computational revisions. All inspected historical comparisons remain exploratory.
""")
    write(H/'README.md',"""# Independent pilot administration

The authorized coordinator holds separate blinded_A.zip, blinded_B.zip and blinded_C.zip under output/submission/private. The public copy contains the codebook and blank schema only. Never circulate the submission, keyed crosswalk, outcomes or machine screens to readers. Verify text-use permission and reader independence before transferring the role-specific package. No package has been sent.

Each person reads the same 60 cases in an independent order, completes all 2,880 checks and provides a separate independence attestation. Preserve literal quotations and leading zeros. Store validated UTF-8 sheets as A.csv, B.csv and C.csv in the private returns directory. In the authorized root run .\\.venv_nt10k\\Scripts\\python.exe -B -m submission.review. Inspect disputes only after blind coding. The coordinator verifies attestations, records reasons for every difference in resolution.csv using the same schema and reruns review. Never allow an automatic majority to override a substantive disagreement.

The script checks each positive excerpt against the assigned text. Human supervisors must also verify that each excerpt supports that exact check. Compare readers A and B first and then the algorithm with adjudication. Report full confusion counts, common-case denominators, unknown counts, raw agreement, unweighted and linearly weighted kappa, ordinal alpha, precision, recall, sensitivity, specificity and F1. A binary positive is one and an ordinal positive requires two of four checks. Intervals are 1,000 paired case resamples with one case per pilot group. Undefined metrics stay blank. The enriched pilot is for calibration only.

Reserve independent groups for Specific and Actor sensitivity and specificity. The reproduced exact simultaneous precision design needs 287 per class under ideal readability and independence. At 20% prevalence that implies 1,588 groups, at 10% 3,194, and at 2% 16,040. Only 2,027 groups are reserved. After the pilot, lock conservative prevalence bounds, indeterminate and nonresponse fractions, within-group dependence and familywise endpoints. Simulate precision under those assumptions before freezing a target. Sample one per group where possible. If insufficient, expand independently or use an explicitly weighted enrichment design.
""")
    from .review import CHECKS
    pd.DataFrame([dict(case='',check=k,rating='',excerpt='',note='',reader_code='') for k in CHECKS]).to_csv(H/'checks_blank.csv',index=False)
    for path in (P/'review_staging').glob('*_blank.csv'):shutil.copyfile(path,H/path.name)
    for name in ['UPDATED_HUMAN_VALIDATION_CODEBOOK.md','joint_power.csv','validation_power.csv']:shutil.copyfile(T/name,H/name)
    write(T/'TRUST_SCORE_CORRECTION_REPORT.md',"""# P1 correction record

The submitted M1 keeps equal component weights. The historical estimand is a supplied annual filing beyond a conditional calendar end. The review-ready historical contract remains inactive. The semantic correction trades coverage for stronger object attribution. Two alignment checks have no support and I5 fully reuses other checks. Independent annotations remain necessary.

The same repeat observations yield opposite cross-sectional and within-firm associations. Adding M1 to the fixed conventional model worsens estimated log loss by 0.000317 with a paired 95% interval from −0.000102 to +0.000759. This is inconclusive. Read sections 03, 12 and 16 together with the measurement reports and evidence ledger. Superseded numerical comparisons remain archived in the predecessor release and selected aggregate files in section 15.
""")
    for path in T.glob('*.*'):
        if path.suffix not in ['.csv','.md']:continue
        dst=V if path.stem in ['tests','recomputed','UPDATED_SCIENTIFIC_AUDIT','word_counts'] else F
        if path.name!='UPDATED_HUMAN_VALIDATION_CODEBOOK.md':shutil.copyfile(path,dst/path.name)

