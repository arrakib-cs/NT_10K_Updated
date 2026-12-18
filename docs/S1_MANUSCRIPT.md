# When firms fail to file on time

## Is there information in an annual delay notice beyond filing history and the form?

**Historical research manuscript · S1 · Exploratory evidence only**

### Abstract

We examine 7,460 NT 10-K candidates and a separate probability sample of 385 SEC notices. In 406 previously studied notices, adding the equal-weight score to reporting history, structured cues, character features and the supplied Part II field changes log loss by +0.00037 [-0.00130, +0.00202] and ROC-AUC by -0.00139 [-0.00552, +0.00280]. Neither comparison establishes incremental information. A pooled association reverses within firms. Historical performance enters later scores, which complicates interpretation. The filing sample demonstrates why the supplied delay screen cannot be interpreted as an adjudicated violation.

### 1. Design and contribution

Conditional on a notice, a testable filing plan could reduce uncertainty about resolution. Conversely, a severe problem can generate more detail and longer delays. Prior reporting outcomes may explain most apparent forecast value. We separate these mechanisms in nested comparisons. The proposed contribution is the joint measurement of verifiable language, history and subsequent fulfillment, conditional on having filed an annual notice. See the [literature comparison and methods](S1_METHODS.md). The historical observations cannot confirm this proposition.

**TS_PRIMARY = MinMax((Credibility_normalized + Timeliness_normalized + Integrity_normalized) / 3).** M0 omits the score. M1 includes CTI, M2 CI, M3 TI, M4 CT, M5 C, M6 T and M7 I. Minima and maxima in predictive exercises are fitted on complete training rows and clipped out of sample. Retrospective estimates use common-sample scaling. We retain [the original definitions](TRUST_SCORE_METHODOLOGY.md) and the archived alternatives. A composite addition also reweights existing items. It does not isolate a component's causal effect.

### 2. Source reconstruction and outcome risk

All 847 requested submissions were obtained, including two cached documents. One amendment remains quarantined. Of 385 notices, 336 have one candidate original, 44 have none and five have multiple candidates. All notice identity fields match the SEC metadata. Missing acceptance clocks leave 323 fully aligned notices. There are 279 mechanically ordered pairs (72.9% of the frame by inverse-probability weighting). Four noncensus strata have a single draw. The conventional stratified variance is unidentified for those strata. No cases were replaced. The 116 amendments affect 96 notice chains. Two annual amendments precede the apparent original and two comparable amended notices changed extracted text.

**Table 1. Schedule sensitivity, ordinary rules with eligibility assumed**

| category    |   calendars |   notice_by |   screens |    after |   cover_matches |
|:------------|------------:|------------:|----------:|---------:|----------------:|
| accelerated |         385 |         126 |       279 | 245.0000 |              12 |
| large       |         385 |         113 |       279 | 254.0000 |               6 |
| regular     |         385 |         380 |       279 |  92.0000 |              32 |

The after column counts candidate originals later than the hypothetical conditional end. The classification changes across schedules for 162 of 279 pairs. Only 50 pairs yield a marked category candidate. These are stress tests. No historical legal deadline is certified. Of 44 source leads in the local sample, 36 have comparable dates, all agreeing. Only nine of ten readable Part II field comparisons agree, with 34 unresolved. Selection into verifiability can be substantial. The 50 older filing pairs and 98 other notices still require independent decisions.

**Table 2. Annual support visible before each sampled notice**

| window   |   origins |   n |   mean_no_notice |   reviewed |
|:---------|----------:|----:|-----------------:|-----------:|
| 1        |       379 | 249 |           0.2912 |          0 |
| 3        |       379 | 337 |           0.5217 |          0 |
| 5        |       379 | 339 |           0.5674 |          0 |
| all      |       379 | 341 |           0.6082 |          0 |
| decay    |       379 | 341 |           0.5742 |          0 |

Here n is the number with a usable observed filing in that window. Absence of a notice in observed history cannot establish legal timeliness. Six origins lack usable timing, 38 have no observed history and 41 have a gap. In the full frame, 3,653 first-observed and 4,471 gap flags require caution. The historical NT-only proxy T uses matured prior supplied delays within 15 days. On the same 2,253 supported rows its means for one, three, five, decay and all history are 0.4882, 0.4830, 0.4918, 0.4928 and 0.4985. No prior score is imputed.

### 3. Measurement evidence

Among 7,436 readable narratives, C has three levels and I four. Floor shares are 56.4% and 65.0%, with 17.4% and 1.0% at the ceiling. Their rank correlation is 0.001. C and I correlate 0.330 and 0.388 with log length. I correlates 0.321 with the separate severity screen and 0.407 with the detail screen. C correlates 0.817 with a second plan dictionary. Shared words can explain convergence. The parsers disagree on 614 plan flags. These disagreements are review targets, with no known error direction. None of these associations validates the constructs.

