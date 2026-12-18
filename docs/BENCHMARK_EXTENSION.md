# Temporal benchmarks for text and reporting history

## Scope and estimand

[Stage 16](../scripts/16_extension.py) asks whether the narrative changes forecasts of the supplied delay proxy on notices with unfamiliar wording. Compare `Ridge_words` with `Ridge_clean` on the same `main_novel` records. Read mean log loss together with the paired difference and its uncertainty. A negative difference favors adding words. Compare the wider `main` results to gauge sensitivity to overlap. These exercises are exploratory. They were designed after the 2020–24 period and earlier experiments had been inspected. They offer no test of validated trust, legal compliance or prospective investment value.

The outcome is an observed delay over 15 calendar days from the supplied deadline among source-matched NT 10-K filings. Selection conditions on observed subsequent filings and the [existing eligibility screens](ML.md). Exclude notices on the proxy cutoff in every block, since a strictly later report then mechanically implies a positive proxy outcome. Earlier observed periods remain eligible inputs to the upstream history as they become known. Strict forecasts still require verified identifiers, dates, follow-up, publicly available predictors and independent measurement.

## Temporal separation

|Output period|Validation starts|Stacking block|Evaluation dates|
|---|---|---|---|
|earlier|2007, 2010|2013–15|2016–19, observed by the end of 2019|
|main|2007, 2010, 2013|2016–19|2020–24, previously examined|
|earlier_novel and main_novel|Reuse the corresponding fitted models|Same|Usable texts that pass the earlier-template screen|

Each validation window spans three years. Fit expanding models using observations from 2000 onward with recorded outcome dates strictly before January 1 of the block minus seven days. This embargo is a timing sensitivity. It cannot validate the underlying dates. The rolling variant restricts training notices to the preceding seven calendar years at every origin. Recompute all preprocessing on each respective training sample. Within-block histories update as of each notice. There is no fitting against later observations in the block.

The overlap screen case-folds cleaned text, masks digit runs and forms a set of contiguous word triples. A one- or two-word text contributes its entire token sequence. Compare with all earlier eligible texts before the start of that block, including boundary and immature notices. The Jaccard ratio divides the size of the intersection by the size of the union, counting previously unseen triples in the denominator. The novel subset requires a nonempty representation and a maximum ratio below 0.80. This threshold measures surface reuse. A retained document can still contain legal boilerplate, paraphrases, or company names. Repeated disclosures within an evaluation block remain present because they cannot enter a fit for that block.

For each model select the first minimizer of the equal-weight mean validation log loss. Tuning requires novel validation texts and mature labels strictly before the stacking block with the same embargo. The stack uses only novel out-of-time predictions from its separate development block and labels mature before the outer embargo. Refit the base models for the outer origin, apply the fixed stack, and retain each base result. The earlier outer period also serves as development history in the later procedure. The two evaluations are dependent.

## Inputs and estimators

The [configuration](../config/extension.json) and [source](../src/ml/extension.py) give the exact grids, transformations and order. Use the project seed and limit numerical libraries to a single thread.

|Name|Inputs and estimator|
|---|---|
|Prior|Training fraction above the proxy threshold|
|Ridge_history|Six prior reporting variables from H|
|Ridge_structured|Add text availability, five expectation and seven reason indicators|
|Ridge_clean|Add the eight HSN numerical attributes. “Clean” designates the pre-cutoff baseline with fold-specific preprocessing|
|Ridge_words, Ridge_chars|Add word unigrams and bigrams or within-word character 3–4 grams respectively|
|Chars_only|Character features alone|
|Ridge_topics|Add up to 16 standardized latent semantic coordinates from randomized truncated SVD of training word TF-IDF|
|Ridge_rolling|Ridge_clean in a seven-year rolling window|
|Unpenalized|Unpenalized logistic regression on HSN. Coefficients may be weakly identified if inputs are collinear|
|ExtraTrees|100 extremely randomized trees on HSN, at least eight observations per leaf, depths 4 or 8|
|Histogram|Histogram gradient boosting on HSN, 80 rounds, learning rate 0.06, L2 penalty 1, minimum 25 per leaf and 5 or 11 leaves. Random early stopping disabled|
|Average, Stack|Mean probability or L2 logistic stack on clipped log odds of Ridge_clean, Ridge_words, Ridge_chars, ExtraTrees and Histogram. Stack C is fixed at 1|

