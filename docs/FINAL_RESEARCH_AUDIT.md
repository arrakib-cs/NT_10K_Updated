# When firms fail to file on time

**The primary three-component score gives no clear incremental forecast improvement.** TS_PRIMARY = MinMax((CREDIBILITY + TIMELINESS + INTEGRITY) / 3), using normalized components. After controlling for T explicitly, the exploratory change in log loss was -0.00010 [-0.00052, +0.00032]. The 95% interval includes no effect. The pooled association reverses with firm effects. Independent measurement, financial and regulatory evidence is still missing.

[Open the 22 tables and figures](../output/final/exhibits/index.html) · [Primary ablations](TRUST_COMPONENT_ABLATION_REPORT.md) · [SEC follow-up](SEC_VERIFICATION_REPORT.md) · [Financial evidence](FINANCIAL_DATA_AUDIT.md) · [NLP](NLP_BENCHMARK_REPORT.md) · [Robustness](ROBUSTNESS_REPORT.md)

|Measure|Previous rebuild|Current evidence|
|---|---:|---:|
|Software tests passed|237|247|
|SEC originals stored|100|198|
|Documents matching submission metadata|96|191|
|Eligible verified forecast cases|0|0|
|Equal-weight candidate M1 values in this design|0|4,851|
|Independent human validations|0|0|
|Composite and separate learner cells in this design|0|96 + 96 exploratory|
|Earlier character model AUC, same 502 cases|0.6426|0.6426|
|Original scoped issue dispositions|56|56|

The new 406-case comparisons do not supersede the earlier historical estimates. [Three additional findings](PRIMARY_ISSUES.md) concern market-score versions, feedback and sample selection. They remain open. No original disposition is upgraded for running extra models.

## Earlier reconstruction and its baseline


**The rebuild supports an exploratory paper draft and replication audit. It does not yet support a validated Trust score or confirmatory prediction claim.** In the 2020–24 historical comparison, adding word features to the baseline cues on 354 notices with unfamiliar templates changed mean log loss by -0.0032 [-0.0114, +0.0054]. The interval includes no change. The [dashboard](../output/final/dashboard.html) separates coverage, model results and independent verification.

|Research stage|Before this revision|Current evidence|
|---|---|---|
|1. Baseline|147 tests in last master log, 211 in existing tree, 10 changed result hashes|247 passed. Source, code and output hashes rechecked.|
|2. Filing database|41,073 local index keys, stale status recorded no quarters. One complete notice file.|100 study and 28 supporting quarters. 50 pilot pairs retrieved, 43 pass automated screening and 0 adjudicated originals.|
|3. Prior information|Supplied financial dates and unreviewed bulk matches|11,043 public candidate matches, 0 reviewed. Indexed histories at three windows.|
|4. Measurement|Rule hits and 60 blinded pilot records|103,931 source offsets, 6 weighting checks and an independent validation design. No human validation.|
|5. Benchmarks|Ridge with text 0.6186 AUC on 511 cases|Exact benchmark reproduced. Verified B0–B6 comparison withheld.|
|6. Incremental tests|Exact-text sensitivity|14 models with cutoff removal, temporal embargo, near-template and ensemble checks. Peak 0.6426 AUC on 502 cases after excluding nine boundary cases.|
|7. Other analyses|23 proxy specifications and archive-only returns|Additional partial fit and negative-control checks. Survival and daily event studies remain blocked.|
|8. Reproduction|Output drift after manual stages|257 model-period checks and 125 independent regression checks.|
|9. Scientific audit|6 narrow corrections verified|9 narrow fixes verified. All 56 dispositions, evidence requirements and residual threats retained.|

The review upgrades issues 35, 37 and 39 for comparable IDs within cohorts, separation of Gini and signed permutation effects, and distinct penalized fits. The mean absolute L1 versus L2 probability difference on the common HSN records was 0.05493. Other unresolved aspects of selection, vintage risk and causal interpretation stay open. [Full register](RESEARCH_AUDIT_TRACKER.csv). Historical claims in it refer to the frozen archive review and are separate from the current run.

|Disposition|Count|
|---|---:|
|PARTIALLY_RESOLVED|25|
|BLOCKED_DATA_REQUIRED|13|
|FIXED_AND_VERIFIED|9|
|BLOCKED_HUMAN_VALIDATION|7|
|BLOCKED_RESEARCH_DECISION|2|

## Research decision

Use failure to meet the verified applicable filing cutoff as the proposed primary outcome. It is observable in principle for a continuously followed unresolved case even when an eventual filing is absent, and it makes Part II and prior failures meaningful controls. Include the conditional extension only with supporting evidence. Require the deadline to be ahead at public notice dissemination. Separate elapsed time, exact voluntary commitment failure and competing exits. Never treat failed eligibility, censored status or uncertain dates as a verified positive or negative. No confirmed outcome was inferred from the historical proxy.

The primary future estimand is the paired difference in mean log loss, P2 B4 minus B3, on identical eligible notices. Historical explanations may reveal capacity or unobserved severity. Association tests do not distinguish those channels. The competing hypotheses, maturity cutoffs, learner, tuning and secondary family are documented in [P2](../config/extension.json). The proposal is locally versioned. Independent time-stamping, measurement validation and a genuinely untouched evaluation window remain essential.

[Sample verification](VERIFIED_SAMPLE_REPORT.md) · [Measurement](TRUST_SCORE_METHODOLOGY.md) · [Validation](TRUST_SCORE_VALIDATION_REPORT.md) · [Forecasts](ML_BENCHMARK_REPORT.md) · [Econometrics](ECONOMETRIC_RESULTS_REPORT.md) · [Robustness](ROBUSTNESS_AND_ABLATION_REPORT.md) · [Literature](LITERATURE_AND_NOVELTY_REPORT.md) · [Reproduction](REPRODUCIBILITY_REPORT.md) · [Blockers](REMAINING_BLOCKERS.md) · [Readiness](JOURNAL_READINESS_REPORT.md)

*Evaluation 20261218T053714602874Z · [Dashboard](../output/final/dashboard.html) · [Audit](FINAL_RESEARCH_AUDIT.md)*
