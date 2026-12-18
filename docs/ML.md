# Predicting longer filing delays after NT 10-K notices

**Version note.** Historical specification. For current exploratory text comparisons see BENCHMARK_EXTENSION.md. P2 is a proposal requiring independent registration. The historical cohort is fully exploratory.

The question for the current data is whether the text helps rank longer delays among notices with a plausible, observed annual filing. The outcome is **more than 15 calendar days after the supplied deadline**. Legal breach, eligibility for relief, commitment fulfillment and the probability that a firm files a notice in the first place are different questions. These analyses are exploratory. The rules and model grid were fixed for the reconstruction, with no external preregistration. The raw source and original research already contained outcomes. Selection uses validation scores only.

## Two independent workflows

**Historical check.** The phase 00 script reimplements the original script 13 experiment using archived data_for_professor.csv. Numeric complete cases must have a positive asset value for log assets and observed identifiers, outcome and both feature sets. The original firm-year uniqueness assertion is a replication check only. The code fits balanced logistic regression, L1 logistic regression, random forest and XGBoost under the original random stratified 80/20 split, five shuffled folds, fold-specific 1st/99th percentile clipping and logistic standardization. It compares firm controls plus TIMELINESS to the same features with CREDIBILITY and INTEGRITY. Historical outputs use seed 42 and the original 1,000 paired row draws. These choices cannot establish historical forecast performance. Financial vintages, same-year timeliness, archived labels, possible future information and correlated firm histories remain concerns.

[Historical discrepancies](../output/historical/ml/differences_from_archive.csv) compare recomputed and archived results. The pilot replicated 7,231 complete rows, 5,784 for training and 1,447 for testing. Six probability vectors for the logistic and forest models agreed within 1e−8. XGBoost 2.1.4 produced an AUC change of −0.00132 versus the stored +0.00219. Both corresponding historical intervals include zero. The old dependency file gives a lower bound for XGBoost, with no exact runtime snapshot. The reason for this discrepancy remains unresolved. Only script 13 is directly replicated here. See [the source audit](ORIGINAL_PIPELINE_AUDIT.md) for the status of other archived analyses.

**New exploratory prediction.** The phase 14 script reads only eligible rows of the frozen event dataset, selecting the approved columns by name. Records remain linked through source_record_id. No historical model, archived target or composite Trust enters. The deadline and matching assumptions, availability of outcomes, coverage of prior notices, use of recorded firm identifiers and visibility of the text at notice time all affect interpretation. Restriction to ultimately observed, matchable filings can introduce selection bias. A live prediction exercise would also need unresolved filings, reliable timestamps and an independently verified data cutoff.

## Inputs and comparisons

|Label|Information available to the estimator|
|---|---|
|Prior|Constant proportion of positives in the training set. The classifier ignores its input column.|
|H|Six measures of observed history. Prior notice and observed-outcome counts, prior mean and last available delay, observed history length and repeat status.|
|HS|H plus five filing-expectation flags, seven nonexclusive reason flags and an indicator for all textual attributes unavailable.|
|HSN|HS plus word count, words per sentence, long-word share, quantitative detail, date, organization, milestone and boilerplate counts.|
|HF and HT|Matched-size logistic checks. Each adds the unavailable-text indicator and five attributes to H. HF uses filing-expectation flags. HT uses word count, words per sentence, long-word share, detail count and boilerplate count.|

The matched-size comparison varies the content at fixed input dimensionality. Effective model complexity, measurement error and feature correlations may still differ. The HS comparison also includes the signal from availability itself. Narrative attributes come from deterministic rules. They remain candidates for independent annotation. No language model, future dictionary vintage, industry, auditor, fiscal control or internally generated honesty label is used. The training procedure estimates each model separately within each feature set.

|Requested comparison|Evidence still needed|
|---|---|
|B1 versus B0|A validated baseline with timestamped public financial, auditor and institutional information, along with verified labels and historical identity links.|
|B2 versus B1|The preceding inputs plus validation of expectations and reasons.|
|B3 versus B2|A dated, independently adjudicated record of prior promises and fulfillment available before each new notice.|
|B4 versus B3|The preceding inputs plus independent measurement validation of textual attributes.|
|B5 versus B4|Optional future study with a documented model and training cutoff that precludes historical contamination.|