Dense columns receive training medians, with the imputer's zero convention for wholly empty columns. Nonbinary columns receive training 1st and 99th percentile clipping and log(1+x). Standardize with training means and scales. Binary inputs retain their two levels before scaling. Candidate ridge C values are 0.1 and 1. Text uses lowercasing, sublinear term frequency, training document frequency of at least four, smoothed IDF, L2 document normalization and at most 3,000 word or 3,500 character features. Unusable text maps to an empty string. Spectral directions are descriptive projections. They have no assigned semantic labels.

[Stage 14](ML.md) and [stage 15](BENCHMARKS.md) provide L1, random forest, XGBoost, elastic net, additive splines, sigmoid calibration, structured family removal, lexical benchmarks, trajectory permutation and SHAP. The fit protocols differ across stages. Compare algorithms directly within a stage. LightGBM and CatBoost are outside the locked binary environment. No supported release of point-in-time controls was assumed. A transformer, pretrained embedding or assistant-generated label would require an approved local artifact, pretraining cutoff review and independent human evaluation before use. The present classifiers predict the proxy and do not assess extraction accuracy.

## Reading the audit

[Summary](../output/audit/extension/summary.json) supplies denominators and input hashes. Use the master manifest to verify current outputs. The run checks the main test IDs, firms, target, notice dates and maturity dates against the earlier pre-cutoff results. Keep record-level tables and small-group diagnostics private.

* **metrics.csv, curves.csv, calibration.csv and calibration.pdf** give threshold-0.5 classification metrics, precision–recall and ROC coordinates, joint calibration intercept and slope, and occupied decile-width probability bins. Constant forecasts have unidentified calibration slopes. Average precision is preferable to interpolated PR area with many ties.
* **intervals.csv and paired.csv** resample entire supplied firms together 1,000 times using identical multiplicities across models within each cohort. Report valid draws and pointwise percentile 95% intervals conditional on fitted predictions. Inference assumes independent firms. Tuning, refitting, common shocks, selection and measurement uncertainty are outside the intervals.
* **tests.csv and calendar.csv** evaluate each paired per-notice loss change with an intercept-only firm-cluster sandwich using G/(G−1) and a t reference on G−1 degrees of freedom. Holm adjusts all planned log-loss contrasts across both periods and both coverage definitions in one family. Nonestimable tests consume a slot and retain missing p-values. Delete-one-year estimates reveal calendar concentration. This diagnostic cannot establish independence across firms in common shocks.
* **utility.csv** gives hypothetical decision curves at cutoffs 0.2 to 0.8. Review earns TP/n − FP/n × t/(1−t). Compare review-all, review-none and joint firm-resampled intervals. No actual costs, issuer response or welfare effects are observed.
* **errors.csv** gives error counts, losses, and AUC by group where rank comparisons have at least 20 cases and both classes. These are descriptive diagnostics. Supplied industry and positive assets split at the training median have unverified timing and units. They enter only after prediction. Year, 2020–21, unseen firms, template reuse, repeat filers and delays above 30 or 90 days diagnose temporal, identification and tail sensitivity. Delay strata use later outcomes and cannot be prediction features.
* **stability.csv** records signed and absolute standardized partial log-odds coefficients by origin and ridge setting. Compare the same candidate across origins. Changing scales and correlations can move coefficients without a change in economic effects. **registry.csv**, **validation.csv** and **stacking.csv** give model settings, term and spectral fingerprints for the fold, tuning losses and meta-coefficients. **membership.csv**, **selection.csv** and **predictions.csv** retain local row-level audit information.

## Future B0–B6 design

The [P2 proposal](../config/extension.json) changes the information sets in the earlier P1 design. B0 is the mature unconditional risk. B1 adds reporting history. B2 adds strictly earlier financial and firm information. B3 adds structured notice information. B4 adds independently validated, deployable disclosure components. B5 adds dated text representations. B6 combines eligible learners using out-of-time development predictions. B4 minus B3 in paired mean log loss tests the incremental contribution after accounting for baseline quality, history and observed notice structure. Keep the proposed outcome and population separate from all current experiments.

The prospective gate remains sealed. Zero admitted records in prospective.csv means no evaluation is authorized under the current evidence. Before accrual, independently verify eligibility, issuer and outcome coverage, public times, relief and applicable deadline, measurement validity, pooling and missingness rules, minimum precision, component ablations and deployable model specifications. Register the exact common IDs rule, training IDs, freeze hashes, comparison family, decision thresholds and prediction timestamps. Choose a later untouched period if that lock is unavailable before the proposed start. Every paired test must preserve the same outcome, origin and eligible set. Evaluate wider availability separately and retain unfavorable and inconclusive comparisons.
