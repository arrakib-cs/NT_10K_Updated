# Additional prediction benchmarks

These results are **exploratory**. The source outcomes and the 2020–24 evaluation were already examined. No untouched confirmatory observations were available. The script rejects eligible records outside 2000–24. A new evaluation should begin only after the scientific design, eligibility rules, labels, models, transformations, calibration method, estimands, minimum follow-up and evaluation horizon have been locked and independently time-stamped. Use newly accruing verified notices, preserve forecasts before outcomes mature and adjudicate exclusions without access to forecast errors.

Run scripts/15_benchmarks.py after scripts/14_predict.py. Both condition on observed, plausibly matched filings and predict more than 15 calendar days from the supplied deadline. This proxy leaves legal classification, issuer matching and non-filers unresolved. See [the original design](ML.md) for H, HS, HSN and why validated B0–B5, commitment history and contextual language models are unavailable. This extension uses the same three structured feature sets. The text classifier predicts the proxy outcome. It cannot validate reasons, commitments or honesty. Time-to-event forecasts require verified observation windows and censoring.

## Design and audit findings

The common evaluation keeps identical events across estimators. Checks compare the event file digest, source keys, firms, dates, outcomes and training prior against the earlier model outputs. The new chronological experiments use no evaluation labels in optimization. No estimator is selected on 2020–24 performance.

|Cohort|Outer evaluation|Inner tuning windows|Calibration window|
|---|---|---|---|
|earlier|2016–19, resolved before 2020|2007–09 and 2010–12|2013–15|
|main|2020–24, observed outcomes|2007–09, 2010–12 and 2013–15|2016–19|
|pre_cutoff|Main schedule with same-day threshold notices removed throughout|Same as main|Same as main|
|unseen_firm|Main predictions for firms absent from mature training|Reuse main|Reuse main|
|novel_text|Main predictions for nonempty cleaned narratives absent from mature training|Reuse main|Reuse main|

At every origin, training requires earlier notices **and** earlier observed resolutions. Within each outer split the model minimizes mean validation log loss, equally weighting inner windows. Validation labels must be available before the calibration window begins. After choosing hyperparameters, refit through the preceding mature cases, score the calibration block and fit a sigmoid on those margins using L2 logistic regression with C=1. Only labels known before the outer origin enter this calibration. Apply the fixed sigmoid to margins from the final refit through the outer training cutoff. Raw and calibrated probabilities are both reported. A changing score distribution can reduce the transferability of calibration. Inner windows and earlier evaluations overlap across experiments.

Two additional sensitivity tests address weaknesses in proxy evaluation. When notice and cutoff dates coincide, the later-resolution screen mechanically guarantees a positive proxy label. The pre_cutoff analysis refits all added estimators after removing these boundary cases. A separate overlap check isolates new text among test cases because recurring templates can inflate apparent generalization. Exact cleaned text matching cannot identify near-duplicates. Neither restriction resolves selection on eventual filing or inaccurate source records.

## Estimators and feature removal

All imputations, scaling, spline knots, vocabularies and inverse document frequencies are estimated from the training rows in each fit. Missing values receive the training median. Binary cues enter linearly. Other nonconstant nonnegative attributes enter through log(1+x), with training standardization for linear estimators. The additive logistic GAM estimates independent cubic spline terms with four uniform training knots per transformed variable, constant extrapolation, no interactions and a ridge penalty on basis coefficients. Its penalty is coefficient shrinkage, not an estimated curvature penalty.

Elastic uses L1 fraction 0.5 with C in {0.05, 0.5}. GAM and Ridge use C in {0.1, 1}. Ridge denotes L2 logistic regression. The text design uses lowercased, sublinear word unigram and bigram TF-IDF, minimum training document count three and at most 2,500 training terms. Missing or unusable text yields a zero vector. No pretrained embeddings or financial dictionary snapshots enter this design. Vocabulary digests are retained locally.

The full Ridge_HSN model is compared with models refit without history, without the reason flags and without filing-expectation flags. Ridge_HSN_text adds raw lexical information to HSN. Ridge_text uses only lexical information. Hyperparameters are independently selected for each ablation, so paired changes compare attainable predictions under each information set. The registry, membership file and validation traces preserve the actual fits and grids. The original phase 14 models retain their own preprocessing, training and validation plan. Comparisons across those plans cannot isolate the effect of estimator family alone.

## Interpreting the outputs

[Metrics](../output/tables/benchmarks/metrics.csv), [paired differences](../output/tables/benchmarks/paired.csv) and [intervals](../output/tables/benchmarks/intervals.csv) use a common key order, with rank-sum AUC, squared error and true-positive counts checked independently. Each pointwise interval resamples entire test firms 1,000 times with the same draws across models. The intervals condition on fitted models and do not include repeated fitting, common year shocks or multiplicity adjustment. Earlier and yearly estimates assess stability. A high standalone trapezoidal PR area for a constant prediction comes from interpolating the precision-one endpoint. Prefer average precision for comparing tied scores.

[Calibration bins](../output/tables/benchmarks/calibration.csv) have width 0.1. Bias is mean predicted minus observed prevalence. ECE is the count-weighted absolute gap within bins. The joint intercept and slope of an evaluation regression on clipped log odds are diagnostic only and remain undefined for constant forecasts. The suffix _cal identifies the separate pre-origin sigmoid adjustment.

[Review scenarios](../output/tables/benchmarks/utility.csv) measure hypothetical gain per notice as TP/n minus FP/n times t/(1−t), where t ranges from 0.2 to 0.8. Intervals cover the gain and its paired change from reviewing all notices. Reviewing none earns zero. These thresholds illustrate preferences, without assuming a dollar cost, optimal action, investment return or causal impact. [Curves](../output/figures/benchmarks/exploratory.pdf) show the raw full models and the lexical extension. The main curve data cover all estimators. SHAP and signed permutation losses remain separate in phase 14. Event-level membership and predictions are restricted, local outputs.