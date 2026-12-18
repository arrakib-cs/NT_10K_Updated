# Phase 00 | Original research pipeline

**Historical replication only.** The original firm-year sample and the arithmetic that combined stored components into Trust are recoverable. The full chain from source narratives to validated Trust, from notice to correct annual filing, or from daily prices to abnormal returns remains unresolved. The replay agrees with **1,367 selected numeric cells across 37 archived CSVs** at their reported precision. That agreement includes the effects of the historical errors described below. It does not establish valid measurement, identification, forecasting or legal compliance.

All paths below for generated evidence are relative to [output/historical](../output/historical/). Keep the extracts, record-level ledgers and predictions local under the source data restrictions. See the [56-issue tracker](RESEARCH_AUDIT_TRACKER.csv) for corrections and outstanding work.

## How to rerun

The reconstruction reads the originals as data. It never imports or runs an original script. The archive paths are in [config/archive.json](../config/archive.json). From the project root, after local source inventory, run the historical comparison and the separate incremental prediction comparison.

```powershell
.\.venv_nt10k\Scripts\python.exe scripts/00_archive.py
.\.venv_nt10k\Scripts\python.exe scripts/00_legacy_ml.py
```

The narrative stage also writes `text/comparison.csv`. Check [summary.json](../output/historical/summary.json) first. A missing archive can leave only the raw selection replay available. Disregard earlier comparison files after a blocked or interrupted run. [archive.py](../src/data/archive.py) covers lineage, versions, selection and formulas. [historical_models.py](../src/data/historical_models.py) reconstructs the archived estimators. [manuscript_replay.py](../src/data/manuscript_replay.py) tests candidate explanations of the Word tables independently. These modules are isolated from the corrected feature construction.

## Source versions and manuscript

- The working historical reference is the canonical archive. All 137 files indexed in its configured mirror have identical SHA-256 values. Only the former has the primary input at `data/raw/merged_in_.csv`. Both also have a nested backup. [Archive inventory](../output/historical/archive_inventory.csv) lists hashes, dimensions, headers, functions, file references and alternate script versions. [Archive comparison](../output/historical/archive_comparison.csv) pairs relative paths. Git metadata, hidden directories and compiled caches are excluded.
- The local primary file matches the canonical raw file byte for byte. The distinct 18,958-row, 146-column `data/raw/data_with_trust_score.csv` is an older mixed population and is excluded. The financial dictionary has 86,553 rows. Original acquisition, source joins, public release timestamps and the population of omitted or failed filers cannot be recovered from this merged extract.
- The matching reference titles were found **without the numbered download suffixes** in the configured reference directory. [audit.txt](../output/historical/audit.txt) covers the 14-slide research audit. [review.txt](../output/historical/review.txt) contains the 112-entry scoping review. It flags overlap with Bartov and Konchitchki and suggests distinguishing the severity of problems, management commitments and the additional information in language. These are leads from the supplied review. Independent verification of every bibliographic entry is outstanding. [gaps.txt](../output/historical/gaps.txt) records the companion proposals.
- [manuscript.txt](../output/historical/manuscript.txt) extracts `When Firms Fail to File on Time.docx` with four figures, 16 main tables and Appendix A. [table_compilation.txt](../output/historical/table_compilation.txt) is the separate eight-table `NT_Trust_ALL_TABLES_FINAL_v6.docx`. [Exhibit index](../output/historical/document_exhibits.csv) maps captions to extract lines. Table numbers are version-specific. No executable mapping connects the two documents with the exported CSV numbering.
- The original `notebooks/exploratory.ipynb` has zero cells. No fitted model files or complete environment lock were found. README, logs and textual summary reports describe past runs. They cannot replace missing code or model states.

## Cohort and exclusions

Script 01 uses the notice flags and drops missing text, restricts the supplied year to 2000–2024, sorts by firm, year and notice date, and keeps the first record per firm-year. The replay starts with normalized `FORM_FKEY` and retains the source row number as the tie breaker. The annual flags agree here. The annual-report type in `AC_FORM_FKEY` is a separate field.

