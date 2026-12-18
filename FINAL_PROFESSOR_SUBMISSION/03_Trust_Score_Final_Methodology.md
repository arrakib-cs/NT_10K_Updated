# Disclosure Trust | P1, historical research candidate

TS_PRIMARY = MinMax((CREDIBILITY_NORMALIZED + TIMELINESS_NORMALIZED + INTEGRITY_NORMALIZED) / 3)

The professor’s specification remains M1. Each included component receives the same weight. V1 retains archived arithmetic. V2 retains the earlier benchmark. V3 is the ordinal research proposal with reviewed history. Full V3 M1, M3, M4 and M6 remain unavailable. P1 applies the corrected candidate extraction with a clearly provisional historical NT component. No component has independent reader validation.

## Construction

Read the ownership matrix and the ordered rubric in section 14 together. Each binary check contributes one quarter to its item, irrespective of frequency. C averages claim clarity, factual specificity, checkability, internal alignment and conditions. I averages cause, responsibility, response, progress and coverage. An unreadable narrative yields no score. Indeterminate C4 disables C. A zero for readable evidence means no recognized support. A missing score is never replaced with a neutral or perfect value.

T is the share meeting the conditional end among earlier, strictly observed NT outcomes. Same date, current period, unresolved matches and ambiguous duplicates cannot contribute outcomes. An earlier public notice with an unobserved outcome can still count in frequency. T excludes ordinary years. Absence of a prior NT is not evidence of a perfect record. Date and company links remain provisional.

For each component subtract the reference minimum and divide by the reference range. Average included results and repeat the transformation on the mean. A zero reference range stops computation. Descriptive models use their specified estimation population before the repeat restriction. For forecasts fit both sets of bounds within training at each origin, clipping held values to [0,1] at each stage. The 2020 matched bounds are [0.05,0.55], [0,1], [0.05,0.75] and outer [0,0.95238095]. See bounds.csv for exact decimal values. Neither step changes the weights to optimize performance.

M0 has no score. M1 through M7 include CTI, CI, TI, CT, C, T and I respectively. The available population varies by configuration. The paired population requires all three. M0 in predictive comparisons starts from B3. M0 in regressions retains the fixed effects and has no score coefficient.

## Estimation details

B0 uses the training prevalence because no authorized dated financial set cleared review. B1 includes log one plus prior count, known count and average ordinary days, T, prior outcome and a no-history indicator. Missing baseline covariates on wider samples use training medians only. This preprocessing never fills a score. B2 adds affirmative plan, condition and denial. B3 adds month, Part II A/C, Part IV 3, log length, severity, template and sublinear TF-IDF word unigrams/bigrams and word-boundary character 3–4 grams, minimum document frequency three, caps 300 and 650. Vocabulary and IDF are training only.

B4 adds M1. B5 adds raw C, T and I individually. B6 adds predicted filing reliability, one minus B2 risk. Fit earlier years only for each training year, center available predictions and use zero incremental contribution before both classes exist. The test feature comes from the development fit. This alternative repackages B2 information. No verified commitment history enters it.

Matched ablations use fixed logistic ridge C = 0.1. The separate learner grid in forecast.py minimizes unweighted mean log loss across three chronological windows independently for B3 and B4. The local lock fixes folds, primary comparison and uncertainty. It does not constitute external registration of the detailed grid. Temporal splits admit returning firms. These estimates concern historical observations with supplied outcomes. Conditioning on eventual matching precludes a real-time performance claim.

Log loss uses natural logs and probabilities clipped at 10⁻¹² and 1 − 10⁻¹² for reported risks. PR-AUC integrates precision over recall by trapezoids. AP is reported separately. The constant prediction has only two PR endpoints. The resulting trapezoidal area of 0.649 is an interpolation artifact. Use AP of 0.297 for the constant baseline. Classification uses 0.5 and zero for undefined positive precision. Calibration regresses the outcome on the forecast logit where identified. Top-decile allocation splits ties. Paired intervals resample supplied issuer clusters with replacement, holding fitted predictions fixed. Holm adjustment covers all reported paired rows, including aliases. The economic models use issuer-clustered covariance with a finite-sample correction. Reported coefficient intervals are pointwise. Holm is separate for the main regression family, archived returns, and falsification checks.
