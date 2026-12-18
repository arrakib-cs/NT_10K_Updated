# Sample construction

The locked input has 19,039 records and 95 original fields. Normalizing FORM_FKEY by trimming and uppercasing gives 7,460 NT 10-K candidates and 11,579 quarterly notices outside the analysis. The annual extract spans 2000–2024 and 2,522 supplied firms. The peak is 508 candidates in 2005. The source is a selected merged sample without an independent population denominator.

Source IDs are one-based logical CSV record numbers, scoped to raw SHA-256 dd44c37df10003b6adac46ebc67429d4ae4dd42af8aa79b45a141ff5deff9761. Event IDs add a candidate prefix. No accessions are inferred. The 06 timing and 07 text tables must each cover exactly the same IDs once. After both joins, the frozen CSV must reproduce every original annual value.

The historical selection replay gave {'retained': 7393, 'collapsed_firm_year': 43, 'missing_text': 24}. See output/historical/historical_disposition.csv. It is isolated from the new sample. The repeated firm-period groups break down as {'same_notice_fields': 20, 'distinct_dates': 2, 'text_conflict': 1}. Same notice fields compare filing day and narrative, not every original field. All members stay in the freeze. Distinct days may be revisions and common annual filing dates may be co-filings. Neither can be resolved from the supplied fields.

## Separate reviewed evidence

data/processed/10_validated.csv has the same ordered candidate keys. Reviewed notices number 0, original annual reports 0 and evaluable regulatory outcomes 0. Additional index notices appear only in output/audit/linkage/unmatched_universe.csv pending scope and identity review. They never change this cohort. See [reviewed inputs](VALIDATED_INPUTS.md).

## Sequential, mutually exclusive losses within each sample

| sample            | rule                                          |   entering |   excluded_here |   remaining |
|:------------------|:----------------------------------------------|-----------:|----------------:|------------:|
| econometrics      | missing_firm_or_period                        |       7460 |               0 |        7460 |
| econometrics      | ambiguous_period                              |       7460 |              46 |        7414 |
| econometrics      | shared_actual_filing_date                     |       7414 |              13 |        7401 |
| econometrics      | form_requires_review                          |       7401 |              18 |        7383 |
| econometrics      | invalid_chronology                            |       7383 |               1 |        7382 |
| econometrics      | negative_delay                                |       7382 |             198 |        7184 |
| econometrics      | delay_conflict                                |       7184 |               0 |        7184 |
| econometrics      | missing_proxy                                 |       7184 |               0 |        7184 |
| prediction        | missing_firm_or_period                        |       7460 |               0 |        7460 |
| prediction        | ambiguous_period                              |       7460 |              46 |        7414 |
| prediction        | shared_actual_filing_date                     |       7414 |              13 |        7401 |
| prediction        | form_requires_review                          |       7401 |              18 |        7383 |
| prediction        | invalid_chronology                            |       7383 |               1 |        7382 |
| prediction        | negative_delay                                |       7382 |             198 |        7184 |
| prediction        | delay_conflict                                |       7184 |               0 |        7184 |
| prediction        | missing_proxy                                 |       7184 |               0 |        7184 |
| prediction        | same_day_or_earlier_resolution                |       7184 |             324 |        6860 |
| prediction        | cutoff_passed                                 |       6860 |             324 |        6536 |
| survival          | no_verified_followup                          |       7460 |            7460 |           0 |
| market            | no_verified_security_and_daily_panel          |       7460 |            7460 |           0 |
| strict_prediction | no_verified_financial_vintages_or_legal_label |       7460 |            7460 |           0 |

The exclusion ledger stores overlapping reasons by record in output/audit/10_exclusions.csv. In this freeze, only the two exploratory samples have positive eligibility. Annual form groups and amendments appear in output/audit/03_forms.csv. Timing checks retain same-day filings for retrospective associations, while prediction requires a future filing day and an unexpired proxy cutoff. This conditions the comparison on eventually matched filings and downstream data quality. It is not a prospective risk set.

The base regression uses 7,160 complete cases. See output/audit/12_estimation_ids.csv and output/tables/12_estimates.csv for every sensitivity. For the final forecast origin, 6,007 records train, 18 labels remain immature and 511 notices are held out. output/tables/ml/membership.csv identifies each role.

The archived CAR file has 7,393 rows. The one-day-each-side window has 2,075 nonmissing values. Only 2,070 map to an unambiguous firm and date with consistent short ID and delay. These are coverage diagnostics only.