The current H, HS and HSN comparisons answer a narrower question. None establishes improvement over B0–B5.

## Time, selection and model fitting

- The primary test runs from January 2020 to the last eligible notice. Training requires an earlier notice and a recorded outcome date strictly before 2020. No within-test refitting occurs. Histories update at each notice using only previously observed information.
- Expanding training precedes the 2010–12, 2013–15 and 2016–19 validation windows. Training outcomes must predate each window. Validation outcomes must predate the January 2020 selection cutoff. The alternative 2016–19 evaluation selects using the first two windows with labels known before 2016, and evaluates cases resolved before 2020. This window overlaps the main validation period and serves only as a sensitivity check.
- A separate evaluation retains only test firms absent from the final training and tuning sample. These firms can have observed histories. This comparison changes the population and is distinct from an initial notice analysis.
- Each candidate pipeline estimates median imputation and, for logistic models, standardization on the current training fold. An entirely missing training column stays constant at zero during training under the imputer convention. No winsorization, feature selection or class balancing is used here. The logistic models use L2 and L1 penalties respectively. Forests use Gini splits. Boosting minimizes binary logistic loss.
- The selection criterion is mean log loss over validation windows with equal window weights. Ties retain the first configured candidate. See [the grid](../config/ml.json), [seeds](../config/settings.json), [model registry](MODEL_REGISTRY.csv) and [candidate scores](../output/tables/ml/validation.csv). Membership files identify all folds, including earlier-origin tuning, and mark pending cases. The common prediction file keeps one row per held-out notice across classifiers. Fit files include preprocessing.

## Evaluation and uncertainty

Threshold metrics use probability ≥0.5. Precision is recorded as zero for no positive predictions. PR-AUC is the linear trapezoid under the precision–recall curve. The endpoint at recall zero can inflate this integral for tied scores, especially the constant classifier. Prefer average precision for that comparison. Calibration uses occupied probability bins of width 0.1. Check bin counts before interpreting extreme points.

Each bootstrap draw resamples entire test firms with replacement, retaining every observation for each selected firm. All models use the same 1,000 draws within a sample. Tied scores enter together. Single-class draws are omitted and valid counts retained. The reported 2.5th and 97.5th percentiles describe sampling variation conditional on fitted predictions. Differences subtract the reference on matching notices. Smaller losses and larger ranking metrics are favorable. The intervals do not address tuning or refitting variability, common calendar shocks, multiple testing or source selection. These are pointwise summaries across exploratory comparisons.

The [generated report](../output/reports/ml/evaluation.md) links the assessment to a dataset hash. The pilot held out 511 notices from 293 firms with 240 positive proxy outcomes. An additional 18 pre-2020 labels were pending at the training cutoff. Of the test records, 153 belonged to firms absent from training. HS versus H had positive AUC point differences in all four families, with individual intervals excluding zero for the forest and boosting models. The changes from HS to HSN ranged from −0.0069 to +0.0047, and all four intervals included zero. This evidence does not establish a general benefit from extra textual attributes.

## Model diagnostics

For the HSN forest the code saves nonnegative training impurity importance and signed held-out AUC reductions separately. For each of 30 shuffles, a feature's entire imputed firm trajectory is exchanged only among firms with an identical ordered profile of notice years. Singleton profiles stay fixed. The permutation standard deviation measures variation across shuffles. A negative reduction means the shuffled predictions happened to rank better. Correlation among attributes limits attribution.

For the HSN XGBoost model the native exact TreeSHAP contributions and base margin are on the log-odds scale. The pipeline checks that transforming each sum by the logistic function recovers its fitted probability within 1e−5. Per-record contributions and signed and absolute means are saved. These diagnostics describe prediction behavior and cannot identify causal effects.

Tables, paired estimates, metrics, curves, predictions and interpretation diagnostics are under output/tables/ml. The [PNG](../output/figures/ml/heldout_curves.png) and [PDF](../output/figures/ml/heldout_curves.pdf) show the same HSN comparisons. Detailed files and trained artifacts remain local.