**Table 3. Candidate management dates against supplied filing dates**

| horizon_type   |   targets |   comparable |   by_target |
|:---------------|----------:|-------------:|------------:|
| conditional    |         3 |            3 |      2.0000 |
| explicit       |         1 |            1 |      0.0000 |
| forecast       |       475 |          475 |    347.0000 |

By-target means on or before a unique absolute horizon. The few explicit cases cannot support an estimate of voluntary commitment reliability. Of 376 extracted SEC narratives, 17 yield a retained forecast date. Twelve link to an ordered pair and nine of those meet the candidate date. Missing pairs stay unresolved. These comparisons are descriptive criterion screens. The blinded pilot has 60 cases, zero returned sheets and no adjudication. Its 6,714 reserved notices span 2,027 independent assignment groups. The exact precision and power scenario requires 287 readable observations per class. At 20% prevalence that implies 1588 groups under the planning assumptions. No human agreement statistic exists.

**Table 4. Public financial evidence by end-of-period asset amount**

| assets_band    |    n |   over10 |   over1000 |    median |   prior_year |   value_revision |
|:---------------|-----:|---------:|-----------:|----------:|-------------:|-----------------:|
| up to USD 1000 |  414 |      410 |        142 | -270.2896 |          339 |                3 |
| USD 1000 to 1m | 3832 |     1456 |         36 |   -5.2959 |         3355 |               49 |
| above USD 1m   | 5361 |       42 |          0 |   -0.1543 |         4860 |              121 |

Ratios are net income divided by positive assets from the same release. The exceedances use absolute ratios. Of 178 beyond 1,000, 142 have denominators of at most USD 1,000. Among 9,607 ratios, 1053 fall outside the period-end gap diagnostic. 173 use a differing value relative to the original tag record. Small denominators matter, and mis-scaling or restatement cannot be excluded. Only three records in the broad financial screen have all five controls and zero are in S1. No verified financial benchmark can yet be estimated.

### 4. The reversal and conditional mean of delay

The supplied binary proxy is delay greater than 15 days. The common repeated-firm sample has 3,154 observations in 792 firms. Pooled and within estimates are -0.2351 and +0.5436. In the pooled residual decomposition, between-firm variation accounts for 65.8% of the sum of squares, contributing −0.4131 to the slope versus +0.1781 within. Re-estimating nuisance effects within firms gives a different slope from mere centering of pooled residuals. In the hybrid model the between coefficient is −0.6169. T contributes −0.2519 pooled and +0.4935 within. Freezing T attenuates the within estimate to +0.0689 with a 95% interval of [−0.1537, +0.2915]. Last-outcome adjustment shifts the transition slope from −0.2344 to −0.0403. First differencing gives +0.8434. These contradictory diagnostics are compatible with feedback from today's outcome into later covariates. They cannot establish its causal share. Short panels and endogenous histories undermine strict exogeneity. No defensible excluded instruments justify a dynamic GMM claim.

![Directional sensitivity](../output/study/figures/reversal.svg)

Length and severity controls leave the reversal in place. The expanded diagnostic adds plan, accountable work and detail flags, which overlap score inputs. Their inclusion changes the estimand. The main historical controls include year and industry indicators and six supplied lag ranks with unverified vintages. All 3,672 complete records among 7,184 eligible nonnegative delays are repeat filers. This selection rules out generalizing the estimates to first observations.

**Table 5. PPML slopes for supplied nonnegative delay days**

| model   |    n |   firms |   estimate |   lower |   upper |   holm |
|:--------|-----:|--------:|-----------:|--------:|--------:|-------:|
| M1      | 3672 |    1310 |    -0.7982 | -1.3527 | -0.2436 | 0.0338 |
| M2      | 3672 |    1310 |    -0.0470 | -0.4616 |  0.3676 | 1.0000 |
| M3      | 3672 |    1310 |    -0.5788 | -1.0900 | -0.0676 | 0.1591 |
| M4      | 3672 |    1310 |    -0.8064 | -1.1842 | -0.4286 | 0.0004 |
| M5      | 3672 |    1310 |    -0.2442 | -0.4823 | -0.0061 | 0.2220 |
| M6      | 3672 |    1310 |    -0.5760 | -0.8460 | -0.3060 | 0.0004 |
| M7      | 3672 |    1310 |     0.6432 |  0.2413 |  1.0450 | 0.0146 |

M0 is the common control-only model, with no score coefficient. The log link includes zeros. Coefficients are log conditional mean changes per score unit. Inference uses firm-clustered CR1 with cluster degrees of freedom. Pearson dispersion for M1 is 176.6. Expanded M1 is -1.0469. Holm adjustment spans 14 score coefficients. Severity, selection, history feedback and measurement error remain threats. These associations do not resolve incremental performance.