| Step | Rows left | Evidence |
|---|---:|---|
| Source, 95 fields | 19,039 | Unmodified primary file |
| Annual notices | 7,460 | 11,579 quarterly notices removed |
| Narrative available | 7,436 | 24 missing |
| Year restriction | 7,436 | No further removals |
| Earliest notice per firm-year | 7,393 | 43 suppressed, leaving 2,522 firms |

[Disposition ledger](../output/historical/historical_disposition.csv) assigns a reason to every annual notice and identifies the winner for each available legacy key. Of the 43 suppressed notices, **22 have a different report period from the retained notice** and 21 share its period. This explains why the historic exclusions cannot be inferred by counting duplicate firm-period keys. The corrected event review starts from all 7,460 candidates.

All 7,393 retained rows match both `clean_data.csv` (102 fields) and `data_for_professor.csv` (151 fields) on firm-year and the six source fields for notice date, period, narrative, annual filing date, annual form and reported delay. The joins are checked one-to-one. This validates file lineage only. In this historical sample 4,818 financial period dates are later than the notice. Zero observed SIC values fall in 6000–6999 and 33 are missing. A prior exclusion of financial firms cannot be established from the remaining file alone.

[Membership flags](../output/historical/historical_samples.csv) show where later denominators diverge.

| Historical use | Rows | Firms | Required fields |
|---|---:|---:|---|
| Script 10 and incremental ML | 7,231 | 2,485 | Positive assets for log assets, ROA1, leverage2at, tobQ, firm_age, big4 |
| Script 07 conventional main regression | 7,198 | 2,474 | Six controls plus nonmissing remapped numeric ff12 |
| Candidate manuscript baseline | 7,199 | 2,477 | rd2at, tobQ, leverage2at, Cash2at, capx2at, ROA1, LNTA, big4, firm_age and delay |

The last two samples differ on **65 membership decisions** despite a difference of one in their counts. The manuscript candidate uses the original industry labels.

## Original execution map

`00_setup.py` provisions dependencies and external resources, including spaCy and a dictionary download. `00_run_all.py` performs preflight checks and runs 01 through 11 including 09b. It omits 03b and 12–14. Its apparent sequence breaks at 03. The archived backups carry the same missing-generation problem.

| Original script | Inputs, operations and output | Evidence or remaining problem |
|---|---|---|
| 01_data_prep | Raw merged file → clean data, delay transforms and sample restrictions | Membership and source fields reproduced above |
| 02_text_preprocessing | Clean data → lowercase text, HTML and URL removal, punctuation processing and regular-expression counts → 113-column text features | All 11 fields agree across 7,393 keys in [text/comparison.csv](../output/historical/text/comparison.csv) |
| 03_trust_components | Contains scoring logic labeled as step 04 and reads the 136-column `data_03_components.csv` it would need to build | The initial component generator is missing. Alternate 40/40/10/10 code still relies on existing subcomponents |
| 03b_transparency_rebuild | Expects absent `data_with_trust_components.csv` and changes four transparency fields | Replacement tested against saved components. Differences across reason, party, date and history are 2,666, 794, 4,938 and 163 respectively. Aggregate differences total 6,369 |
| 04_trust_score | Components → numeric coercion, normalization, aggregation, PCA → processed score file | See formula evidence below. Numeric coercion destroys remaining dates and narrative |
| 05_delay_severity | Updates the same scored file, ultimately 160 columns | Circular severity is exactly recoverable and rejected for inference |
| 06_descriptives | Stored scores → summaries, correlations, industry and yearly means, plots | Both versions of the summary and correlation tables were checked |
| 07_panel_regressions | Stored scores and selected controls → main, alternative, firm, time, component and subgroup estimates | Reproduced selected coefficients, standard errors, fit and sample counts. A separate matched sample input is absent |
| 08_event_study | Supplied CAR columns → mean tests, tertiles and six regressions | Aggregate replay only. Daily return construction unavailable |
| 09_consistency_check | Median splits and mean scores in delay groups at most 5 and above 30 days | Reproduces descriptive classification, with no independent validation of honesty |
| 09b_placebo_heterogeneity | Stored scores → permutations, leads, reverse regressions, thresholds, interactions and subgroup comparisons | Reproduced the 1,000 pooled permutations and selected estimates |
| 10_ml_validation | Components plus controls → incremental models, PCA, random and time splits, performance and explanation tables | Fixed branches recovered. Tuned tree branches and SHAP values remain partial |
| 11_create_tables | Reorganizes prior outputs under `TABLE_*` names and regenerates selected summaries | Twelve byte-identical aliases, numbering skips 9. Event export carries a REAL tag that does not establish data provenance. Variable definitions conflict with saved calculations |
| 12_company_wise_analysis | Expects `data_with_trust_components.csv` | Required input absent. `add_new_variables.py` and `diagnose_sample.py` reference absent `data_with_severity.csv` |
| 13_incremental_ml_comparison | Baseline and augmented models on the same random test rows | Separate [ML replay](../output/historical/ml/auc_comparison.csv) below |
| 14_review_nt10k_timeliness | Raw source plus historical clean keys → separate review of counts over the prior three reporting years | All 7,393 results agree including one unresolved case. The review changes 4,594 values and is still provisional |

