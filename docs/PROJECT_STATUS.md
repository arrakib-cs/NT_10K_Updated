# Reconstruction status

Run 20261218T053714602874Z UTC · SUCCESS_WITH_RESEARCH_BLOCKS. Only byte-verified files listed in a successful output/manifest.json are current.

The project remains scientifically partial. Each command and its full output list are in the manifest. See docs/VALIDATION_REPORT.md for checks and output/logs for run history.

Software gates for this run: {'tests': 247, 'failures': 0, 'errors': 0, 'skipped': 0, 'passed': 247}.

|Phase|Execution|Script and evidence|Issues|Limitation|Needed next|
|---|---|---|---|---|---|
|00 Historical replay|PARTIAL|00_archive (5 files), 00_legacy_ml (0 files)|6–9, 13, 31, 32, 39, 44|Original component provenance incomplete|Scoring source and vendor definitions|
|01 Inventory|COMPLETED|01_inventory (10 files)|4, 7, 9, 54|Conditional on supplied extract|Independent universe|
|02 Identification|COMPLETED|02_timing (17 files)|3–5|Conflicting linked periods retained|Dated issuer links|
|03 SEC matches|BLOCKED_DATA_REQUIRED|02_timing (17 files), 03_sec_stage (13 files), 03_universe (11 files), 03_bridge (5 files), 03_link (18 files), 10_validate (2 files), 03_verification (14 files), pilot_review (3 files)|4, 5|Source crosswalk lacks identifiers|Accessions and historical CIK mapping|
|04 Outcomes|PROVISIONAL|02_timing (17 files), 04_deadlines (5 files), 10_validate (2 files)|1, 8, 25, 45|Mechanical threshold only|Status, calendar, eligibility and relief|
|05 Financials|AUDIT ONLY|02_timing (17 files), 05_public_facts (3 files), 05_vintages (5 files), 10_validate (2 files)|2, 49, 51|Raw controls lack publication times|Public release vintages and units|
|06 History|COMPLETED|02_timing (17 files), 10_validate (2 files)|3, 14, 47|Left-truncated observed record|Full filing and fulfillment panel|
|07 Text|COMPLETED|07_narrative (12 files)|6, 7|Source narrative only|Original exhibits and context|
|08 Extraction|COMPLETED|07_narrative (12 files)|10–13, 15, 40, 56|Rule hits need validation|Human labels|
|09 Measurement|BLOCKED · HUMAN|07_narrative (12 files), 08_pilot (8 files), 10_validate (2 files), 09_disclosure (9 files), 09_measurement (12 files), 20_primary (29 files)|10–16, 45–47|No validated composite|Independent double coding|
|10 Event freeze|COMPLETED|10_freeze (2 files), 10_validate (2 files)|4, 5, 9, 35|Candidate identifiers only|Adjudication|
|11 Descriptives|COMPLETED|11_describe (12 files)|21, 49, 54–56|Shares conditional on sample|Population denominator|
|12 Associations|COMPLETED|12_models (3 files), 20_primary (29 files)|18–26, 50–53|Exploratory proxy outcomes|Valid controls and identification|
|13 Time to filing|BLOCKED · DATA|13_survival (1 files), 13_risks (2 files)|27|Requires complete follow-up|Observation ends and competing events|
|14 Prediction|COMPLETED|14_predict (55 files), 15_benchmarks (14 files), 16_extension (20 files), 20_primary (29 files)|33–40|Matched historical proxy cohort|Validated outcomes|
|15 Incremental tests|PROXY ONLY|14_predict (55 files), 15_benchmarks (14 files), 16_extension (20 files), 20_primary (29 files)|17, 41–48|Prospective P2 B0–B6 sealed|Vintages, validated promises and coding|
|16 Evaluation|COMPLETED|14_predict (55 files), 15_benchmarks (14 files), 16_extension (20 files), 20_primary (29 files)|17, 20, 36–39|Conditional uncertainty|Prospective validation|
|17 Market|BLOCKED_DATA_REQUIRED|17_market (5 files), public_factors (2 files), 17_selection (4 files), 17_verified_market (2 files)|28–32|Independent panels gated|Security links, timestamps, returns and factors|
|18 Robustness|COMPLETED|18_independent (9 files), 18_diagnostics (3 files), 19_certify (2 files), 20_primary (29 files), 19_report (4 files)|20, 24–26, 50–52|Exploratory sensitivity only|PIT controls and validated endpoints|
|19 Reporting|COMPLETED|19_report (4 files)|9, 13, 21, 53–55|No publication clearance implied|Resolve documented gates|

