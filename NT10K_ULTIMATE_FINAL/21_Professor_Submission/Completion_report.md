# Annual filing delays • Completion report
## A. Professor requirements
Verified scope means the stated operation was checked. A status never certifies an underlying construct.
1. **2000–2024 window** — FIXED_AND_VERIFIED. All annual source years in range. See [reconciliation](../03_Original_Project_Replication/reconciliation.csv).
2. **Preserve both notice forms** — FIXED_AND_VERIFIED. Immutable full source indexed by hash. See [preservation](../02_Master_Data_and_Provenance/preservation.csv).
3. **Annual notices only** — FIXED_AND_VERIFIED. Normalized annual filter, one row per source key. See [reconciliation](../03_Original_Project_Replication/reconciliation.csv).
4. **Exclude undisclosed status** — PARTIALLY_RESOLVED. No unknown supplied values. Historical status needs review. See [reconciliation](../03_Original_Project_Replication/reconciliation.csv).
5. **Exclude transitions** — FIXED_AND_VERIFIED. No positive transition flag. See [reconciliation](../03_Original_Project_Replication/reconciliation.csv).
6. **Exclude missing CUSIP** — FIXED_AND_VERIFIED. No blank identifier. Security continuity separate. See [reconciliation](../03_Original_Project_Replication/reconciliation.csv).
7. **Exclude financial firms** — PARTIALLY_RESOLVED. No observed finance SIC. 34 annual codes missing. See [industry](../05_Financial_Variable_Recovery/industry.csv).
8. **Match Cao et al. length** — BLOCKED_BY_DATA. Publisher record located. Exact equation requires methods text. See [outcomes](../04_SEC_Outcome_Validation/outcomes.csv).
9. **Keep raw variables** — FIXED_AND_VERIFIED. Literal cells verified against annual master. See [preservation](../02_Master_Data_and_Provenance/preservation.csv).
10. **Retain raw and winsorized** — FIXED_AND_VERIFIED. Both orderings plus archive columns. See [winsor](../05_Financial_Variable_Recovery/winsor.csv).
11. **Retain dependent variables** — PARTIALLY_RESOLVED. Exact severe_q3 alias not found. Proxy labelled. See [outcomes](../04_SEC_Outcome_Validation/outcomes.csv).
12. **Preserve financial controls** — PARTIALLY_RESOLVED. Preserved. Forecast vintages unresolved. See [financial_gate](../05_Financial_Variable_Recovery/financial_gate.csv).
13. **Historical Timeliness** — PARTIALLY_RESOLVED. Strict earlier opportunities. Legal eligibility pending. See [prior_support](../06_Timeliness_Validation/prior_support.csv).
14. **Rebuild three-part score** — PARTIALLY_RESOLVED. Equal weights. Construct validity pending. See [ridge_grid](../12_Machine_Learning/ridge_grid.csv).
15. **Repeat earlier ML** — PARTIALLY_RESOLVED. Saved vectors replayed. Historical model state unavailable. See [random_replay](../03_Original_Project_Replication/random_replay.csv).
16. **Add one component** — FIXED_AND_VERIFIED. Each component in every order. See [six_paths](../12_Machine_Learning/six_paths.csv).
17. **Compare exclusions** — FIXED_AND_VERIFIED. Twelve edges and M1 versus M0 per family. See [ridge_edges](../15_Statistical_Validation/ridge_edges.csv).
18. **Keep Transparency separate** — FIXED_AND_VERIFIED. Stored and contextual candidates. See [transparency](../10_Transparency_Consistency/transparency.csv).
19. **Keep Consistency outside M1** — FIXED_AND_VERIFIED. Retained with missing first observations. See [language_links](../10_Transparency_Consistency/language_links.csv).
20. **Repeat-filer interaction** — FIXED_AND_VERIFIED. Archive consistency on repeat observations. See [moderation](../13_Econometrics/moderation.csv).
21. **Econometric robustness** — FIXED_AND_VERIFIED. Year and industry controls, issuer clustering and within checks. See [replication](../13_Econometrics/replication.csv).
22. **Truncated OLS** — FIXED_AND_VERIFIED. Positive clipped days. Selected sample. See [replication](../13_Econometrics/replication.csv).
23. **Falsification and reverse tests** — FIXED_AND_VERIFIED. Failures retained. No causal resolution. See [placebos](../13_Econometrics/placebos.csv).
24. **Investigate missing SIC** — PARTIALLY_RESOLVED. Mapping cross-check complete. Vintage unresolved. See [industry](../05_Financial_Variable_Recovery/industry.csv).
25. **Supplied CAR analysis** — PARTIALLY_RESOLVED. Replayed. Missing independent daily return chain. See [car_models](../14_Event_Study/car_models.csv).
26. **Use firm in manuscript** — FIXED_AND_VERIFIED. Manuscript terminology scanned. See [literature](../18_Final_Manuscript/literature.csv).
27. **Retain supported theory** — FIXED_AND_VERIFIED. Information asymmetry, reporting history and response. See [literature](../18_Final_Manuscript/literature.csv).
28. **ML structure and Tables 4–7** — PARTIALLY_RESOLVED. Four ML panels. Original reference paper and email absent. See [ridge_grid](../12_Machine_Learning/ridge_grid.csv).
## B. Original data preservation

