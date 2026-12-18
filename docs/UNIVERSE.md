# Independent NT 10-K records

[03_universe.py](../scripts/03_universe.py) follows [03_sec_stage.py](../scripts/03_sec_stage.py) and stays offline. It uses the selected SEC receipt snapshot. The local study extract, historical CIK leads, event labels and reviewer decisions play no part in building this list. The result is a candidate census with an explicit exception queue. It cannot on its own verify completeness, a legal deadline, a nonfiling or a follow-up date.

## Coverage

The primary window is determined by the **notice filing date** in 2000–2024. The original 100-master-index request fingerprint stays fixed. A distinct `support` request kind permits 20 lookback quarters in 1995–1999 and eight follow-up quarters in 2025–2026. A 2026 Q4 snapshot before quarter end is necessarily partial. All master indexes are revisable. A successful transfer establishes the retrieved version only. Run the preview below to see outstanding support files after staging.

```powershell
.\.venv_nt10k\Scripts\python.exe scripts/03_sec_stage.py
.\.venv_nt10k\Scripts\python.exe scripts/03_universe.py
.\.venv_nt10k\Scripts\python.exe scripts/sec_collect.py --plan output/audit/universe/support_requests.csv
```

See [transport instructions](SEC_COLLECTION.md) for source, execution and error handling. Never mix partial downloads into a completed snapshot. Rerun both stages after new evidence. Read the [summary](../output/audit/universe/summary.json), [quarter ledger](../output/audit/universe/quarters.csv) and [exceptions](../output/audit/universe/exceptions.csv) together. A zero notice count for a missing quarter means absence of evidence. The independent parser checks the aggregate index count against the SEC stage. The same parser handles the index record syntax in both passes.

## Reconciliation

* The [implementation](../src/data/universe.py) rereads selected index objects after checking their hashes, then combines eligible notice keys from the index, issuer submissions and complete filing headers. Only normalized NT 10-K seeds a study event. Preserve multiple source rows per CIK and accession in `notice_sources.csv`. Out-of-window notice rows go to `support_notices.csv`. A disagreement crossing the boundary remains flagged for review with no inferred notice date.
* `events.csv` contains one record per study issuer and notice accession. Cases with multiple same-period notices or duplicate accessions remain flagged. The filing-agent prefix of an accession is never treated as the issuer. `annual_index.csv` includes supporting annual forms for candidate issuers. An annual index date without a report period cannot resolve the match.
* `annual_candidates.csv` lists same-issuer, same-period submissions for further review. Original annual forms include 10-K, 10KSB, 10-K405 and 10KSB40. Transition filings, NT amendments, annual amendments, duplicate originals and missing periods are separate cases. An amendment never substitutes for an original. An original with a later amendment remains visible. Each candidate annual date and accession is an evidence lead until independently reviewed.
* A source-consistent candidate requires one original and one notice, complete indexed issuer segments, corroborating index rows, matched source documents, valid acceptance order, agreement of the API clock with the New York header timestamp and no blocking flags. Same-day filings require a strictly later annual acceptance instant. Preserve raw clocks. Acceptance is distinct from public release. The optional day difference measures calendar days from notice to original filing. `unresolved.csv` retains every other case, including missing or conflicting evidence. It supplies no automatic negative labels. An empty flag list confers no legal or analytical clearance.

## Form extraction

`extracted_forms.csv` stores each available primary annual notice or amendment for inspection. Restrict analysis to original in-window notices after review. In the [Form 12b-25 layout](https://www.sec.gov/files/form12b-25.pdf), distinguish the Part II representation from Part III language and Part IV information. The complete original is identified by SHA-256. Byte offsets select the first document’s text payload with an exclusive end, before removing markup. A separate hash identifies that payload. UTF-8 is attempted first and Windows-1252 is a fallback. The parser removes scripts, styles and head content, translates HTML checkbox controls and collapses whitespace. Character offsets into visible_text are zero-based and exclude the end. Preserve the entire Part III span before any optional removal of the standard introductory prompt.

A single recognizable Part II mark is a candidate representation only. No individual subclause is imputed. Part IV items 2 and 3 require both yes/no marks and readable question anchors. Missing, multiple or conflicting glyphs remain unresolved. Ambiguous headings, image-only content, unusual fonts, nonstandard prompts, hidden styling, amendments and incorporated exhibits require source review. No checkbox establishes eligibility, a voluntary date, actual performance or deception. The parser has synthetic fixture coverage only. Independently double-code a stratified real sample before measurement or modeling.

[Tests](../tests/test_universe.py) exercise synthetic filing boundaries, lookback exclusion, later-year resolution, amendments, chronology, duplicate cases, missing sources, immutable attempt receipts, transient retries, rejection handling and resumption. No synthetic event enters research outputs.