Script 14 uses first notices per firm and report period, requires the notice to precede the current notice, and restricts prior events to underlying ordinary 10-K reports. It omits historical form variants. [Review comparison](../output/historical/historical_review14.csv) retains both values. Separate snapshots in `data/timeliness_review` and `output/correction_review` include alternate windows, candidate issuer mappings and review queues. Their presence cannot establish complete prior history or verified issuer identity.

## What the variables actually encode

[Formula tests](../output/historical/formula_checks.csv) compare matched rows at absolute tolerance 1e-9, including explicit failed hypotheses. [Field survival](../output/historical/non_missing_by_version.csv) shows that period, actual date, financial period and statutory deadline are already empty in the components file. Scoring also leaves zero populated notice dates and narratives. The professor extract restores these fields. Numeric-only scored files cannot independently establish event chronology.

- **Reported delay.** The saved value equals `DelayDays`. Script 01 preserves the supplied `delay_dum`, equal here to positive delay on every row, with 7,115 positives. The historical log uses `log1p(max(0, DelayDays))`. A separate version clips at the full-sample 1st and 99th percentiles. The classification targets use strict inequalities above the historical median of 15 days and above 30 days. `exceed_ext` is exactly the indicator above the historical 75th percentile of **21 days**. It differs from a simple above-15 indicator in 1,746 historical rows and 1,693 manuscript rows. Neither constructs an issuer-specific legal deadline. The manuscript top-quartile outcome includes ties at 21 days.
- **Timeliness.** All rows agree with `prior_nt = clip(nt_count - 1, 0, 3)` and `TIMELINESS = 1 - prior_nt / 3`. The first-filer flag uses `nt_count == 1`. This identity establishes dependence on an inherited count. It cannot establish which earlier disclosures were observable.
- **Transparency.** The stored value equals `TRANSP_DATE` on every row. Averaging the four stored fields agrees on only 1,428 rows. The distinct script 03b candidate above also changes the underlying fields.
- **Integrity.** The checkbox subcomponent equals the percentile rank of `PART2_B_CHECK`. Both the complexity field and the length subcomponent equal one minus the percentile rank of word count. Weighting the stored checkbox, length, LM and accountability terms 55%, 25%, 10% and 10% directly matches zero rows. Ranking that weighted sum agrees on 7,365 rows. The missing generator prevents an exact recovery. Appendix A, the methods text and `TABLE_17_Variable_Definitions` give inconsistent descriptions involving sentiment, weighting and specificity.
- **Credibility and consistency.** A candidate certainty measure of one minus the share of ASCII word tokens with positive LM uncertainty entries matches zero values directly and two after ranking. The original tokenization, adjustment, reference history and TF-IDF fitting corpus are unresolved. Certainty, word count, favorable news and repeated language each have distinct interpretations.
- **Aggregation.** Min-max scale each of CREDIBILITY, TIMELINESS and INTEGRITY over the historical sample. Take the available-component mean and min-max scale again. This reproduces all 7,393 equal-weighted scores and the alias. The simple unscaled mean matches none. Adding CONSISTENCY_TFIDF reproduces the four-component alternative. The first standardized principal component also reproduces the saved PCA series after selecting its sign using delay and rescaling. These calculations require stored inputs and use information from the full sample.
- **Circular severity.** The stored index equals 0.4 times normalized delay after clipping to 0–365 days, plus 0.4 times inverse Trust and 0.2 times inverse credibility, each inverse defined as one minus the value. Regressing it on Trust mechanically couples predictor and outcome. Only the historical formula test computes it.

