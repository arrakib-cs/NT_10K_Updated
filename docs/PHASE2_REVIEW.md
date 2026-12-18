# Phase 2 checkpoint review

**Version note.** Historical review only. Its retrieval counts and proposed approvals have been superseded. See FINAL_RESEARCH_AUDIT.md.

The offline extension completed with research blocks. This note describes run 20261214T054800892966Z relative to the independently reviewed 20261214T050449429371Z. Future runs replace the stable output paths. Consult the [run-specific manifest](../output/logs/20261214T054800892966Z/manifest.json) and check hashes before reusing results.

## Reconciliation

|Check|Result|
|---|---|
|Earlier checkpoint|Four original input, 48 code and configuration, and 155 output hashes matched. Private before_phase2.zip and before_phase2_results.zip in the earlier log directory were checked against the code and output hashes.|
|Current run|19 executed workflow steps, 147 tests passed, no failures, skips or errors. Four locked inputs, two additional private references, 77 code and configuration files and 208 output hashes checked again after completion. The test suite emitted 14 matplotlib/pyparsing deprecation warnings.|
|Cohort|7,460 NT 10-K rows, 95 original fields compared as strings and 194 frozen fields. The SHA-256 of 10_events.csv remains 07e0f5ad9cb6f8a1d934452b8498461f2f6edd401402f9be8dd92f8d186bf3c5. The separate 113-column panel has the same 7,460 keys.|
|Historical replay|1,367 recoverable numeric comparisons across 37 tables agreed. The replay of historical Random Forest probabilities differed from the previous replay on 608 baseline and 631 augmented entries with maximum absolute differences of 2.22e-16 and 3.33e-16. Two max_abs_diff values changed by at most 1.11e-16. Earlier archive discrepancies, including XGBoost, remain separately documented.|
|Prior outputs|147 of the 155 earlier paths remained byte-identical, including 12_estimates.csv, main predictions, metrics and 10_events.csv. The other eight comprise the two historical replay files, tracker, survival summary, report checks, HTML report, sample ledger and missing evidence report.|
|Source ZIP|93 reviewed files plus PACKAGE_SHA256.json. Two builds matched SHA-256 57cccb9b5bc41b6b5c8d0a856ffdccf991ef09d4b59ef495ad03199a779a888a. Tested extraction in an isolated directory with no research files using the existing Python environment. All 147 tests, offline SEC preview and tracker generation passed. The optional historical ML stage reported missing archive. Reconstructing the full dataset requires the four authorized inputs.|
|Audit register|56 issues retained. Six fixed, 28 partial, 13 require data, seven require independent coding and two require research decisions.|

## Research gates

1. [SEC collection approval](SEC_APPROVAL_PLAN.md) is outstanding. No project filing requests were made. The [linkage review](../output/audit/linkage/summary.json) has 370 rows with historical leads and 7,090 without. No notice or original annual filing is verified. No inference about missing issuers or unresolved filings is supported by an empty universe.
2. [Deadline diagnostics](../output/audit/deadlines/summary.json) cover every flagged row. The 199 negative, 89 over-year and 2,172 weekend observations give 2,378 unique cases. Among weekend cases, 817 originally above 15 days fall within the hypothetical rolled extension. Six negative and 80 over-year anomalies persist under every ordinary schedule. No issuer-specific schedule is certified.
3. [Financial inventory](FINANCIAL_INVENTORY.csv) contains 107 entries. The supplied 67 fields remain quarantined from strict prediction. Verified vintages, independent public times, security links and daily market inputs remain unavailable.
4. [Pilot protocol](HUMAN_VALIDATION_PROTOCOL.md) assigns 60 distinct components to both readers. The two embedded case lists were checked for identical sets, different order, all 25 years, 20 coding dimensions, no review labels and only blind ID, notice date and original and cleaned text per case. Browser interaction with actual readers has not been assessed. No pilot or validation answers have been created.
5. The [validated input contracts](VALIDATED_INPUTS.md) connect to the main run. No event currently qualifies for verified survival, market estimation or strict prediction. No contact was made with the professor.

The next decision is whether to authorize the first 100 quarterly indexes only. Keep private backups, evidence, case files, completed forms and licensed material local.
