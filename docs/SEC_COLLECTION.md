# SEC source preservation and offline staging

**Version note.** Current retrieval is described in VERIFIED_SAMPLE_REPORT.md. One annual report exceeded the 128 MiB cap. The submitted size of 254,086,356 bytes justified a 256 MiB exception for its key alone. A blank filename on early sequence-one filings can be preserved without document confirmation. Use the current digest, which includes the byte cap, when comparing new and old plans.

Public SEC collection is authorized by the current research brief. The [collection plan](SEC_APPROVAL_PLAN.md) records scope and budgets. The offline pipeline performs no downloads. Operator-initiated collection uses a declared contact without storing that contact in the repository. Check the current run and retrieval ledger for actual coverage.

## Prepare and inspect a plan

Run in PowerShell from the project root. The following commands read local evidence and preview the resulting list. They make zero HTTP requests.

```powershell
$python = ".\.venv_nt10k\Scripts\python.exe"
& $python scripts/03_sec_stage.py
& $python scripts/sec_collect.py --plan output/audit/sec/master_requests.csv
```

[Stage summary](../output/audit/sec/summary.json) records counts, selected source fingerprint, decision-file hash, zero network activity for the stage and a digest per outstanding plan. Without evidence, the source tables have headers only, the 100 quarterly slots are missing and status is `BLOCKED_NO_VALID_SEC_SOURCES`. Zero observations at that point indicate unavailable evidence.

[sec_collect.py](../scripts/sec_collect.py) accepts a CSV with `kind,key` and an optional URL that must equal the allowlisted URL. A direct `--kind` and one or more `--key` arguments also work. Omitting all arguments previews 2000 Q1 through 2024 Q4. Previewing a saved plan with `--offset N --limit N` selects a zero-based slice before computing the digest. Limits are in MiB per response.

| Kind | Key | Official source | Limit |
|---|---|---|---:|
| master | YYYYQ1 through YYYYQ4 | www.sec.gov quarterly master.idx | 256 |
| support | 1995Q1?1999Q4 or 2025Q1?2026Q4 | Quarterly support index, excluded from study notice dates | 256 |
| issuer | Public CIK, one to ten digits | data.sec.gov submissions index with ten-digit CIK | 64 |
| segment | Exact issuer-listed CIK-prefixed submissions JSON basename | data.sec.gov historical submissions file | 64 |
| document | Public issuer CIK, slash and dashed accession | www.sec.gov complete disseminated text submission | 128 |

The [SEC index and filing path guide](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data) covers quarterly indexes, post-acceptance corrections and the direct complete-text path. This path also covers dates before the newer accession directory layout. A filing agent may supply the accession prefix. Never infer the issuer from that prefix. The [SEC submissions API guide](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) describes current and former names, recent history, additional segments and its bulk option. A complete response from the recent endpoint alone cannot guarantee observation of earlier years.

## Register existing local originals

Set the file variables below to authorized originals. The local path is read only. Each invocation registers one object. Use the corresponding public key from the original acquisition record. Registration does not establish authenticity or the original retrieval date.

```powershell
& $python scripts/sec_collect.py --kind master --key 2000Q1 --input $quarterFile
& $python scripts/sec_collect.py --kind issuer --key $issuerCik --input $issuerJson
& $python scripts/sec_collect.py --kind segment --key $segmentName --input $segmentFile
& $python scripts/sec_collect.py --kind document --key "$issuerCik/$accession" --input $completeFiling
& $python scripts/03_sec_stage.py
```

The older [single-issuer tool](../scripts/sec_prepare.py) retains its preview with `--cik`, local import with `--input` and repeated `--older` for listed local segments. These imports now register originals in the shared evidence store. The old per-issuer CSV export remains available as a convenience. Staging reads registered original objects through their receipts. Earlier derived CSVs alone cannot enter staging.

## Approved operation only