The full 19,039 × 95 file is immutable. The restricted annual master contains 7,460 rows and 717 columns, of which 95 are literal raw columns. All 708,700 annual raw cells agree. The restricted 7,393 × 151 professor file matches the archive byte for byte. Among its 702,335 common cells, 59,810 differ in formatting or numerical representation and agree within 1e−12 absolute and relative tolerances. The processed three-part index reproduces throughout. The CAR file carries a different historical score.

## C. Sample reconciliation

The annual source contains 2,522 firms. Dropping 24 missing texts and an additional 43 repeated firm-years recreates the 7,393 archive. Nine-control completeness removes 194 for 7,199 cases and 2,477 firms. The separate six-control screen gives 7,231, then 7,198 after industry availability. The intersection is 7,166. No identified exclusion explains 7,165. Conditional calendar adjustment moves 1,214 of 3,585 nominal positives inside the window. The 2,371 remaining positives include unscreened rows. Neither the 1,647 nor 334 historical count is supported by the reconstructed transitions.

The scientific branch starts with all annual notices. Screening leaves 5,861. Of these, 2,226 lack usable C and a further 1,352 lack T. Complete scores cover 2,283 notices, 938 firms. After maturity restrictions 2,049 records train and 222 evaluate models. The evaluation comprises 133 issuers and 66 provisional positives.

## D. Financial controls

Preserved with zero certified prediction coverage for each field — at, sale, firm_age, sprate, rd2at, ebitdp2at, tobQ, leverage2at, leverage2at2, Cash2at, MKCAP, M2B, capx2at, altz, ROA1, ROA2, ROE, LntobQ, LNMKCAP, LNTA, LNSALES, lag_firm_age, lag_sprate, lag_at, lag_lnta, lag_ebitdp2at, lag_tobq, lag_ROA1, lag_ROA2, lag_ROE, lag_leverage2at, lag_leverage2at2, lag_Cash2at, lag_capx2at, lag_altz, CURR_PRICE_CLOSE, CURR_TSO, CURR_TSO_MC, PRIORQU_TSO_MARKCAP, exchg, big4, IS_ACCEL_FILER. The first two financial tracks are retrospective. Public prior-year XBRL facts form 176 candidate pairs, including 13 evaluation notices. Exact source, period, unit scale, entity, denominator and vintage still require attestation. A validated profit margin and rating scale are unavailable.

## E. Trust Score

For individually normalized c, t and i let M denote a clipped outer MinMax with a training-only reference for prediction. A = M((c+t+i)/3) is primary. B uses normalized (S+α)/(N+α+β) for t. C = M((cti)^(1/3)). D = M(3/(1/c+1/t+1/i)). E = M(mean of training midranks divided by training N). F substitutes normalized posterior 2.5th percentile for t. G = M(min(c,t,i)). C and D are zero for a zero component. Require all inputs. T2 uses S/N with N positive. Single prior successes account for 622 of 1,279 perfect histories. One-, three- and five-year windows cover 1,014, 1,916 and 2,081 of 2,283 cases. I5 repeats four checks. Independent annotation remains pending.

