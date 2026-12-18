# When Firms Fail to File on Time

## Current evaluation

Start with the [dashboard](output/final/dashboard.html), [baseline](docs/BASELINE_AUDIT.md), [final audit](docs/FINAL_RESEARCH_AUDIT.md), [pilot reconciliation](docs/VERIFIED_SAMPLE_REPORT.md) and [blockers](docs/REMAINING_BLOCKERS.md). P2 in [extension.json](config/extension.json) defines the future B0 through B6 comparison. Earlier ladder definitions remain historical. No model has been selected for operational use.

Run `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\run_evaluation.ps1` from the project root to execute run_pipeline.ps1 and verify the release. Inputs must be present from authorized local sources. For a checksum-only check of the evaluation ZIP, use `.\.venv_nt10k\Scripts\python.exe audit_tools/verify_release.py output/package/NT10K_evaluation.zip`. The private snapshot is excluded. See [reproduction notes](docs/REPRODUCIBILITY_REPORT.md).

Archive overrides outside the project root are ignored. Use project-local authorized copies for optional historical replay. Current SEC receipt coverage supersedes the archived Batch A request. Full runs check file hashes before reusing any of the three parsing checkpoints. A run with -EvidenceOnly prepares those checkpoints without certifying analysis.

**Disclosure Trust and Machine Learning Prediction of 10-K Filing Delays**

This Windows project reconstructs the original study from local source data. The 7,460 NT 10-K records are event candidates. The model comparisons use a provisional outcome defined by more than 15 calendar days beyond the supplied deadline. A legal deadline, a management commitment, and the release date of financial information require separate verification.

Start with the [generated research report](output/reports/research.html), [current execution status](docs/PROJECT_STATUS.md), [validation report](docs/VALIDATION_REPORT.md) and [56-issue audit](docs/RESEARCH_AUDIT_TRACKER.csv). The HTML file includes the figures and aggregate tables and can be opened locally. Machine-readable results are in output/tables. Record-level files, annotation packets and fitted models must stay private.

## Phase 2

The offline run now stages SEC evidence, logs identity exceptions, reviews deadline scenarios, prepares blinded coding, checks financial vintages and creates a second panel of reviewed evidence. Start with the [collection proposal](docs/SEC_APPROVAL_PLAN.md), [contracts](docs/VALIDATED_INPUTS.md), [financial inventory](docs/FINANCIAL_INVENTORY.csv), [pilot protocol](docs/HUMAN_VALIDATION_PROTOCOL.md) and [market inputs](docs/MARKET_INPUTS.md). Generated links in a fresh source package become available after the run.

* Use [linkage exceptions](output/audit/linkage/exceptions.csv) and the [priority date queue](output/audit/deadlines/priority_cases.csv) for case review. The [validated panel](data/processed/10_validated.csv) is separate from the [provisional freeze](data/processed/10_events.csv). Inspect [reviewed coverage](output/audit/10_validated.json) before analysis.
* To start double coding, the coordinator gives each authorized coder only their own form from output/audit/pilot and the reader sections of the protocol. Do not distribute the project or coordinator files to coders.
* No automatic downloads occur. The pilot and index receipts are already local. Live collection requires separate permission, a declared contact and an approved request plan.

## Reproduce from the root

