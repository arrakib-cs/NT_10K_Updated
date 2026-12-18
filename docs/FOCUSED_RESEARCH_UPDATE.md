# What survives a matched comparison?

**The earlier character model still leads on the shared historical test cases.** Its advantage shrinks when it loses the larger training sample. The stronger penalty used in the newer pipeline also matters. Under the same development protocol, adding the primary score changes AUC by −0.0019 and log loss by +0.00046. Both intervals include zero. These results are exploratory.

[Results at a glance](../output/next/results.html) · [All 56 updated dispositions](RESEARCH_AUDIT_CURRENT.csv) · [Supplementary issues](../output/next/additional_issues.csv) · [Frozen design](../phase_next/design.json)

The primary research measure remains **TS_PRIMARY = MinMax((CREDIBILITY + TIMELINESS + INTEGRITY) / 3)** with each input normalized. M1 always uses equal weights. All eight configurations remain intact. No measurement definition was chosen on filing outcomes. No untouched cohort was opened.

## 1. What the language indicators capture

The original benchmark rules in [primary.py](../src/features/primary.py) operate on the supplied narrative. An absent or unusable narrative leaves both language measures missing. The 24 such records are excluded from these 7,436 language comparisons.

|Benchmark|Exact raw construction|Zero|One|
|---|---|---:|---:|
|CREDIBILITY|Half the sum of a qualifying filing plan and that plan with an eligible horizon|4,195 (56.4%)|1,297 (17.4%)|
|INTEGRITY|One third of the sum of a causal topic, accountability cue and work status cue|4,832 (65.0%)|78 (1.0%)|

A qualifying plan requires filing_expectation with neither filing_negation nor withdrawal, and date status relative_only, unverified_date or no_date_link. Only the first two qualify as horizons. C therefore has three possible values. The accountability cue matches a possessive or definite article with a short role list. Status is the union of outstanding_work, remediation_action and progress. I has four possible values. Repeated evidence and the relationship between the actor and the problem can disappear under this coding.

C and I have Spearman correlation 0.0012. Correlations with log word count are 0.330 and 0.388. Mean I rises from 0.058 in the shortest quartile to 0.295 in the longest. It averages 0.402 for 553 severe-issue hits versus 0.123 otherwise. Including both log length and severity, the severity slope is +0.133 for I and −0.172 for C. A longer explanation creates more chances to trigger a rule. Issue complexity and scope also vary with length. The severe-issue indicator is itself an automated cue. These regressions are descriptive.

[Support and sparsity](../output/next/tables/measurement_support.csv) · [Correlations](../output/next/tables/measurement_correlations.csv) · [Firm-clustered slopes](../output/next/tables/measurement_dependence.csv) · [Length](../output/next/tables/by_length.csv) · [Severity](../output/next/tables/by_severity.csv)

### Contextual candidates and error review

A plan becomes easier to evaluate when an action and date are locally connected. An explanation can identify who acted, which reporting issue was affected and how far the work progressed. The new [extractor](../phase_next/measurement.py) counts 13 cue types in punctuation-delimited passages. Required cues are within 115 characters of the focal cue. It distinguishes conditions, hedges, denials and rule references from a local plan. It separates actor and action, issue and cause, issue and repair, progress and amounts. Private offsets refer to cleaned text. The previous evidence file retains raw-span mappings for benchmark items. These transparent proximity rules can miss long dependencies, split on abbreviations and confuse a denial of ordinary timeliness with an affirmative extension plan.

Candidate C breadth is the fraction of three supported categories, local plan, dated link and interval link. Candidate I breadth covers six pairs, cause–issue, actor–action, action–issue, repair–issue, status–issue and amount–issue. They are exploratory coverage summaries without a presumption of honesty. Text models use the individual log counts. C breadth has 50.2% at zero. I breadth has **73.3% at zero**, worse than the original on this criterion. Retain the original C and I.

