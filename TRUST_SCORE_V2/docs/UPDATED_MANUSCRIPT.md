# Disclosure content and subsequent annual filing delays

**Historical measurement study · version 2.0.1 · exploratory**

## Abstract

Among 7,460 NT 10-K candidates, multi-item content rules produce more score levels but magnify dependence on length and reuse evidence across constructs. In 349 previously studied notices, replacing the benchmark language pair with the candidate changes log loss by −0.00015 (paired 95% interval −0.00148 to +0.00117). We find no clear incremental forecasting benefit. The sample does not identify legal breach, managerial honesty or an effect of disclosure.

## Design

The primary score remains the outer min-max transformation of the equal-weight mean of normalized Credibility, Timeliness and Integrity. Existing V2 uses binary language items and prior proxy history. Proposed V3 uses ten ordinal items and three distinct behavioral rates. We evaluate only estimable subsets. Ordinary annual filings supply historical evidence. A separate SEC probability sample includes 385 notices among 847 documents and overlaps the local frame through 44 leads. No analytical quarterly records are used. See [research basis and normalization](TRUST_SCORE_V2_METHODOLOGY.md).

## Measurement

The 6,109 common texts have lower floor shares for candidate C and I. Credibility loses another 1,327 readable cases because consistency is indeterminate. Both candidates correlate more strongly with length and severity. Their mutual rank correlation of 0.758 falls to 0.577 after removing three identical cues and to 0.319 under a broader overlap sensitivity. Changes to item content prevent a causal decomposition. These results question whether the measures capture separate attributes.

![Floor shares](../figures/floor.svg)

The [contract evidence](COMMITMENT_FULFILLMENT_REPORT.md) identifies no independently verified fulfillment. No three-rate [history](TIMELINESS_VALIDATION_REPORT.md) is estimable. The [pilot](HUMAN_VALIDATION_PROTOCOL.md) awaits independent coding. No verified score distribution exists.

## Associations and prediction

The legacy reversal from −0.2351 pooled to +0.5436 within persists on the identical 3,154 observations. History feedback and omitted problem severity complicate interpretation. In 3,005 complete cases the adjusted candidate language coefficient is positive. See [model definitions and null findings](ECONOMETRIC_ROBUSTNESS_REPORT.md).

**Common-support comparison** · 3,135 training notices, 349 evaluation notices, 195 evaluation firms

| version   | spec   |   roc_auc |   pr_auc |   log_loss |   brier |   cal_intercept |   cal_slope |   captured_per_100 |
|:----------|:-------|----------:|---------:|-----------:|--------:|----------------:|------------:|-------------------:|
| V2        | M0     |   0.63568 |  0.58983 |    0.66728 | 0.23665 |         0.08116 |     0.93859 |            6.59026 |
| V2        | M1     |   0.63538 |  0.58993 |    0.66746 | 0.23675 |         0.08204 |     0.93454 |            6.84814 |
| V2        | M2     |   0.63677 |  0.59027 |    0.66712 | 0.23657 |         0.08248 |     0.94064 |            6.56160 |
| V2        | M3     |   0.63413 |  0.58812 |    0.66792 | 0.23695 |         0.08094 |     0.92574 |            6.84814 |
| V2        | M4     |   0.63558 |  0.58935 |    0.66736 | 0.23670 |         0.08612 |     0.93712 |            6.59026 |
| V2        | M5     |   0.63578 |  0.59028 |    0.66731 | 0.23666 |         0.08132 |     0.93681 |            6.59026 |
| V2        | M6     |   0.63383 |  0.58819 |    0.66780 | 0.23689 |         0.08450 |     0.92605 |            6.59026 |
| V2        | M7     |   0.63690 |  0.59148 |    0.66692 | 0.23648 |         0.08417 |     0.94446 |            6.56160 |
| V3        | M0     |   0.63568 |  0.58983 |    0.66728 | 0.23665 |         0.08116 |     0.93859 |            6.59026 |
| V3        | M2     |   0.63707 |  0.59057 |    0.66698 | 0.23645 |         0.08898 |     0.94768 |            6.59026 |
| V3        | M5     |   0.63638 |  0.59114 |    0.66698 | 0.23648 |         0.08640 |     0.94543 |            6.56160 |
| V3        | M7     |   0.63667 |  0.59060 |    0.66730 | 0.23659 |         0.08643 |     0.94068 |            6.59026 |

![Historical uncertainty](../figures/loss.svg)

The [prediction report](INCREMENTAL_PREDICTION_REPORT.md) details selection, paired uncertainty and calibration. No full version comparison with verified financials is possible. The estimates are not confirmatory. Preserve the existing primary rule. Before any promotion, require independent validation, a reviewed obligation register, dated financial evidence and external registration of the new measurement decisions before future accrual. Leave the original sealed protocol unchanged.