The verified environment is **.venv_nt10k** with standard 64-bit CPython 3.12.10. Leave the interrupted .venv and its free-threaded backup alone. The existing environment needs no activation. Run the following command in PowerShell.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\run_pipeline.ps1
```

The execution policy option applies only to that process. The pipeline runs offline. It checks the interpreter, exact locked distributions, pip consistency, pandas groupby and all input hashes. It runs synthetic tests, regenerates the tracker, replays the original scripts' recoverable calculations in isolation and rebuilds the analytical outputs. A failed gate stops downstream scripts. Do not run two pipelines at once.

Only use artifacts listed in [output/manifest.json](output/manifest.json) when its state is SUCCESS_WITH_RESEARCH_BLOCKS. Files may remain from older executions. A started, interrupted or failed run cannot certify them. Each invocation retains its own log, JUnit and manifest under output/logs, while stable output paths are overwritten. The manifest lists file hashes, settings, seeds, versions, a content-based code fingerprint and timestamps via the UTC run ID. The [historical file index](output/historical/archive_inventory.csv) hashes the original sources and documents. A new manual script run can invalidate a published hash. Rebuild with the master command before using its results.

On a fresh Windows checkout with an authorized local copy of the inputs and **no existing .venv_nt10k**, use the official 3.12 interpreter. Install only binary distributions from the lock. A path to the standard user installation is shown below.

```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -m venv .venv_nt10k
.\.venv_nt10k\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
.\.venv_nt10k\Scripts\python.exe -m pip check
```

For the annual inventory alone, run `.\.venv_nt10k\Scripts\python.exe scripts/01_inventory.py`. To run the tests alone, use `.\.venv_nt10k\Scripts\python.exe -m pytest -q tests --basetemp=output/logs/standalone_pytest_tmp`. The latter folder is reserved exclusively for pytest scratch files.

## Inputs and lineage

[Settings](config/settings.json) pin all four local inputs by SHA-256. Never replace the raw file or edit an original. Review any new version, its provenance and every affected gate before changing the lock.

|Required local path|Use|
|---|---|
|data/raw/merged_in_.csv|Primary merged observations, read as original strings|
|data/dictionaries/LM_MasterDictionary.csv|Retrospective lexical indicators|
|data/reference/gvkey_cik_crosswalk.csv|Coverage diagnostics only|
|data/reference/car_data.csv|Archived CAR coverage and version checks only|

[Archive defaults](config/archive.json) are relative to the root. For optional historical replay place authorized files under data/reference/archive, or override the relevant keys in a private data/reference/archive.local.json. NT10K_ARCHIVE overrides the canonical folder. Missing archives leave historical comparisons incomplete. The optional data/reference/sec_historical_name_candidates.csv must match its local evidence hash and supplies leads only. The four locked inputs above remain necessary to reconstruct the original cohort. New analysis never reads archived scores as features. Configuration for chronological validation is in [ml.json](config/ml.json).

## Create a portable source package

```powershell
.\.venv_nt10k\Scripts\python.exe scripts/package_project.py
```

The script verifies an explicit [source list](config/package.json), checks for redirected and private paths, scans for recognizable secrets and writes output/package/NT10K_source.zip with per-file hashes. It never traverses generated results, environments, local overrides, credentials folders, external evidence, pilot responses or research datasets. Review new source files for confidential content before adding them to the list. The source package contains no input data or computed tables. A new machine needs approved copies of the four locked inputs at the paths above. Historical replay additionally needs the optional archive. Do not share private checkpoints.

## Research record

- [Plan](docs/MASTER_PLAN.md), [full brief](docs/RESEARCH_BRIEF.md), [decisions](docs/RESEARCH_DECISIONS.md) and [change log](docs/CHANGELOG.md)
- [Original pipeline and manuscript audit](docs/ORIGINAL_PIPELINE_AUDIT.md) and [historical replay](output/historical/summary.json)
- [Methods](docs/METHODOLOGY.md), [cohort ledger](docs/SAMPLE_CONSTRUCTION.md), [missing evidence](docs/MISSING_DATA_REPORT.md) and [dictionary](docs/DATA_DICTIONARY.csv)
- [Text rules](docs/NARRATIVE_METHODS.md), [human protocol](docs/HUMAN_VALIDATION_PROTOCOL.md), [SEC staging](docs/SEC_COLLECTION.md) and [survival gate](docs/SURVIVAL.md)
- [ML design](docs/ML.md), [model registry](docs/MODEL_REGISTRY.csv), [held-out evaluation](output/reports/ml/evaluation.md) and [regression estimates](output/tables/12_estimates.csv)

Keep the [project rules](AGENTS.md) in force when extending the implementation. Independent adjudication, full coverage of unresolved filings, verified SEC links and public financial vintages remain essential to the original scientific question.
