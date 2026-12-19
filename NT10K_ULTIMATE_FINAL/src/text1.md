@historical|Revisiting the original classifiers|11   /   Historical replication
|Learner|Draft|Base|Augmented
|Logistic|0.618|0.6203|0.6176
|LASSO|0.619|0.6204|0.6188
|Random forest|0.645|0.6471|0.6437
|XGBoost|0.637|0.6400|0.6422
Table 4. ROC area on the saved random test of 1,447 records for above-median delay. The draft column reports the original claims. The two right columns are probability-vector replays. The historical learning sample comprised 7,231 records. Baseline controls and augmentation follow the archived incremental comparison.
The linear classifiers reproduce the draft rounded values in the augmented arm. The two tree values differ from both saved arms. A difference in inputs, fitting settings or saved run could account for that discrepancy. Without an exact model state, none can be identified as the reason.
The previous character-model ROC area of 0.6426 on 502 cases belongs to another cohort and outcome definition. A direct change in AUC across these designs cannot quantify an improvement. The comparison below uses identical contemporary evaluation keys.
@factorial|Which components carry information?|12   /   Matched classification
|Set|Inputs|A AUC|B AUC|A loss
|M0|Base|0.5528|0.5528|0.6069
|M1|C T I|0.5881|0.5885|0.6014
|M2|C I|0.5540|0.5554|0.6071
|M3|T I|0.5648|0.5882|0.6030
|M4|C T|0.6020|0.5880|0.6008
|M5|C|0.5538|0.5538|0.6067
|M6|T|0.5877|0.5877|0.6031
|M7|I|0.5556|0.5556|0.6070
Table 5. Ridge on 222 notices, 133 firms. A uses one normalized index, B separate features. Each row includes the same seven controls. The endpoint is provisional conditional lateness. Smaller log loss is better.
Most of the observed discrimination is available from T alone. In A, adding I to C and T decreases AUC by 0.0139. In B the corresponding change is +0.0005. Pooling changes the contribution of the existing inputs. This design cannot identify a causal effect of Integrity.
@edges|With and without each component|13   /   Paired inference
|Added to|Component|Δ AUC|95% interval
|M2|T|+0.0341|−0.046 to 0.114
|M3|C|+0.0233|−0.014 to 0.062
|M4|I|−0.0139|−0.053 to 0.024
|M0|Full score|+0.0353|−0.044 to 0.115
Table 6. Composite Ridge, 222 common observations. Each row subtracts the comparator from M1. Paired intervals resample the same issuers jointly 4,000 times. All twelve single-component edges for both families are reported in the incremental workbook.
With C and I fixed, replacing T1 with T2 changes ROC area from 0.5451 to 0.5881. The paired difference is +0.0430 (−0.0405 to +0.1252). T alone moves from 0.5449 to 0.5877. The earlier nominal proxy with the same language scores yields 0.5868.
The full intermediate V2 measurement reaches 0.6262. Current minus intermediate AUC is −0.0381 (−0.1087 to +0.0304). This higher observed alternative does not settle the measurement choice. Reporting V2 is the corrected reporting archive.
@strong|Can the score improve a strong baseline?|14   /   Incremental information
|Ridge design|AUC|AP|Loss|Brier
|Basic|0.5528|0.3523|0.6069|0.2082
|Basic + M1|0.5881|0.3887|0.6014|0.2059
|History and text|0.6034|0.3855|0.5991|0.2050
|Plus M1|0.6058|0.3885|0.5997|0.2052
Table 7. Same 222 notices and 66 positives. The last two rows share basic controls, historical information and both text blocks. AP denotes average precision. Loss is mean negative log probability of the observed class.
The strong comparison gives an AUC change of +0.00233 (−0.00688 to +0.01188) and a loss change of +0.00055 (−0.00085 to +0.00199). Both intervals admit small benefits and harm. A word model selected on development loss reaches 0.6013 AUC and 0.5989 loss. There is no basis for choosing the best historical test row.
Adding continuity, disclosure, time since the prior resolved report and history completeness produces loss of 0.60628 before and 0.60695 after M1. The verified financial comparison remains open.
@decision|Screening and calibration|15   /   Decision analysis
|Rule|TN|FP|FN|TP|Recall
|0.500000|156|0|66|0|0.000
|0.286814|117|39|43|23|0.348
At 0.5, composite Ridge M1 classifies all 222 notices as negative. Its 70.27% accuracy simply reflects prevalence. Precision is mathematically undefined with no positive calls. Some archived model summaries use zero by convention. The decision table leaves that quantity blank.
The development rule maximizes sensitivity plus specificity minus one, breaking ties in favor of the higher cutoff. It flags 62 notices and captures 23 of 66 positives. Precision is 37.10%, specificity 75.00% and accuracy 63.06%. Neither cutoff maximizes a specified economic objective.
The calibration regression of observed outcomes on log odds has intercept 0.731 and slope 1.602. The nominal 10% review budget uses fractional allocation at ties. Its implied rate is 36.0 positives per 100 reviewed, versus 29.7 per 100 overall. A real review policy would need explicit costs, timing and staffing assumptions.
!classification_metrics_threshold identifies the rule applied. development_selected_threshold records the development choice even on default rows.
@general|How far do these estimates travel?|16   /   Generalization and precision
Among 222 test notices, 152 come from firms seen in development and 70 are from unseen firms. Twenty-one narratives match exactly and 89 reach character cosine similarity of at least 0.90. Firm-period overlap is zero. In the 133-text novelty subset M1 achieves 0.5547 AUC against 0.5559 for M0.
On 105 notices without usable history, the separate C and I model achieves 0.4756 AUC against 0.5223 for the basic controls. This group has 23 provisional positives. An unknown historical component cannot be treated as a perfect record.
For the basic composite comparison the estimated change in loss is −0.00545 (−0.01492 to +0.00345). Joint issuer refitting with reselection over 2,000 draws gives −0.01614 to +0.00452. The ten primary loss contrasts provide no Holm-adjusted evidence of improvement.
The resampling scheme allows dependence within firms. Common reporting shocks may cross firms. Omitting each evaluation year is a sensitivity check with only five years. Neither that check nor a bootstrap can recreate a fresh evaluation cohort.
@economy|Severity in historical specifications|17   /   Econometric evidence
|Historical specification|N|Slope|Firm SE
|Available lags|6,819|−1.3633|0.0932
|Current controls|7,199|−1.3322|0.0899
|Six and industry|7,198|−1.3126|0.0887
Table 8. OLS slopes per unit of archived three-component score for log(1 + nonnegative delay). Models absorb year and supplied industry categories. The complete-case specification uses the six winsorized ratios plus size, auditor and age.
For the current-control specification, a 0.10 increase in score corresponds to about 0.133 lower log delay. The upper-quartile linear probability slope is −0.379 per full unit. Positive clipped delays give a slope of −45.50 days in 6,924 observations. Restricting to positive observations changes the estimand. It does not correct selection.
The historical association is consistent with H1. Financial fields can be measured after the notice and the archived count may incorporate later behavior. Big Four, size, loss and low-Z interactions are retrospective heterogeneity checks. No industry, auditor or distress split was used to choose a score.
@reversal|Why the within-firm sign differs|18   /   Panel identification
|Common repeat panel|Slope|Interpretation
|Pooled|−0.2862|Across and within
|Within firm|+0.8203|Updating history
|Pooled adjusted|−0.0500|History and text
|Within, frozen T|+0.0461|History fixed
Table 9. Linear probability slopes on the same 1,873 provisional outcomes from 528 firms. Pooled estimates include industry and year terms. Within estimates include firm and year effects. Firm-clustered intervals accompany the coefficient tables.
A failed filing lowers the score available next time. In the observed update pairs, mean updates are −0.229 after failure and +0.061 after success. Demeaning a regressor that incorporates earlier outcomes can correlate it with shocks elsewhere in the panel. The between-firm component is negative (−0.761). Holding historical T fixed gives a within interval of −0.325 to +0.417.
Persistence and selection can therefore generate contradictory signs. Freezing history removes useful variation as well as feedback. It cannot establish the mechanical share of the reversal. Short, irregular spells and weak instrument justification rule out a causal dynamic interpretation.
@placebo|Falsification and influence|19   /   Robustness
A future score should not be read as information available at the earlier origin. It can reflect that very filing’s outcome. The archived future-score placebo and reverse regressions fail their intended checks. The saved PCA specification reports p = 0.5319.
Using the exact next calendar year where the firm-year is unique yields a −0.585 log-delay slope on future archived Trust. A score from two years earlier is also associated with log delay. The corresponding shifted two-year test for the reconstructed score and provisional outcome is imprecise (p = 0.673). Randomizing scores within year or industry-year gives weak associations in the fixed-seed checks.
For the reconstructed score the reverse regression on the archived delay dummy gives −0.111 (p < 0.001). The reverse length regression is imprecise. Neither direction establishes causation. Removing one firm at a time leaves the pooled repeat coefficient between −0.299 and −0.264.
The tests address different threats. Random assignment destroys firm persistence. It cannot repair selection or feedback. We use no SOX instrument, and no significance threshold determines which estimate appears.
@car|Market responses around the notice|20   /   Event study
Supplied value-weighted CAR over days −1 to +1 averages −2.00% for 2,075 notices. Means are −2.45% and −1.81% in the low and high embedded-score terciles. The original controlled regression gives +0.01517 on 2,062 observations (classical p = 0.155). The saved ±5-day estimate is positive (p = 0.0006).
|Common events|Slope|Firm SE|p
|Embedded score|+0.0380|0.0306|0.215
|Processed three|+0.0438|0.0353|0.215
|Reconstructed|−0.0178|0.0342|0.603
Table 10. Same 443 notices, 257 firms. Year controls and decimal short-window CAR. The supplied CAR score and the archived professor score coincide in only one record at 10⁻⁸ tolerance. The two historical versions must remain separate.
All 60 return columns agree across the first 7,393 data rows in the spreadsheet and CSV within tolerance. Agreement cannot reconstruct daily prices. Missing acceptance times, historical security validity, adjustments, benchmark series and confounding news prevent an independent event attribution. H4 remains unresolved.
@conclusion|Implications and next test|21   /   Conclusion
The historical pooled results support a descriptive link between lower disclosure scores and longer delays. They leave open whether a firm becomes less reliable when its own disclosure score falls. The direction reverses on within-firm comparisons, and the prior outcome directly enters future measures.
Replacing counts with eligible success rates clarifies what the historical component measures. It does not establish superior forecasts. H2 remains uncertain. The controlled strong-baseline comparison offers no reliable gain for H3. H4 requires independent event reconstruction. Evidence for an average negative supplied return does not identify a trust premium.
A useful next test would place the index after verified financial, historical and textual controls. Complete independent annotation and filing review first. Then register an accrual window, required precision, prediction times, model states, missing-data rules and joint inference with an independent custodian. Open newly matured outcomes once.
Until that test, the observable construct is disclosure evidence and historical filing reliability. The score does not diagnose honesty. Investors and regulators would need calibrated risk estimates and an explicit decision cost before acting on a screening rule.
@references|Selected references|22   /   Research sources
Bartov, E., and Y. Konchitchki (2017). SEC filings, regulatory deadlines, and capital market consequences. Accounting Horizons. doi.org/10.2308/acch-51887
Cao, J., T. Calderon, A. Chandra and L. Wang (2010). Analyzing late SEC filings for differential impacts of IS and accounting issues. International Journal of Accounting Information Systems. doi.org/10.1016/j.accinf.2010.07.010
Dee, C., W. Hillison and C. Pacini (2010). No news is bad news. Research in Accounting Regulation. doi.org/10.1016/j.racreg.2010.07.007
Impink, J., M. Lubberink, B. van Praag and D. Veenman (2012). Did accelerated filing requirements and SOX Section 404 affect the timeliness of 10-K filings? Review of Accounting Studies. doi.org/10.1007/s11142-011-9172-5
Rogers and Stocken (2005). Credibility of management forecasts. doi.org/10.2308/accr.2005.80.4.1233
Hope, Hu and Lu (2016). The benefits of specific risk-factor disclosures. doi.org/10.1007/s11142-016-9371-1
Ahn (2026). Reading the late-filing notification. Working paper, SSRN 6932478.
!The literature matrix records scope and evidence levels. The data guide links rule and mapping sources. Full-text verification of the Cao delay equation remains pending.
