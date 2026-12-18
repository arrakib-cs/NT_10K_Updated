# Missing evidence and data quality

|Area|Observed in this run|Needed before promotion|
|---|---|---|
|Linkage|0 populated CIKs in original crosswalk and 0 independently reviewed notice accessions|Dated entity crosswalk and submissions, complete universe including unresolved issuers and deregistrations|
|Dates|2,172 weekend due dates and 7,388 later status periods|Issuer status for the relevant period, filing calendar, rule eligibility, disaster relief and initial annual filing|
|Financials|4,853 period ends after notice. No release timestamp in the source.|Public-release vintages, denominator and unit definitions, book equity, auditor histories and valid sector map|
|Text|24 missing, 538 unverified date candidates|Separate coders, exhibits, original statements and revisions|
|Follow-up|7,460 unknown observation ends in provisional freeze. 0 reviewed separately|Verified intake and exit dates, competing events and censoring reasons|
|Returns|2,078 nonblank event-row returns. Review daily coverage separately.|Licensed daily returns including delistings, verified security histories, timestamps, calendar, reference indexes and factors|

Of 199 negative recorded delays, 199 have later status periods and 199 resolve on or after notice by the supplied dates. There are 89 delays above 365 days. The range is -88 to 2360 days. A zero or clipped value would change the estimand. The supplied dates require independent verification.

See output/audit/01_raw_variable_missing.csv and 01_annual_variable_missing.csv for original blanks and possible sentinels. Numeric conversion occurs only in declared analysis fields. output/tables/11_missing.csv includes deliberately reserved unverified fields. output/tables/05_financial.csv and output/audit/05_denominator_review.csv distinguish missing, zero, tails and negative values. A reported ratio alone does not identify its denominator or prove negative book equity.

## Separate review queues

The [priority ledger](../output/audit/deadlines/priority_cases.csv) contains 2,378 unique cases with 57 negative and 25 long delays also flagged for weekends. 6 remain negative and 80 stay above one year under every ordinary schedule. Rolling nominal due dates and the conditional extension changes 817 weekend labels in a hypothetical comparison. Verified schedules number 0. These diagnostics do not alter the proxy.

The pilot assigns 60 cases and reserves 6,714 records for independent sampling. 0 validation cases have been adjudicated. The financial stage reports 0 events with matches. The market stage reports BLOCKED_DATA_REQUIRED. See the [intake contracts](VALIDATED_INPUTS.md), [financial inventory](FINANCIAL_INVENTORY.csv), [coding protocol](HUMAN_VALIDATION_PROTOCOL.md) and [SEC plan](SEC_APPROVAL_PLAN.md). Keep all record-level material private.
