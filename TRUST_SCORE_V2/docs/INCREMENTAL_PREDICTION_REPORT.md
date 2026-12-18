# Incremental forecasts

Common retrospective support includes 3,135 training observations and 349 evaluation observations in 195 firms. Calibration is intercept and slope of observed proxy on the forecast logit. The full file includes precision, recall and F1. No V3 T specification can be evaluated.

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

**Pointwise paired 95% intervals**

| model         | reference     | metric           |   estimate |      low |    high |    holm |
|:--------------|:--------------|:-----------------|-----------:|---------:|--------:|--------:|
| matched_V2_M1 | matched_V2_M0 | roc_auc          |   -0.00030 | -0.00365 | 0.00334 | 1.00000 |
| matched_V2_M1 | matched_V2_M0 | pr_auc           |    0.00010 | -0.00513 | 0.00600 | 1.00000 |
| matched_V2_M1 | matched_V2_M0 | brier            |    0.00009 | -0.00034 | 0.00050 | 1.00000 |
| matched_V2_M1 | matched_V2_M0 | log_loss         |    0.00018 | -0.00075 | 0.00105 | 1.00000 |
| matched_V2_M1 | matched_V2_M0 | captured_per_100 |    0.25788 | -0.61958 | 0.49087 | 1.00000 |
| matched_V3_M2 | matched_V2_M2 | roc_auc          |    0.00030 | -0.00387 | 0.00440 | 1.00000 |
| matched_V3_M2 | matched_V2_M2 | pr_auc           |    0.00030 | -0.00383 | 0.00467 | 1.00000 |
| matched_V3_M2 | matched_V2_M2 | brier            |   -0.00012 | -0.00074 | 0.00048 | 1.00000 |
| matched_V3_M2 | matched_V2_M2 | log_loss         |   -0.00015 | -0.00148 | 0.00117 | 1.00000 |
| matched_V3_M2 | matched_V2_M2 | captured_per_100 |    0.02865 | -0.27935 | 0.59194 | 1.00000 |

Captured per 100 uses the highest 10% of scores at fractional ties. No credible operational improvement emerges. The pre-correction matched M2 difference was +0.000085 in loss on 355 cases. The corrected screen changes both measurement and selection. Do not choose between versions from their direction. The 406-case V2 form benchmark is separately reproduced. The prior AUC 0.6426 on 502 cases used a different recipe and support.

Legacy learners retain all eight configurations for 12 historical algorithms, including logistic, penalized models, forests and three boosting libraries. Their saved forecast losses were rechecked and capacity estimates added. text_sensitivity.csv includes word and character TF-IDF. These archived baselines have different features. Only the current controlled ridge stack evaluates V3 language, using the development folds in development.csv. Zero complete verified financial records are available for the strict experiment. No generalization to financial controls, survival, human-validated NLP or a fresh cohort is justified.