## F. Old and new forecasts

Random-test ROC areas for 1,447 above-median delay records, baseline to augmented, are logistic 0.6203 to 0.6176, LASSO 0.6204 to 0.6188, RF 0.6471 to 0.6437 and XGBoost 0.6400 to 0.6422. These replay saved probabilities. The following comparisons use provisional adjusted outcomes on 222 common test notices. Values in brackets are pointwise 95% issuer intervals. Recall uses the 0.5 default.

|Model|AUC [interval]|AP|Loss|Brier|Recall|Calibration intercept / slope|
|---|---|---|---|---|---|---|
|T2.Ridge.A.M0|0.5528 [0.459, 0.644]|0.3523|0.6069|0.2082|0.000|0.697 / 1.560|
|T1.Ridge.A.M1|0.5451 [0.452, 0.636]|0.3418|0.6080|0.2086|0.000|0.504 / 1.351|
|T2.Ridge.A.M1|0.5881 [0.499, 0.671]|0.3887|0.6014|0.2059|0.000|0.731 / 1.602|
|V2full.Ridge.A.M1|0.6262 [0.540, 0.708]|0.3863|0.5995|0.2054|0.000|1.717 / 2.526|
|B5.Ridge.A.M0|0.6034 [0.510, 0.688]|0.3855|0.5991|0.2050|0.000|0.263 / 1.073|
|B5.Ridge.A.M1|0.6058 [0.514, 0.690]|0.3885|0.5997|0.2052|0.000|0.224 / 1.036|

Composite Ridge M1 has zero positive calls at 0.5. At the development cutoff of 0.286814 it captures 23 of 66 and gives 39 false positives. Strong-baseline loss worsens by 0.00055 [−0.00085, 0.00199]. No reliable incremental benefit has been established. The history-plus-text B5 name is inherited. It excludes unverified financial controls.

## G. Professor-requested component contrasts

|Set|Added|A AUC|B AUC|A loss|B loss|
|---|---|---|---|---|---|
|M0|Base|0.5528|0.5528|0.6069|0.6069|
|M1|CTI|0.5881|0.5885|0.6014|0.6031|
|M2|CI|0.5540|0.5554|0.6071|0.6068|
|M3|TI|0.5648|0.5882|0.6030|0.6032|
|M4|CT|0.6020|0.5880|0.6008|0.6030|
|M5|C|0.5538|0.5538|0.6067|0.6067|
|M6|T|0.5877|0.5877|0.6031|0.6031|
|M7|I|0.5556|0.5556|0.6070|0.6070|

M1 minus M2 adds T (+0.0341 / +0.0331), M1 minus M3 adds C (+0.0233 / +0.0003), M1 minus M4 adds I (−0.0139 / +0.0005). These are A / B changes in AUC. Other single-component edges and orderings appear in the incremental workbook. The mean pointwise contribution over the four composite edges is +0.0092 for C, +0.0316 for T and −0.0084 for I. Intervals include zero.

## H. Econometrics

The historical current-control regression gives −1.3322 on log delay and the available-lag analogue gives −1.3633. Matched PPML for days gives −0.3307 (p = 0.485). The reconstructed linear probability estimate changes from −0.2862 pooled to +0.8203 within 528 repeat firms on 1,873 cases. The pooled estimate with feedback controls is −0.0500. The within estimate with T frozen is +0.0461. A negative between-firm component coexists with updating based on past outcomes. Rejected falsification checks and persistent selection preclude a causal claim.

## I. Event study

Of 7,393 supplied rows, 2,075 have short-window value-weighted CAR, averaging −2.00%. Replaying the historical controlled slope gives +0.01517 on 2,062. Among the same 443 matched events, the embedded, processed and reconstructed score slopes are +0.0380, +0.0438 and −0.0178. The last interval is [−0.0851, +0.0495]. These results use supplied returns, pending independent reconstruction.

## J. Remaining scientific requirements