### 5. Prediction under common support

The preserved character model scored AUC 0.6426 on 502 previously examined cases. Restricting evaluation to 406 raises its apparent AUC to 0.6631. Restricting training to the common 3,861 at fixed regularization gives 0.6422. Changing history yields 0.6377, removing style 0.6336 and using the revised scaling 0.6321. Adding T and then M1 gives 0.6321 and 0.6316. Changing regularization to 0.03 gives 0.6077. The sequence implicates training support and regularization. Its effects are order-dependent. A single score cannot explain the difference.

**Table 6. Ridge logistic forecasts on identical historical notices, 221 firms**

| model            |   log_loss |   brier |   roc_auc |   pr_auc |   intercept |   slope |   captured_per_100 |
|:-----------------|-----------:|--------:|----------:|---------:|------------:|--------:|-------------------:|
| tuned_M0         |     0.6662 |  0.2364 |    0.6384 |   0.5650 |      0.0507 |  0.8461 |             6.6502 |
| tuned_M1         |     0.6667 |  0.2367 |    0.6365 |   0.5637 |      0.0558 |  0.8424 |             6.6502 |
| tuned_M2         |     0.6663 |  0.2364 |    0.6390 |   0.5686 |      0.0494 |  0.8417 |             6.5517 |
| tuned_M3         |     0.6675 |  0.2370 |    0.6337 |   0.5603 |      0.0538 |  0.8311 |             6.5517 |
| tuned_M4         |     0.6663 |  0.2365 |    0.6386 |   0.5644 |      0.0619 |  0.8496 |             6.5517 |
| tuned_M5         |     0.6672 |  0.2368 |    0.6359 |   0.5624 |      0.0445 |  0.8286 |             6.5517 |
| tuned_M6         |     0.6670 |  0.2368 |    0.6360 |   0.5633 |      0.0598 |  0.8378 |             6.5517 |
| tuned_M7         |     0.6656 |  0.2361 |    0.6401 |   0.5701 |      0.0543 |  0.8545 |             6.5517 |
| tuned_numeric    |     0.6789 |  0.2427 |    0.5946 |   0.5386 |     -0.0135 |  0.7242 |             6.0591 |
| tuned_numeric_M1 |     0.6791 |  0.2428 |    0.5925 |   0.5406 |     -0.0097 |  0.7203 |             6.5517 |
| tuned_context    |     0.6640 |  0.2355 |    0.6410 |   0.5709 |      0.0970 |  0.8731 |             6.7980 |
| form             |     0.6615 |  0.2342 |    0.6472 |   0.5829 |      0.0683 |  0.9075 |             6.8966 |
| form_M1          |     0.6619 |  0.2344 |    0.6458 |   0.5787 |      0.0734 |  0.9026 |             6.7980 |
| form_M1_context  |     0.6647 |  0.2356 |    0.6419 |   0.5742 |      0.0608 |  0.9201 |             7.0443 |

The M-series uses earlier history, structured language, style and character TF-IDF. Numeric omits characters. Form adds the supplied Part II B field to the M0 design. The last row adds unvalidated context and severity. The earlier context row uses the preceding dictionary. Training-only preprocessing and expanding validation beginning in 2010, 2013 and 2016 select among C values 0.03, 0.1, 0.3 and 1 by mean log loss. The supplied label must have matured before fitting. Evaluation covers 2020–2024 and remains exploratory. Calibration regresses the outcome on the forecast logit without recalibration. PR-AUC uses trapezoids. Capture counts proxy positives per 100 at 10% review capacity with fractional ties.

![Paired comparisons](../output/study/figures/paired.svg)

With the form baseline, M1 changes capture by -0.09852 [-0.74557, +0.47965] per 100. Adding context changes log loss by +0.00277 [-0.00473, +0.01033]. The form field alone improves log loss by 0.00469 in this sample, but its Holm-adjusted p-value exceeds 0.5. All 12 component additions appear in the [paired table](../output/study/tables/paired.csv). Intervals resample whole firms 2,000 times with seed 104729, conditional on fitted forecasts. Holm adjustment covers 90 centered bootstrap comparisons. The intervals are pointwise. Model-selection uncertainty and common calendar shocks remain.

### 6. Limits and independent test

Zero cases have signed follow-up suitable for survival analysis, and zero verified clean return windows support CAR inference. No missing report is treated as a permanent failure. No market reaction, mechanism or causal benefit is inferred. Independent readers, historical eligibility and observation evidence, dated financial releases, market inputs and prospective registration remain outstanding. The [frozen design](../phase_next/design.json) compares the same verified baseline with and without M1 on a future cohort. The present null findings stand regardless of subsequent design decisions.

[Audit ledger](S1_AUDIT.csv) · [Supplement](S1_SUPPLEMENT.csv) · [Reproduction and handoff](S1_METHODS.md)