There are 450 benchmark horizons without a local explicit date or interval, 682 local horizon candidates without the benchmark horizon, 197 benchmark actors without a nearby action and 190 zero-I notices with a local issue and action. Overlapping screens are disagreement flags. A short phrase may reference the legal window without giving a precise date. Only blinded adjudication can turn a flagged difference into an error rate. See [flags and pilot overlap](../output/next/tables/context_flags.csv) and [held-out comparisons](../output/next/tables/human_comparison.csv).

### Independent human work

Two separate private reader kits are ready in output/next/private. Give each authorized reader only their own ZIP. Each contains the reader-only protocol, examples and offline form for 60 cases × 20 items. Both cover identical blinded IDs. Two cases have unusable narrative evidence. Follow the unknown option when warranted. No forecast, model output, filing outcome or screen accompanies them. Do not give readers this report. The coordinator retains the linkage and disagreement queue.

Lock the two independent CSVs before comparison. Then follow the [human validation protocol](HUMAN_VALIDATION_PROTOCOL.md) to produce the third-reader form. Review the pilot for manual revisions, including missing remediations and who performed each action. Preserve exact spans and disagreement reasons. Freeze revisions before a separate held-out exercise. The eight mappings in human_comparison.csv are related constructs with potentially different scope. A named actor need not perform an action. Evaluate direct matches separately from convergence. The existing precision and power grids guide final sampling. The pilot supplies no validated labels. The 385-candidate SEC review below is a separate sampling exercise.

## 2. Earlier annual behavior

[Source counts](../output/next/tables/filing_history_sources.csv) cover 128,935 ordinary original-form records (10-K, 10KSB, 10-K405 and 10KSB40) and 44,575 NT 10-K records among the relevant issuer histories from 1994 through 2024. Only 41,073 study NT keys and the distinct supplied panel of 7,460 NT notices are origins. No ordinary annual report enters as an analytical observation.

For each origin the later of each earlier record's filing date and raw acceptance date must precede the earlier of the current filing and acceptance dates. Only earlier fiscal periods enter. This conservative date filter excludes same-day observations. It cannot establish historical public dissemination from today's metadata alone. Each origin recomputes duplicates using only then-visible evidence. Multiple originals, multiple notices and reversed sequences remain ambiguous. Unmatched earlier notices remain unresolved. The ordinary history share counts earlier unambiguous annual originals without a matched prior notice, conditional on originals observed. Absence of a matched NT cannot establish timely filing. The supporting history is left-truncated. Missing years, regime changes and unobserved reporting obligations remain possible.

36,597 origins have at least one classified original by notice presence, 32,286 have a prior original without a visible notice, 4,470 have an unresolved prior notice, 4,471 have a period gap over 400 days and 3,653 have no observed prior period at usable origins. These categories overlap. First observations and incomplete history are flagged. Verified timely, reviewed extension breach and other adjudicated states are separate fields with no reviewed coverage. Unavailable reliability remains missing.

For the established T proxy, one-, three-, five-year, recency and all-history coverage are 2,253, 4,157, 4,494, 4,869 and 4,869. On the same 2,253 records average reliability is 0.488, 0.483, 0.492, 0.493 and 0.499. On the broader supporting series, windows use the prior annual evidence date rather than prior notice date. Decay halves every 1,095 days. The two series have different denominators. [Balanced comparison](../output/next/tables/balanced_history.csv) · [All origin windows](../output/next/tables/annual_windows.csv) · [Coverage flags](../output/next/tables/annual_support.csv)

## 3. Why the sign changes

The estimation hash pins the same 3,154 observations in 792 firms. Financial rank controls remain retrospective. After partialling out the pooled controls, 65.8% of residual M1 variation is between firms. The between covariance contributes −0.4131 to the pooled slope and the within covariance +0.1781, summing to −0.2351. This is an exact decomposition of the pooled projection. A within regression also refits the nuisance slopes. Its coefficient need not equal the within slope of pooled residuals.

A hybrid regression separates issuer means and deviations for M1, year indicators and financial ranks. The between coefficient is −0.6169 and the within coefficient +0.5436. The latter matches the firm and year fixed-effects slope. The models differ in cluster degrees-of-freedom corrections. Hybrid means use future rows for retrospective decomposition only.