The following entries reproduce each unresolved item in the phase ledger. Each ID maps to its provenance, affected findings and verification procedure in Final_Research_Issue_Ledger. Inherited wording describes the earlier finding. Current evidence is in the topic reports. No inherited issue was upgraded merely because a program ran.

### Blocked By Data (31)

- **02** Potential use of future financial information. — Even earlier period ends lack publication evidence.
- **04** Survivorship and sample-selection bias. — The supplied matched sample cannot identify firms absent from the extract.
- **05** Incorrect firm and reporting-event matching. — Candidate IDs are local keys. No annual links independently certified.
- **25** Negative and extreme filing-delay values. — Arithmetic consistency cannot certify either date or the filing match.
- **27** Failure to account for time-to-event information and censoring. — Unresolved cases and competing exits cannot be inferred from observed pairs.
- **28** Overlapping event windows. — Calendar proximity neither reconstructs trading windows nor captures all other news.
- **30** Market-data sample-selection problems. — Availability differs by sample and window. Missingness may be informative.
- **32** Differences between event-study code and manuscript specifications. — Original estimation history, timestamps, factor definitions and dependence structure remain uncertain.
- **42** Existing research on management commitments and grace periods. — No comparable replication or new evidence on reliability can be claimed.
- **47** Weak historical commitment-reputation measurement. — No empirical sample supports a reputation estimator or shrinkage choice.
- **48** Unclear incremental information contribution. — There are no independently validated attributes for the P2 comparison.
- **49** Unusual financial ratios and questionable denominators. — Extreme values may reflect units, near-zero denominators or mismatched periods. Missing ROE does not imply negative equity.
- **51** Auditor selection endogeneity. — Selection on complexity and distress prevents a causal auditor comparison.
- **P05** PIT support — Historical vintage review required
- **C05** Independent obligations and dated opportunities absent — Retain gate. See sections 12 and 16.
- **C07** Legal deadline and relief review — Retain gate. See sections 12 and 16.
- **C09** Security returns and signed events — Retain gate. See sections 12 and 16.
- **C11** Unverified financial vintages — Retain gate. See sections 12 and 16.
- **PR04** Stored count — 1,794 disagreements with as-of penalty on matched observations.
- **PR06** Timeliness — Earlier matured conditional outcomes only. Same as P1 in matched population.
- **PR08** Ordinary years — Observed annual NT years only. No extrapolation to missing normal years.
- **PR09** Financial controls — No signed point-in-time vintage.
- **PR10** Issuer mapping — Source identifiers and SEC leads, historical continuity unresolved.
- **U01** severe_q3 alias — Obtain original Stata program
- **U02** Industry sample of 7165 — Obtain original exclusion log
- **U03** Financial clock — Authorize and validate original disclosure vintages
- **U04** Industry chronology — Resolve missing SIC and vintage
- **U05** Reference format — Supply reference article and correspondence
- **U06** CAR score identity — Reconstruct security and benchmark returns
- **U08** Scale replication — Validate tie rules against Stata output
- **U11** Cao construction — Obtain full methods and replication crosswalk

### Blocked By Human Validation (20)

- **10** Linguistic certainty incorrectly treated as credibility. — Modal frequency can include denials and legal language. No credibility construct has been validated.
- **12** Narrative length incorrectly treated as specificity. — Dates can be fiscal dates and named organizations need not explain a delay.
- **15** Favorable financial news confused with good disclosure. — Unobserved economic severity can confound text associations.
- **16** Unvalidated composite Trust Score. — Recreating an aggregate cannot demonstrate construct validity or honesty.
- **45** Missing management commitment and fulfillment dataset. — A filing expectation or checkbox cannot verify an unconditional undertaking.
- **46** Missing independent human validation. — Neither packet generation nor synthetic agreement validates an extraction rule.
- **56** Unvalidated narrative reason classifications. — Topic mentions can be routine, negated or incidental to the reported delay.
- **P04** Sparse context — No human error rates
- **P06** Deadline evidence — Independent response and legal review required
- **C02** Relations, revisions and task scope need readers — Retain gate. See sections 12 and 16.
- **C03** Strict versus A1 C4 applicability — Retain gate. See sections 12 and 16.
- **C06** Qualified independent readers and held-out precision — Retain gate. See sections 12 and 16.
- **PR02** SEC sample — 847 document records, 36 mechanical pairs in supplied panel.
- **PR03** Labels — Conditional dates. No signed breach determination.
- **PR05** Disclosure quality — P1 indicators fixed. Independent reader validation outstanding.
- **PR07** Verified commitments — No independently supported prior promises.
- **NEW04** Unsigned SEC supplement — No legal promotion
- **NEW10** Sparse rating evidence — Independent returns absent
- **U07** Text history — Inspect continuity evidence independently
- **U09** Supplement alignment — Review signed pairs and deadlines

