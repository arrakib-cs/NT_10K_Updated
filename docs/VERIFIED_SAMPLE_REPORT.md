# What the filing evidence establishes

**No event qualifies for the verified prediction sample.** The pilot covers 50 pairs sampled from the high-information leads, two per year. 43 satisfy the mechanical two-document screen. Their identity, public disclosure time, legal calendar and follow-up remain subject to independent review.

|Evidence unit|Count|Meaning|
|---|---:|---|
|Original rows|19,039|95 fields preserved|
|Annual source rows|7,460|2,522 supplied firm keys|
|Historical selection|7,393|Only the archive excludes 24 missing texts and 43 firm-year collisions|
|Public NT issuer-accession keys|41,073|13,916 issuers, 100 study quarters|
|Agreeing index and submissions keys with date|40,983|90 missing in submissions. All stay in review.|
|Unique original supported by metadata|34,739|Index, period, issuer and clock screen before full-document requirements|
|No observed original in reconciliation|4,943|Outcome unknown. No imputed nonfiling or observation end.|
|Source leads|5,001|One-to-one screens against supplied dates, up from 4,991 before support was integrated|
|Paired submissions retrieved|50|50 pairs agree with the proposed forms, dates and periods|
|Reviewed original reports|0|A dated issuer history and adjudication are required|
|Public candidate annual financial facts|11,043|Prior period screens. 0 pass the reviewed vintage gate.|

The 28 extra quarters contain 7,274 indexed support notices outside 2000–2024. They inform lookback and follow-up. A partial terminal quarter cannot establish a completed observation period. The 41,073 public keys and the vendor records have different units. Do not subtract them to estimate exclusions. See [attrition](../output/audit/verification/attrition.csv), [yearly denominators](../output/audit/verification/annual.csv), [coverage](../output/audit/verification/coverage.csv), [exceptions](../output/audit/verification/flag_counts.csv) and [methods](SEC_VERIFICATION_METHODS.md).

## Source pilot and failure ledger

The study received 101 document GET attempts across both sessions, with 4 failed attempt receipts across SEC acquisition. One original used a legacy wrapper, two early primary payloads lacked a filename and a large annual filing exceeded the original byte cap. The parser now preserves structurally bounded early records without inventing a filename. Blank names still prevent header confirmation. The public submission size justified a 256 MiB allowance restricted to that one report. Three originals were registered locally after checks. The large report was downloaded again. The updated pilot digest is `823f5ded68fe5a962aaf7e4ef8ca8ed5aee792ba24ff4aeee6622bc5e13c7759`. The approved target keys stayed fixed. The revised cap changes the request fingerprint.

All 50 notices and 50 annual documents are present. 50 annual accessions agree with the original selected by the metadata screen. For the 50 selected pairs, overlapping review flags are {"annual_document_unconfirmed": 2, "annual_header_clock_unconfirmed": 5, "notice_document_unconfirmed": 2, "notice_header_clock_unconfirmed": 6, "revised_notice": 1}. The exception counts can overlap. The private pilot review queue preserves the requested and observed accessions and original evidence hashes. A successful header match does not establish issuer continuity, a valid extension or exact dissemination.

Part III sections yielded 49 candidates. On 49 nonempty comparable text pairs, the median Jaccard overlap of case-folded word-trigram sets was 1.000. 26 shared all shingles. These checks compare source text to the extracted candidate section. Boundaries, formatting and standard instructions can explain differences. No manual accuracy rate is inferred. The pilot conditions on proposed observed filings. It cannot estimate the rate of omissions among harder cases.

## Selection and public controls

Among 5,001 public source leads, 1.3% lack an observed same-period original compared with 13.5% of 36,072 other public keys. The difference is -12.18 percentage points with issuer-cluster interval [-12.72, -11.63]. This gap is partly mechanical because the screen uses a supplied filing date. It illustrates the danger of evaluating only matched cases. [Selection table](../output/audit/verification/selection.csv).

The [financial review](../output/audit/verification/finance_coverage.csv) separates genuine zeros, negative values, revisions and missing fields. A field-level availability count can exceed the number of notices with a usable positive denominator. The 4,870 supplied histories with earlier outcomes remain left-truncated proxies. No denominators, industry assignments or auditor histories have been promoted into a verified forecast.

*Evaluation 20261218T045102954265Z · [Dashboard](../output/final/dashboard.html) · [Audit](FINAL_RESEARCH_AUDIT.md)*