|Contribution to M1 slope|Pooled|Firm and year effects|
|---|---:|---:|
|C|−0.0298|−0.0451|
|T|−0.2519|+0.4935|
|I|+0.0466|+0.0953|
|Total|−0.2351|+0.5436|

Each contribution equals the domain loading times the cross-product of the residualized domain and outcome divided by the residualized composite sum of squares. T accounts for +0.7454 of the +0.7787 slope shift in this accounting identity. Correlated inputs and common causes preclude a causal interpretation.

For all 2,277 previously identified adjacent updates with exactly one additional mature history record, T arithmetic includes the previous outcome. On 2,355 transitions with a known earlier outcome, a previous miss is associated with a −0.307 change in T after conditioning on starting T, inverse history count and controls. A firm mean includes later values and can therefore encode the current outcome.

Holding each issuer's T fixed at the first observed estimation value reduces the within index slope to +0.069 [−0.154, +0.292]. The narrative-only M2 within slope is +0.046 [−0.102, +0.194]. T alone gives +0.580 [+0.478, +0.683]. On transitions, substituting previous T for current T moves the pooled M1 slope from −0.234 to −0.102. Conditioning on the preceding outcome gives −0.040 [−0.160, +0.079]. On 1,561 eligible triples, first differences produce +0.843 for M1 and +0.258 for delayed T in M1. The remaining positive signal challenges a full mechanical explanation. Gaps between observed notices vary. Neither differencing nor delayed covariates guarantee exogeneity.

