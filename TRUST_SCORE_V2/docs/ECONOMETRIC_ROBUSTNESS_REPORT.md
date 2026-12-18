# Retrospective associations

A fresh least-squares calculation reproduces pooled −0.2351 and within +0.5436 on the same 3,154 observations. The hybrid between estimate is −0.6169. Freezing T reduces the within slope to +0.0689. Using delayed history yields −0.1023 in 2,355 transitions. Conditioning on the prior proxy outcome attenuates the transition M1 slope to −0.0403. The next T update loads −0.3069 on a prior miss. A within transformation can reintroduce mechanical feedback through future firm means. No exclusion restriction or causal effect is established. See dynamic.csv, omissions.csv and reversal_recomputed.csv.

The following models compare the unscaled language means separately with V2 T as a control. Use year and industry indicators, supplied lag ranks and issuer CR1. The within equation absorbs issuer effects and demeans years. Adjustment adds log length, problem severity and template flags. Outcome is supplied delay above 15 days for binary equations and nonnegative supplied days for OLS and PPML. IQR effects are probability changes for LPM, within and average logit shifts, days for OLS and proportional conditional mean change for PPML. Holm covers 20 slopes.

| model   | term   | adjusted   |    n |   firms |   estimate |     lower |    upper |   iqr_change |    holm |
|:--------|:-------|:-----------|-----:|--------:|-----------:|----------:|---------:|-------------:|--------:|
| LPM     | V2_CI  | False      | 3005 |    1166 |    0.01150 |  -0.07619 |  0.09919 |      0.00479 | 1.00000 |
| LPM     | V3_CI  | False      | 3005 |    1166 |    0.24556 |   0.11893 |  0.37218 |      0.04911 | 0.00299 |
| LPM     | V2_CI  | True       | 3005 |    1166 |   -0.01782 |  -0.11200 |  0.07637 |     -0.00742 | 1.00000 |
| LPM     | V3_CI  | True       | 3005 |    1166 |    0.21980 |   0.07689 |  0.36272 |      0.04396 | 0.04687 |
| logit   | V2_CI  | False      | 3005 |    1166 |    0.04795 |  -0.34147 |  0.43737 |      0.00450 | 1.00000 |
| logit   | V3_CI  | False      | 3005 |    1166 |    1.09198 |   0.52036 |  1.66360 |      0.04878 | 0.00355 |
| logit   | V2_CI  | True       | 3005 |    1166 |   -0.08416 |  -0.50564 |  0.33732 |     -0.00786 | 1.00000 |
| logit   | V3_CI  | True       | 3005 |    1166 |    0.97389 |   0.33228 |  1.61549 |      0.04343 | 0.05032 |
| within  | V2_CI  | False      | 2505 |     666 |    0.03243 |  -0.13906 |  0.20391 |      0.01351 | 1.00000 |
| within  | V3_CI  | False      | 2505 |     666 |    0.26328 |   0.01803 |  0.50854 |      0.04607 | 0.49583 |
| within  | V2_CI  | True       | 2505 |     666 |   -0.03813 |  -0.21924 |  0.14298 |     -0.01589 | 1.00000 |
| within  | V3_CI  | True       | 2505 |     666 |    0.13820 |  -0.13752 |  0.41393 |      0.02419 | 1.00000 |
| OLS     | V2_CI  | False      | 3005 |    1166 |   -5.90648 | -23.19695 | 11.38400 |     -2.46103 | 1.00000 |
| OLS     | V3_CI  | False      | 3005 |    1166 |   32.36091 |   4.08048 | 60.64134 |      6.47218 | 0.37424 |
| OLS     | V2_CI  | True       | 3005 |    1166 |  -19.65829 | -38.98532 | -0.33127 |     -8.19096 | 0.60068 |
| OLS     | V3_CI  | True       | 3005 |    1166 |   18.75708 | -15.36689 | 52.88104 |      3.75142 | 1.00000 |
| PPML    | V2_CI  | False      | 3005 |    1166 |   -0.15193 |  -0.62612 |  0.32226 |     -0.06134 | 1.00000 |
| PPML    | V3_CI  | False      | 3005 |    1166 |    0.89975 |   0.15702 |  1.64249 |      0.19716 | 0.28200 |
| PPML    | V2_CI  | True       | 3005 |    1166 |   -0.49187 |  -0.98789 |  0.00416 |     -0.18531 | 0.62338 |
| PPML    | V3_CI  | True       | 3005 |    1166 |    0.50508 |  -0.39242 |  1.40258 |      0.10629 | 1.00000 |

The adjusted candidate LPM is positive, implying about 4.4 percentage points more proxy misses per IQR. Its within estimate is uncertain. This contradicts a simple favorable trust interpretation. More difficult cases may induce more disclosure. The 667 excluded complete-baseline cases have shorter narratives, median 47 versus 67 words. Their proxy rate is 51.4% versus 50.0%. No weighting can establish ignorability. No follow-up or exit is verified. The prior duration risk gate is empty. Kaplan–Meier, repeated-firm Cox, right-censoring bounds and competing-event incidence require documented observation, dated cause and capture through exit. Missing originals cannot be treated as observed failures.
