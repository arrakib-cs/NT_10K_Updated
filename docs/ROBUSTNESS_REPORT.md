# Where the interpretation is fragile

The [full robustness estimates](../output/audit/primary/econ_sensitivity.csv) distinguish weighting, history, alternative thresholds, selection, nonlinearity, heterogeneity and falsification. Keep the primary specification fixed. Among all annual candidates, 2,253 have usable one-year T, 4,157 three-year, 4,494 five-year and 4,869 any earlier history. The recency option keeps those 4,869. Requiring all components yields 4,851. Missing-history flags distinguish first observed cases from unresolved histories. No perfect record is imputed.

The alternative rank, domain and PCA ridge models have AUC 0.5835, 0.5869 and 0.6116. PCA trades off integrity against timeliness in this sample and cannot replace the hypothesized formative construct. The seven-year rolling fit changes AUC by -0.06764 [-0.12563, -0.01107]. That loss of discrimination cautions against assuming stationarity. The overlap-adjusted M1 forecast has 59 true positives, 49 false positives, 171 true negatives and 127 false negatives at 0.5. A threshold suitable for action requires a loss function.

The same model's AUC moves from 0.630 in 2022 to 0.529 in 2024. Only 52 test notices concern issuers absent from eligible pre-2020 observations. On 265 unfamiliar-template notices, AUC is 0.583. The [subgroup file](../output/audit/primary/ml_groups.csv) excludes cells below ten observations or lacking a class. Differences across groups are descriptive and underpowered. Verified size, reporting regime and stress exposures remain unavailable.

**Feedback.** In all 2,277 eligible consecutive pairs the next T incorporates the current outcome arithmetically. Within transformations then combine historical and later T in the firm mean. Strictly prior construction avoids direct use of today's outcome but does not solve dynamic panel bias. The AUC and coefficient evidence should be evaluated separately. See [the paired sensitivity audit](PRIMARY_ECON.md).

[Tables and figures](../output/final/exhibits/index.html) · [Audit](FINAL_RESEARCH_AUDIT.md)