## Estimates and prediction

[Table checks](../output/historical/table_cell_checks.csv) record the one-based data row excluding the CSV header, field, archived value, replay value and precision. [Summary by file](../output/historical/table_check_summary.csv) gives denominators. Checks cover selected numeric entries. Agreement excludes untested hyperparameters, textual labels, stars, plotting choices and separate manuscript comparisons.

**Regressions.** Script 07 clips selected financial ratios at full-sample 1% and 99%, uses six controls plus year and numeric industry indicators, and clusters by gvkey. The log-delay Trust coefficient is −1.3124 with SE 0.0888 on 7,198 observations. The benchmark helper silently adds controls to its supposed fixed-effects-only model. The firm specification demeans numeric variables but leaves the year dummies untransformed. The incremental F calculation omits fixed-effect degrees of freedom. Time splits around SOX do not identify a policy effect. The replay preserves these defects for diagnosis.

**Placebos.** All absolute coefficients from the seed-42 pooled shuffle agree within 1e-8 in [historical_permutations.csv](../output/historical/historical_permutations.csv). Residual projection gives the same OLS coefficient without repeatedly fitting the nuisance regressors. The unrestricted shuffle breaks within-firm dependence and the archived zero tail fraction has finite simulation resolution. A separate one-off industry-year shuffle uses seed 123. Future scores, subgroup differences and reverse regressions do not establish causality.

**Stock market.** `car_data.csv` contains 7,393 rows and 100 columns. Legacy firm-year links are checked prior to aggregation. The companion workbook's reported sheet dimensions include 1,048,576 rows, which do not document populated observations. No daily security and benchmark panel, estimation code, reliable announcement clock or independent event-level linking trail was recovered. [CAR summaries](../output/historical/archived_car_summaries.csv) cover the 60 supplied symmetric windows labeled value- or equal-weighted. Script 08 tests value-weighted ±1, ±2, ±5 and ±10 and equal-weighted ±1 and ±5, with value-weighted Trust tertiles. Eight controls and year indicators enter conventional OLS. The value-weighted ±1 mean is −1.999% on 2,075 supplied observations. The regression gives a Trust slope of 0.01517, SE 0.01066 and p around 0.155 on 2,062 observations. Changing coverage, event alignment, dependence and the underlying expected-return calculation require separate review.

**Script 10.** Full-sample clipping and feature screening precede the split. The inputs are four stored dimensions including transparency and six controls. Consistency is omitted owing to missingness. The random median-target split uses seed 42, stratification and 5,784 training and 1,447 test rows. Logistic regression and five-fold L1 logistic regression reproduce test AUCs of 0.6176 and 0.6189. The single-feature branch labels the same L2 model as both logistic and LASSO. Its predictors omit the controls. Fixed logistic, random forest and XGBoost branches reproduce the post-2015 and random above-30-day results. The temporal XGBoost branch reuses the random split class ratio. See [replayed metrics](../output/historical/script10_historical_metrics.csv).

The original 25-step Bayesian tree searches lack recoverable fitted models, complete best settings and locked dependencies. Their full random-split performance and explanations remain unverified. The archived `08_shap_values.csv` reports signed quantities. The XGBoost fallback can report ordinary importance signed by outcome correlation under the same label. Neither signed averages nor negative values should be relabeled as Gini importance.