### Blocked By Research Decision (7)

- **29** Unsupported claims about delayed investor reaction. — Window differences cannot identify delayed response or investor attention.
- **41** Overlap with existing late-filing research. — A scoped review cannot establish priority or a first contribution.
- **P02** History feedback — No demonstrated instruments or exogenous variation
- **C12** Prospective approval and untouched outcomes — Retain gate. See sections 12 and 16.
- **PR11** Historical prediction — Repeatedly examined calendar years. No independent confirmation.
- **NEW07** Independent confirmation — Independent freeze and future evidence
- **U10** Alternative risk screens — External lock and prospective cohort

### Partially Resolved (42)

- **01** Incorrect extension threshold of 21 days versus the applicable annual-report extension rule. — The >15 screen cannot establish legal breach.
- **03** Historical timeliness leakage. — Available outcomes still depend on supplied filing links. History can be left truncated.
- **06** Missing original narrative feature-construction code. — The original component builder and exact 03b input remain missing.
- **07** Invalid conversion of text and dates into numeric missing values. — Preservation confirms fidelity to the source, not event accuracy.
- **09** Inconsistent datasets, archived outputs, and reproducibility. — Full provenance of the earlier score versions remains uncertain.
- **11** Arbitrary integrity-component weights. — Close arithmetic agreement does not support the weights or latent construct.
- **13** Inconsistent variable definitions between code and manuscript. — Historical discrepancies persist and vendor semantics are partly undocumented.
- **14** Historical reporting behavior confused with current disclosure quality. — First observed notice is not necessarily first ever.
- **17** No clearly established incremental narrative prediction benefit. — A provisional comparison cannot establish incremental value given verified baseline risk.
- **18** Correlation incorrectly interpreted as causation. — Associations remain exposed to unobserved causes. No treatment effect is identified.
- **19** Remaining omitted-variable and confounding problems. — Samples differ. Time-varying complexity, fraud risk and distress can affect wording and delays.
- **20** Incorrect or weak permutation tests. — Conditional symmetry and cross-firm independence are assumptions. Calendar shocks may remain.
- **21** Incorrect interpretation of statistical significance. — Neither p-value establishes economic importance or measurement validity.
- **22** Incorrect fixed-effects transformations or standard errors. — Few calendar clusters and time-varying confounding still limit inference.
- **23** Incorrect interpretation of interaction coefficients. — Groups reflect observed notice history. Exposure and outcome remain proxies.
- **24** Multiple-testing problems. — This family does not cover future windows or exploratory model comparisons.
- **26** Incorrect interpretation of log-transformed coefficients. — Conditional contrasts are sensitive to model choice and known resolution selection.
- **31** Inconsistent Trust Score versions across datasets. — The bridge cannot certify original score version or SEC identity.
- **34** Preprocessing leakage. — Historical data vintages and domain shift remain outside the preprocessing check.
- **36** Incomplete model evaluation. — Pointwise intervals condition on the selected fit and observed firms and cannot establish transportability.
- **37** Invalid interpretation of negative Gini importance. — Correlated predictors and few exchangeable histories can distort ranking.
- **38** SHAP incorrectly interpreted as causality. — Feature dependence affects attribution. No causal intervention is estimated.
- **43** Algorithms incorrectly presented as the scientific contribution. — Feature-count matching alone cannot establish a new economic mechanism.
- **44** Incorrect or insufficiently verified references and benchmarks. — The review grades are reported by its author. The entire bibliography and numerical comparability remain unverified.
- **50** Insufficient crisis-year exclusion tests. — Period exclusions cannot remove correlated changes in sample composition or issuer risk.
- **52** Unsupported causal interpretation of the post-SOX indicator. — Calendar boundaries cannot establish each firm's regulatory exposure.
- **55** Industry shares incorrectly interpreted as industry filing rates. — The industry coding and sample coverage require review before estimating rates.
- **P01** Market score version — Generator unavailable
- **P03** Selection — No population forecast
- **C01** Indicator duplication remains — Retain gate. See sections 12 and 16.
- **C04** Rank dependence persists after matching — Retain gate. See sections 12 and 16.
- **C08** Historical lead association and selection — Retain gate. See sections 12 and 16.
- **C10** Historical prediction only — Retain gate. See sections 12 and 16.
- **PR01** Annual population — 7,460 unique source notices retained. No NT 10-Q history.
- **PR12** Archive — Metrics from frozen vectors. Original random split and feature timing limitations persist.
- **NEW01** T2 ceiling — Unknown missing years
- **NEW02** Development threshold — Review cost unknown
- **NEW03** Exact text similarity — Short-text cosine is approximate
- **NEW05** Sampling uncertainty — Training histories held fixed
- **NEW06** Cold-start history — Provisional outcomes only
- **NEW08** Threshold trade-off — No operational recommendation
- **NEW09** Contradictory slopes — No exogenous variation