## Findings recorded this run

* 00_archive — blocked: original components unavailable, only historical selection replayed. Historical selection {'retained': 7393, 'collapsed_firm_year': 43, 'missing_text': 24}. Numeric replay None.
* 00_legacy_ml — Archive unavailable
* 01_inventory — 7,460 annual candidates, 2,522 firms. 95 fields round-tripped.
* 02_timing — Provisional eligibility and timing diagnostics {'supplied_weekend': 2172, 'nominal_mismatch': 0, 'shared_actual_date': 59, 'repeat_filer': 4931, 'eligible_econometrics': 7184, 'eligible_prediction': 6536, 'eligible_survival': 0, 'eligible_market': 0, 'eligible_strict_prediction': 0, 'known_prior_outcomes': 4870}
* 03_sec_stage — Offline catalogue, 100/100 quarters, 0 requests.
* 03_universe — Indexed 41073 independent NT issuer-accession keys and 13916 issuers. No verified vendor mapping inferred.
* 03_bridge — 5001 potential two-filing links, all pending issuer review.
* 03_link — 0 reviewed notices, 0 verified originals. Link states {'lead_only': 5161, 'unlinked': 2299}.
* 04_deadlines — 2378 distinct priority cases, 817 weekend scenario changes.
* 07_narrative — {'ok': 7436, 'missing': 24}. 74,295 evidence spans. No validated promises.
* 08_pilot — 60 blinded pilot cases, 0 independently validated notices.
* 10_freeze — 7460 × 194 fields. Full-key joins and original-value validation passed.
* 05_public_facts — 11043 indexed notices with candidate annual facts. No automatic promotion.
* 05_vintages — Publication review: BLOCKED_DATA_REQUIRED. Events joined 0.
* 10_validate — Separate evidence panel: 7460 candidates, reviewed coverage {'notice_accession': 0, 'annual_accession': 0, 'statutory_deadline': 0, 'extended_deadline': 0, 'regulatory_breach': 0, 'observation_end': 0, 'competing_type': 0, 'commitment_date': 0, 'commitment_breach': 0, 'blind_id': 0}.
* 03_verification — 41073 candidates. 0 reviewed originals.
* pilot_review — 50 complete document pairs received, 43 aligned by screen, pending adjudication.
* 09_disclosure — 538 date screens and 0 verified targets.
* 09_measurement — 0 human validations, 0 released scores.
* 11_describe — Annual counts and delay bins reconcile to the frozen cohort. See output/tables/11_annual.csv.
* 12_models — 23 exploratory specifications, 125 contrasts. See 12_estimates.csv and 12_estimation_ids.csv.
* 13_survival — No verified follow-up cohort. Need linked filings or documented observation through censoring, including unresolved cases and competing-event review.
* 13_risks — BLOCKED_DATA_REQUIRED
* 14_predict — 6007 training and 511 test records. Strict information sets withheld.
* 15_benchmarks — Exploratory TF-IDF, spline and Elastic Net comparisons, plus strict pre-cutoff refit.
* 16_extension — Exploratory only. P2 verified comparisons sealed. {'earlier': {'rows': 729, 'firms': 464, 'positives': 349, 'models': 14}, 'earlier_novel': {'rows': 450, 'firms': 328, 'positives': 214, 'models': 14}, 'main': {'rows': 502, 'firms': 291, 'positives': 231, 'models': 14}, 'main_novel': {'rows': 354, 'firms': 238, 'positives': 164, 'models': 14}}
* 17_market — 2075 archived three-day CARs. No independent reconstruction.
* public_factors — 7252 daily observations available for review.
* 17_selection — Matched archive sensitivities only, see tables/market_review.
* 17_verified_market — Independent market stage: BLOCKED_DATA_REQUIRED
* 18_independent — NUMERICAL_CHECKS_PASSED
* 18_diagnostics — Exploratory cue, omitted-variable and past-outcome diagnostics, 4696 prior cases.
* 19_certify — 257 model-period metrics independently recalculated.
* 20_primary — 4851 candidate equal-weight M1 scores. See docs/PRIMARY_ECON.md and output/audit/primary. All analyses exploratory.
* 19_report — Sensitivity tables, summary and source checks available in output/reports/research.html.

Review output/audit/verification/pilot_outstanding.csv and docs/HUMAN_VALIDATION_PROTOCOL.md. Keep the prospective test sealed. See output/final for the separately verified evaluation package.