1. Use the existing authorization for public SEC data within scope and a declared request budget. Review the ordered preview, compare URLs and save its digest. A changed list or slice requires review. The digest covers canonical kind, key, URL and byte limit records. The CSV file has a separate fingerprint.
2. Recheck [SEC fair access guidance](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data) before any approved retrieval. It specifies an identifying user agent and an aggregate ceiling of 10 requests per second. Coordinate all clients. Use one collector. Set the process environment variable `NT10K_SEC_USER_AGENT` to an actual researcher or organization name, a space and a working contact email. Keep it out of project files. Only the public request path and standard request headers including contact information should leave the computer.
3. For an authorized retrieval, repeat the preview command with the identical slice and append `--execute --approve-download --plan-sha256 $approvedDigest --max-requests $approvedCap`. Each invocation accepts at most 100 reviewed entries, including cache hits. A cap is an upper bound and cannot confer permission. The legacy one-issuer opt-in requires `--fetch-one --approve-download`, an in-scope public CIK and contact header. It routes one entry through the same transport.
4. [Transport](../src/data/sec_transport.py) serializes a batch with a workspace lock, checks saved objects and waits 1.1 seconds before each uncached GET. It uses a 60-second socket timeout, no redirects and no automatic pagination. Retries default to zero. Optional --retries 1 or --retries 2 permits waits of 5 and 10 seconds for transient connection interruption, timeout, incomplete read or HTTP 500, 502, 503 or 504 without Retry-After. Each GET consumes the same numeric cap. Access denial, HTTP 429, explicit server wait instructions and failed content checks stop the batch. Each attempt has a receipt. A rerun checks the cached objects and resumes outstanding targets subject to its reviewed cap. Inspect the failure receipt and observe any Retry-After. A stale lock requires checking that no collector is active before manual recovery. Inspect the staged data before any further plan.

## Evidence and review queue

Under `data/external/sec/`, `objects/<sha256>` holds original bytes, `receipts/<sha256>.json` holds acquisition, failure or cache events and `plans/<sha256>.json` holds executed request lists. These are create-only. Successful local imports and network GETs have distinct methods. The acquisition time of a local import is the time of registration. A failure can leave an invalid original for inspection. Failed bodies never qualify for staging. Empty, oversized or incomplete transfers may have a failure receipt only.

Integrity checks recompute object and receipt hashes. Divergent versions of the same key are withheld. After documented human review, an optional `selection.csv` in this folder takes `kind,key,sha256,reason` with one decision per conflicting key. Choose an existing intact hash and preserve every version. Source hashes detect changes but cannot authenticate a locally supplied provenance claim.

[Offline extraction](../src/data/sec_stage.py) writes to [output/audit/sec](../output/audit/sec/).

| Output | Review |
|---|---|
| sources.csv, exceptions.csv | Inspect acquisition provenance, integrity failures, unusable sources, duplicates and disagreements. An exception after a failed attempt remains visible even after later success |
| quarters.csv, universe.csv | Check 100 distinct quarter slots, notice counts, date boundaries, CIK/path agreement and duplicate accessions. The universe retains normalized NT 10-K only, including repeated keys for investigation |
| names.csv, segments.csv | Review former-name ranges, listed filenames, missing segments, record counts and date bounds. Current names have no imputed start date |
| filings.csv | All issuer forms remain available for disambiguation. Preserve CIKs and accessions as strings. Only NT 10-K can seed events. History completeness means all listed segment checks passed with unique accessions, subject to the selected index. It cannot establish complete follow-up |
| documents.csv | Compare full filing header, issuer, accession, date, period, first document type and filename. Unsupported old formats and missing fields require review. The matched document hash in filings.csv is withheld when required fields disagree or are missing |
| master_requests.csv, issuer_requests.csv, segment_requests.csv, document_requests.csv | Pending targets from the current snapshot. Document planning covers indexed notices, in-range issuer notices and same-period original annual candidates. Missing periods require manual investigation. Historical variants, transitions and amendments require separate eligibility review |

The stage retains both raw acceptance fields when available. A matching document does not certify clock alignment, public dissemination, identifier validity, reviewer decisions, legal eligibility or censoring. Compare source time zones and any revisions before using [validated inputs](VALIDATED_INPUTS.md). No inferred dates, missing reports or automatic issuer mappings are introduced.

## Verification

The [legacy tests](../tests/test_sec_prepare.py) and [transport tests](../tests/test_sec_transport.py) use synthetic records and mock HTTP responses. All 20 checks passed locally. They cover offline isolation, plan bounds, identity mismatches, prior segment coverage, duplicates, exact source preservation, source conflicts, header disagreement, hash corruption, cached requests, rate pacing and a simulated 429 stop. See [independent candidate reconciliation](UNIVERSE.md) for the additional support plan and parser tests. Synthetic success does not validate real historic coverage.