### Precision and confirmation

Power calculations use only the 2010–2019 development fold probabilities with mature outcomes. We sum centered paired loss differences within issuer and apply a finite-cluster correction. The normal approximation assumes stable cluster composition and independent issuers. The 0.001, 0.005 and 0.010 changes are planning scenarios, not agreed economic cutoffs. See development_precision.csv for sensitivity to the nominal error rate.
- T2 uses 1019 notices across 539 issuers. Illustrative two-sided 5% power at an absolute loss difference of 0.005 is 0.575. The 80% minimum detectable change is 0.00652.
- B5 uses 1019 notices across 539 issuers. Illustrative two-sided 5% power at an absolute loss difference of 0.005 is 1.000. The 80% minimum detectable change is 0.00062.

No frozen financial baseline, signed complete labels, independent registration or genuinely new evaluation cohort exists. The strong baseline generated nearly identical probabilities with and without M1 in development. A large assumed gain with unchanged, tiny variance can mechanically produce power near one. The projected sample sizes are conditional illustrations. Projections below 50 clusters are withheld because the approximation is unreliable there. Reader sample sizes require the pilot. Prospective claims require a separate signed lock.

## K. Scientific assessment

* Source integrity is strong for retained source values. Upstream selection, period eligibility and source lineage remain open.
* Measurement has a reproducible operational definition. Independent construct validity remains unestablished.
* Predictive evidence is exploratory and the incremental result is inconclusive.
* Econometric evidence is associational and sensitive to history feedback.
* Reproducibility is supported by linked public aggregates, a verifier and an authorized local runner. Restricted inputs are necessary for full recomputation.
* Professor review is appropriate with these disclosures. Journal-ready validation and confirmatory claims remain premature.

## L. Deliverables

The two root ZIPs contain the updated research deliverables. The independent edition adds source. See START_HERE.md for commands, INVENTORY.csv and SHA256.json for member details, and the external receipts for exact archive hashes. The one-command runner performs the 41 phase checks separately from the 400 scientific and 16 reporting checks inherited from V2. All 29 workbooks were reopened. All 16 reports received structural and estimated preview checks. Native Word pagination was not verified.

## M. Draft email

Dear Dr. Naym,

I reconstructed the annual-notice panel, preserved the original variables and repeated the component comparisons. The historical pooled association remains negative, but the within-firm estimate reverses. On 222 matched notices, adding the score to history and text did not improve log loss. The supplied CAR evidence also remains inconclusive for the reconstructed score.

I have separated the historical results from the provisional filing outcome and documented the remaining filing, financial and independent-reader checks. I would welcome your guidance on the original sample exclusions and the reference table layout.

Best regards,  
Abdur Rahman Rakib