**Script 13.** The baseline combines the six financial and institutional controls with inherited TIMELINESS. The augmented model adds CREDIBILITY and INTEGRITY. Clipping and scaling use training values. With the same historical 7,231-row random design, logistic, L1 and forest held-out probabilities agree within 1e-8. Their incremental AUCs are −0.002621, −0.001573 and −0.003419 respectively. XGBoost 2.1.4 yields incremental AUC −0.001319 versus archived +0.002195. The original requirement allows multiple versions. The reason for the discrepancy remains unknown. Both intervals span zero, as do the other replayed intervals. Random row splits, row bootstrap resampling, repeat firms, inherited features and source timing limit any interpretation as prospective prediction.

## Manuscript reconciliation

[Candidate checks](../output/historical/manuscript_candidate_checks.csv) use zero-based Word XML table, row and column positions. Multiple Word tables can implement one numbered exhibit. The comparison reports selected numeric entries at printed precision, with a separate star check where p-values are available. The nine-control candidate takes the six saved winsorized financial ratios, LNTA, auditor and age, original industry labels, year effects and firm clusters. A close fit provides evidence about the historical specification. Original estimation logs remain unavailable.

| Manuscript exhibit | Candidate agreement and unresolved discrepancies |
|---|---|
| 1 | 89/90. The maximum Tobin's Q differs at printed precision |
| 2 | 87/88. Trust slopes round to −0.379, −0.388, −0.385 and −1.332. The log model uses 7,199 observations despite a printed 6,968 |
| 3 | 62/63 for logit average marginal effects and related entries. One standard error differs |
| 4 | 88/88 after dropping 2008–2009 and 2020–2021 |
| 5 | 40/40 numerically. The −0.654 timeliness entry carries two stars despite a replay p-value below 1e-53 |
| 6 | 20/21 for aggregate means, sample counts and conventional SEs over seven value-weighted windows. The full-sample median split reproduces 0/21 group entries |
| 7 | 77/154 for nine-control CAR regressions with numeric industry, year indicators and firm clusters |
| 8 | Date and consistency interactions give 6/16 and 4/16 |
| 9 | Auditor gives 16/16. Size above the annual median of LNTA gives 5/16 |
| 10 | First and repeat flags each give 2/16 |
| 11 | A year-2004-onward indicator interacted with Trust gives 2/12 |
| 12 | Negative ROA and below-median Altman score give 6/16 and 0/16 |
| 13–14 | Printed training/test sizes 5,758/1,440 and L1 C of 0.0113 disagree with script 10's 5,784/1,447 and 0.0379. Performance entries resemble archived point metrics despite the denominator conflict |
| 15–16 | Repeated accuracy and AUC entries conflict with the one-feature output. Some signed values described as Gini match archived explanation values, including −0.0040 for forest and −0.3302 for XGBoost |

The manuscript figures also need fresh denominators. [Year counts](../output/historical/manuscript_year.csv) peak at 493 in 2005 and show 404 in 2008, inconsistent with a claimed peak around 1,400 in 2008. [Industry counts](../output/historical/manuscript_industry.csv) give Other 21.53% in the candidate sample. The denominator of the original graphic is uncertain. [Delay bins](../output/historical/manuscript_delay_bin.csv) give 47.87% in bin 2 against 47.75% reported. A validated mapping for the delay-reason chart is missing.

All five archived PNGs were inspected. The score distribution and partially empty validation panels are represented by [historical diagnostics](../output/historical/historical_diagnostics.png) with [quantile means](../output/historical/archived_score_bins.csv) and [deciles](../output/historical/archived_score_deciles.csv). The CAR accumulation, model performance and signed importance plots inherit the aggregate-data, split and explanation limitations above. No pixel-level reproduction is claimed.

The outstanding evidence needed for a full historical reconstruction comprises the source acquisition and filing linkage logs, original component generator, date-effective histories, manuscript-specific samples and interaction definitions, fitted search results and environment, and daily event-study inputs. The corrected work must keep unresolved availability and missing outcomes explicit.
