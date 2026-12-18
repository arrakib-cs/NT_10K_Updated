# Does additional text improve forecasts?

**Exploratory only.** The primary future question remains unanswered. All 2020–24 observations have been inspected. The proxy selects cases with an observed original and uses delay over 15 calendar days after the supplied deadline. New comparisons exclude the cutoff day, use a seven-day training embargo and refit transformations, vocabularies and low-rank projections chronologically. Evaluation uses original prevalence. [Exact schedule and model grid](BENCHMARK_EXTENSION.md).

|Comparison|Notices|ROC AUC or paired change with 95% interval|
|---|---:|---|
|Earlier ridge with word text|511|0.6186|
|Earlier word increment|511|+0.0062 [-0.0209, +0.0338]|
|Earlier word increment, previously unseen firms|153|-0.0255 [-0.0624, +0.0144]|
|New ridge with structured and narrative cues|502|0.6194|
|New ridge with added characters|502|+0.6426 [+0.5873, +0.6905]|
|Paired character increment|502|+0.0232 [-0.0203, +0.0645]|
|Paired word increment on unfamiliar templates|354|+0.0094 [-0.0173, +0.0335]|

On the wider new historical test set the largest observed AUC is 0.6426 for Ridge_chars. The lowest mean log loss is 0.6640 for Ridge_words. This is a descriptive ranking. Selection on this table would bias a new test. Compare within each cohort. Subtracting the new best AUC from the old headline mixes methods and eligibility. Both individual and paired intervals condition on fitted models and resample issuers 1,000 times. Estimates for the top ranked model are subject to selection.

The designated exploratory word contrast on unfamiliar templates changes log loss by -0.0032 [-0.0114, +0.0054]. Negative values favor text. Its Holm-adjusted p-value is 1.000 across 56 paired log-loss tests. In the earlier unfamiliar-template window the corresponding estimate was +0.0145 [-0.0089, +0.0393]. The results remain compatible with gains and losses.

## All extension fits on unfamiliar templates

| model            |        n |   roc_auc |   average_precision |   log_loss |   brier |   balanced_accuracy |
|:-----------------|---------:|----------:|--------------------:|-----------:|--------:|--------------------:|
| Ridge_history    | 354.0000 |    0.5262 |              0.5087 |     0.6921 |  0.2494 |              0.5285 |
| Ridge_structured | 354.0000 |    0.6185 |              0.5842 |     0.6687 |  0.2382 |              0.5706 |
| Ridge_clean      | 354.0000 |    0.6191 |              0.5841 |     0.6679 |  0.2379 |              0.5642 |
| Ridge_words      | 354.0000 |    0.6285 |              0.5870 |     0.6647 |  0.2364 |              0.5786 |
| Ridge_chars      | 354.0000 |    0.6501 |              0.6027 |     0.6649 |  0.2355 |              0.5795 |
| Ridge_topics     | 354.0000 |    0.6026 |              0.5724 |     0.6724 |  0.2399 |              0.5511 |
| Ridge_rolling    | 354.0000 |    0.5370 |              0.4836 |     0.7131 |  0.2585 |              0.5176 |
| Chars_only       | 354.0000 |    0.6031 |              0.5819 |     0.6777 |  0.2418 |              0.5668 |
| ExtraTrees       | 354.0000 |    0.5776 |              0.5531 |     0.6803 |  0.2436 |              0.5383 |
| Histogram        | 354.0000 |    0.5674 |              0.5323 |     0.6902 |  0.2484 |              0.5367 |
| Unpenalized      | 354.0000 |    0.6205 |              0.5850 |     0.6682 |  0.2379 |              0.5612 |
| Prior            | 354.0000 |    0.5000 |              0.4633 |     0.6908 |  0.2488 |              0.5000 |
| Stack            | 354.0000 |    0.6092 |              0.5808 |     0.6739 |  0.2405 |              0.5795 |
| Average          | 354.0000 |    0.6335 |              0.5909 |     0.6643 |  0.2360 |              0.5874 |

The earlier benchmark includes L1, L2, elastic net, spline logistic, random forest, XGBoost and text models. The extension adds character n-grams, latent semantic projections, extra trees, histogram boosting, unpenalized logistic regression, rolling history and two ensembles. [All periods](../output/audit/extension/metrics.csv), [calibration](../output/audit/extension/calibration.png), [intervals](../output/audit/extension/intervals.csv), [original model suite](../output/tables/benchmarks/metrics.csv) and [paired contrasts](../output/audit/extension/paired.csv) include unfavorable outcomes.

LightGBM and CatBoost were outside the locked environment. Adding more estimators to a proxy would not address selection. No contextual model with demonstrated time-safe weights, permissible text handling and validated extractions was available. No neural or fine-tuned model is claimed. Financial-only, validated-component and confirmatory comparisons remain blocked. The [P2 proposal](../config/extension.json) records the new unconditional, history, financial, notice, validated-component, text and ensemble sequence. It supersedes P1 layer names for future use. The primary comparison holds the learner fixed.

*Evaluation 20261218T045102954265Z · [Dashboard](../output/final/dashboard.html) · [Audit](FINAL_RESEARCH_AUDIT.md)*
