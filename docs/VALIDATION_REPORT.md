# Validation report

Run 20261218T053714602874Z UTC — SUCCESS_WITH_RESEARCH_BLOCKS

## Software and environment

247 passed, 0 failed, 0 errors and 0 skipped. Unit tests use synthetic records. See [test log](../output/logs/20261218T053714602874Z/tests.log) for library warnings and [JUnit XML](../output/logs/20261218T053714602874Z/junit.xml) for individual cases. The earlier financial join failed on second versus nanosecond timestamps. It now normalizes precision before requiring strictly earlier, same-firm records.

| suite                |   cases |
|:---------------------|--------:|
| test_archive         |       3 |
| test_benchmarks      |       7 |
| test_disclosure      |      12 |
| test_evidence        |      20 |
| test_extension       |       6 |
| test_independent     |       3 |
| test_measurement     |       7 |
| test_ml              |       4 |
| test_narrative       |      21 |
| test_pilot           |       6 |
| test_primary         |       6 |
| test_primary_econ    |       4 |
| test_public_facts    |       3 |
| test_public_ingest   |       8 |
| test_research        |      12 |
| test_review_guards   |      13 |
| test_risks           |      18 |
| test_sec_prepare     |       4 |
| test_sec_transport   |      16 |
| test_selection       |       3 |
| test_stage_to_panel  |       2 |
| test_survival        |      16 |
| test_universe        |      10 |
| test_upgrade         |       6 |
| test_verification    |       7 |
| test_verified_market |      17 |
| test_vintages        |      13 |

3.12.10 (tags/v3.12.10:0cc8128, Apr  8 2025, 12:21:36) [MSC v.1943 64 bit (AMD64)] on Windows-11-10.0.26300-SP0 (AMD64). NumPy 1.26.4 and pandas 2.2.3 loaded. The groupby smoke test passed. pip check returned No broken requirements found.

## Empirical integrity gates

* Source hashes matched before and after execution. An independent CSV reader compared every selected field, with a second comparison at freeze. Duplicate records remain flagged.
* The frozen dataset has 194 registered fields. Both joins preserved exactly one result per source ID. Annual totals, delay buckets, eligibility and market linkage reconcile to the same cohort.
* Verified 125 estimable contrasts across 23 specifications against sample IDs, Student t probabilities, confidence bounds, stars and Holm corrections. Within-estimator coefficients and corrected covariance agree with an explicit dummy regression on an unbalanced test panel.
* Checked 30 registered models against the dataset fingerprint and mature label dates. The main test contains 511 matched prediction IDs. Historical models are separate.
* Reviewed inputs remain separate from the provisional freeze. See [linkage](../output/audit/linkage/summary.json), [deadline cases](../output/audit/deadlines/summary.json), [financial vintages](../output/audit/financial/summary.json), [coding](../output/audit/pilot/summary.json) and [evidence coverage](../output/audit/10_validated.json).
* All newly written result hashes were rechecked. Code fingerprint is 8fa7fdaabf4e1730864ea762deae29581205b051152bab966681b7211a341f3e. [Manifest](../output/manifest.json) includes output hashes and dependency versions. The historical source inventory contains the original file hashes.

## Audit dispositions

| status                    |   issues |
|:--------------------------|---------:|
| PARTIALLY_RESOLVED        |       25 |
| BLOCKED_DATA_REQUIRED     |       13 |
| FIXED_AND_VERIFIED        |        9 |
| BLOCKED_HUMAN_VALIDATION  |        7 |
| BLOCKED_RESEARCH_DECISION |        2 |

These are computational checks on the specified extract. Independent event, legal, return, availability and human-validation requirements remain open. See [missing evidence](MISSING_DATA_REPORT.md). No blocked inference was treated as a passed scientific result.
