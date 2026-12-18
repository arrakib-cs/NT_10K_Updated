# How sensitive is the association to the adjustment set?

The primary historical estimand is the adjusted difference in the probability of the supplied delay screen between notices with and without a filing-expectation cue. An expectation cue can include hedging. The comparison is observational and conditions on supplied matches. All results are exploratory. Intervals below are pointwise 95% firm-cluster intervals in percentage points.

|Model|n|Estimate and interval|
|---|---:|---|
|Accounting and audit cues, log length, repeat status, industry and notice year|7,160|-1.63 pp [-4.51, +1.26]|
|Additional problem categories and squared log length|7,160|-0.55 pp [-3.46, +2.36]|
|Firm and year effects|6,212|-1.60 pp [-6.17, +2.98]|
|Previous outcome as timing placebo|4,696|+1.23 pp [-2.48, +4.95]|

The reference estimate corresponds to about 16.3 fewer screen positives per 1,000 otherwise comparable notices. The interval spans both directions. The cue explains 0.0210% of the variation left after removing the other regressors. Its variance inflation factor is 1.36. Adding problem cues reduces the magnitude on identical IDs. Unobserved accounting difficulty and selection into the observed cohort remain plausible explanations.

The temporal placebo associates the current cue with the most recent known prior screen. A current statement cannot change a prior filing. The test may capture persistent firm characteristics or responses to past delays. A wide interval cannot establish absence of confounding. Separate tests compare the current outcome with and without the past screen on identical cases. The diagnostic family uses Holm across five estimates. The original regression family covers 125 contrasts in 23 specifications. Independent recalculation found a maximum coefficient discrepancy of 3.6e-12.

[Full coefficients and inference](../output/tables/12_estimates.csv) · [Additional models](../output/tables/independent/design_diagnostics.csv) · [Independent checks](../output/tables/independent/coefficients.csv) · [Methods](METHODOLOGY.md)

The verified panel does not support deadline regressions, managerial performance, time-to-event estimates or competing-risk incidence. No substitution of unmatched outcomes or universal censoring dates was made. See [survival methods](SURVIVAL.md) and [risk sets](COMPETING_RISKS.md).

*Evaluation 20261218T045102954265Z · [Dashboard](../output/final/dashboard.html) · [Audit](FINAL_RESEARCH_AUDIT.md)*