The [Arellano–Bond framework](https://doi.org/10.2307/2297968) requires defensible lag moments and residual diagnostics. Irregular, selected notice histories and a predictor updated from earlier dependent variables give no demonstrated instrument validity. No causal dynamic GMM estimate is promoted. [Projection](../output/next/tables/covariance_split.csv) · [Contributions](../output/next/tables/score_contributions.csv) · [Clustered estimates and Holm corrections](../output/next/tables/reversal_models.csv)

## 4. Recovering the character model

The preserved character model used 5,821 earlier training observations and scored 0.6426 on 502 test notices. We checked its predictions against the stored probabilities. Its AUC on the 406 with complete components is 0.6631. The new analysis uses those 406 observations from 221 firms throughout. All comparisons after the training restriction use the same 3,861 training rows. The 27 forecast columns include the identical tuned_classic and tuned_M0 as explicit references. The earlier model remains the comparator on the full 502-case sample. The population restriction also changes the training vocabulary and scaling. This step cannot isolate those effects from each other.

|Sequential change on the same test notices|AUC|Paired difference|95% interval|
|---|---:|---:|---:|
|Earlier fit on its original training population|0.66310| | |
|Require complete components in training|0.64223|−0.02087|[−0.04806, +0.00608]|
|Change history block, retain log transforms|0.63768|−0.00455|[−0.01962, +0.01067]|
|Remove style controls|0.63360|−0.00408|[−0.01385, +0.00516]|
|Use newer history preprocessing|0.63211|−0.00149|[−0.02020, +0.01788]|
|Include T explicitly|0.63209|−0.00002|[−0.01284, +0.01309]|
|Include M1|0.63165|−0.00044|[−0.00388, +0.00260]|
|Strengthen ridge penalty, C from 1 to 0.03|0.60772|−0.02392|[−0.06402, +0.01508]|

The ordering matters. The largest drops along this particular path involve training coverage and regularization. The total change is −0.05538 [−0.10414, −0.00602]. Isolated steps remain uncertain. All 2020–24 results were already inspected.

### Matched development protocol

One learner, ridge logistic regression. Choose inverse penalty from 0.03, 0.1, 0.3 and 1 by lowest equal-weight mean log loss over 2010–12, 2013–15 and 2016–19. Fit on earlier rows with labels mature before a seven-day embargo. Validation labels must mature before the 2020 embargo. Scaling, clipping and TF-IDF vocabulary are training fits. Use the same training and test IDs for every tuned specification. The original character block uses within-word three- and four-character strings, minimum document frequency four and 3,500 features. The wider variant includes five-character strings and allows 6,000 features.

Adding M1 to the common historical character design moves AUC from 0.63842 to 0.63653, Δ −0.00188 [−0.00744, +0.00334]. Mean log loss changes by +0.00046 [−0.00158, +0.00243]. Adding contextual counts to that M1 model gives AUC 0.64103 and a log-loss change of −0.00267 [−0.01085, +0.00473]. Moving from numeric M1 to character M1 improves AUC by 0.04399 [0.00956, 0.08024] pointwise. That comparison also permits retuning. Findings are exploratory even if a pointwise interval excludes zero. Confidence intervals use 2,000 paired issuer resamples conditional on fitted models. The comparison file applies Holm adjustment across the reported family.

[Metrics and ID hashes](../output/next/tables/matched_metrics.csv) · [Paired evidence](../output/next/tables/matched_differences.csv) · [Development results](../output/next/tables/development.csv)


## 5. Document evidence and financial data

A second parser read and rehashed the raw SEC objects independently of the earlier header extraction. The same underlying sources limit independence. This is a computational review. No human adjudication is asserted.

|Group|Files|All checked fields and clocks agree|
|---|---:|---:|
|Paired notices|50|44|
|Paired reports|50|45|
|Additional notices without matched original|98|86|

Checks include accession, unique CIK field, form, period, filed date and Eastern acceptance time versus submissions metadata. The time comparison includes daylight saving. Of the 50 pairs, 44 satisfy both clock screens and the period and ordering checks. One has a notice revision conflict. The earlier broader screen retained 43. Among the 98 additional cases, 10 lack a header timestamp, one additional timestamp comparison fails and one unique CIK check fails. An absence of original-filing evidence cannot establish nonfiling. No precise public dissemination time follows from acceptance alone. [Document checks](../output/next/tables/document_checks.csv) · [Pair comparison](../output/next/tables/pair_checks.csv)

The private review_198.csv indexes all documents and unresolved fields. The existing paired review packet and no_original_review.csv retain the original link evidence. Independent reviewers must establish historical issuer continuity, effective filer class, calendars, holiday rolls, special relief, extension conditions and any third-party statement, the actual original or an unresolved status, and the last independently observable date or competing exit. Do not fill unobserved windows with a study date. Use the [reviewed input contract](VALIDATED_INPUTS.md) and [historical rule sources](SEC_VERIFICATION_REPORT.md). Preserve the private working sheets separately from signed evidence.

### Prespecified probability sample

The design uses 385 issuer-accession keys for an overall proportion near 0.5 with nominal ±5 percentage points at 95% under simple random sampling. This is a planning approximation. Use the design weights and issuer dependence when reporting actual precision. The sample does not assure subgroup precision. Sort SHA-256 draws using the fixed S1 seed within five-year eras crossed with zero, one and multiple or unknown original candidates. Allocate proportionally with a minimum of one per populated stratum and balance the largest residuals until total 385. The draw precedes new retrieval and gold-standard decisions. It follows historical pilot inspection and cannot provide a pristine forecast test. Retain failures, duplicates, difficult cases and prior pilot overlap. Do not replace unverified observations. Report weighted unresolved shares and bounds.

The draw, amendments and candidate originals yield 847 distinct public targets. Two are cached. **845 remain in 22 planned batches, with 1,125,783,727 listed bytes (1.05 GiB)**. This stage generated the plan and made no live requests. The pilot-sized plan fits existing space. Allow additional temporary and output space. Full preservation of the wider plan of 77,176 documents needs approximately 105.9 GiB plus overhead. No source was deleted. [Selection probabilities](../output/next/tables/validation_strata.csv) · [Batch checksums](../output/next/tables/batches.csv)

Keep the private batches under output/next/private/batches. Each has at most 40 targets and 128 MiB of listed submissions. Use scripts/sec_collect.py with its existing preview, exact plan digest, reviewed request budget and SEC-only environment header. Reuse the same plan after interruption. The collector checks cached content, records every attempt, spaces requests by at least 1.1 seconds, limits retries to transient errors and backs off. Recheck free space, receipts and hashes between batches. Capacity holds, uncertain sizes and missing routes remain on the ledger. The master input manifest will change with new evidence. Run the evidence stages and reassess the release rules for changed counts before the next certified analysis. Do not overwrite the preserved prior run.

### Prior financial release audit

The original [SEC public data](https://www.sec.gov/edgar/sec-api-documentation) archive is a contemporary snapshot. We independently re-read 4,519 issuer members and matched source hashes, accession, filing form, time order, tag, fiscal period, instant or duration, USD denomination and value. Require a unique numeric value for the stated context, an earlier annual release and earlier fiscal period. Exclude nonpositive denominators. Of 177,632 field slots, 103,997 pass the source-and-clock screen. Another 124 candidate slots conflict with metadata and 6,238 require denominator review. Missing tags and conflicts remain unknown.

10,276 prior releases support a positive asset figure. Only 125 support the specified debt ratio, 110 the cash-plus-short-investments ratio, and **three** all five controls together. Only one potential lead has all five and descriptive M1. ROA ranges from −3,687,810.5 to 356,500.5. Investigate scale and denominator errors before use. A cash balance cannot silently replace the broader requested concept, and absent debt tags are not zeros. Source checks alone cannot certify historical as-published vintages, disclosure times, identifier continuity or economically comparable units. No provisional financial value enters a prediction. [Field checks](../output/next/tables/finance_checks.csv) · [Ranges](../output/next/tables/finance_ranges.csv)

The incremental stage consumes the established 10_validated panel and adjudicated subset. It links 41,073 SEC event records to supporting histories and source checks, then preserves all 7,460 source candidates with 5,001 distinct provisional leads. Screen fields and approved values use separate namespaces. A verified match requires its own CIK and accession, independent of the lead. All joins enforce cardinality. The [integration counts](../output/next/tables/integration.json) are zero for strict forecasts. New adjudications trigger a review stop. The current code cannot certify evidence simply because a new file appears. During implementation a join on the zero-row adjudicated subset dropped all unreviewed origins. The population check stopped the run. Starting with the complete validated-input ledger and attaching adjudications by source key restored all 7,460 candidates before certification.

## 6. Prospective decision and minimum inputs

The [locally frozen design](../phase_next/design.json) commits to the verified applicable-cutoff outcome, pre-origin eligibility, standardized ridge selection, and the paired B4 minus B3 log-loss comparison. The primary comparison has prior T on both sides. Secondary results cover AUC, calibration, uncertainty and extra misses identified at equal review capacity. The design preserves the previous window only if prerequisites are met before accrual. Otherwise use the next three full years after independent registration. The time interval and operational clock must be externally recorded before accrual. This local hash is not an independent timestamp. The lock is conditional on validation. A failed measure requires a new design and future window. No prospective forecasts or outcomes have been evaluated.

1. Two independent readers must return the 60-case pilot forms, then a separate adjudicator resolves them. Lock a revised manual and obtain a separate independently coded validation sample. Never treat pilot judgments as validation.
2. Independent filing reviewers need to certify identity, status, relief, deadlines and follow-up using the 50 pairs and 98 unresolved cases. Extend review to the probability sample as the 845 remaining documents are acquired.
3. Supply authorized as-released financial histories, units, identifier links, regime, industry and auditor evidence where public fields fail. Full-universe collection requires expanded storage. The 385-case plan does not.
4. A separate custodian must timestamp the approved protocol, code, data and fitted model hashes before the untouched window, then preserve forecast hashes before opening outcome records.

## Reproduction

From the project root, run run_focus.ps1 in PowerShell. It checks the certified master hashes, reuses a byte-matched incremental stage or rebuilds if source inputs change, refreshes the reports and produces the independent ZIP. The Recompute switch rebuilds the focused stage. The preceding 247-test result belongs to the earlier master. The focused run executed 22 tests, including 12 new tests and 10 relevant earlier tests. The counts are not additive. [Focused test evidence](../output/next/tables/tests.csv) · [Phase manifest](../output/next/manifest.json) · [Earlier research audit](FINAL_RESEARCH_AUDIT.md)

