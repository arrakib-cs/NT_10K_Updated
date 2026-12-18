# Reproduction and integrity checks

Master run `20261218T045102954265Z` ended **SUCCESS_WITH_RESEARCH_BLOCKS**. The local release verified 4 fixed source hashes, 481 supporting fingerprints, 131 code, protocol and configuration files, and 298 listed outputs including validation logs. The manifest and the run log copy agree.

The standard 64-bit CPython 3.12 environment uses locked binary dependencies in requirements.txt. Pip returned No broken requirements found.. With seed 104729 the synthetic suite ran 237 tests with 237 passes, 0 failures, 0 errors and 0 skips. See the private output/logs/20261218T045102954265Z/tests.log for warnings. Passing fixtures do not certify event evidence.

The baseline SHA-256 inventory and private pre-edit snapshot reconcile in [BASELINE_AUDIT.md](BASELINE_AUDIT.md). The previous 147 tests are verified by archived JUnit. The then-existing expanded tree passed 211 before new implementation. An intermediate offline run with one pilot document passed 236 tests. Collection failures and recovery are documented in [the sample report](VERIFIED_SAMPLE_REPORT.md). No duplicate receipt was counted as a second filing. The active record is the [public manifest](../output/final/manifest_public.json), with private paths and event IDs omitted. Code SHA-256 `39c7a840d28eeba6005df2a38253c78358ec5842220f00dafa2f49ad59e9e5b2`. For internal audit use output/manifest.json.

## Reproduce from the project root

1. For local replication use the authorized four inputs, the same selected SEC objects, original receipts, bulk archives and applicable private review evidence. The aggregate ZIP deliberately excludes them. Follow README.md to use .venv_nt10k. Historical overrides outside the permitted root are skipped.
2. Run `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\run_evaluation.ps1`. The master script checks inputs and synthetic fixtures first. Results are current only under a matching successful manifest. A failed run retains its failure log. A restart can revalidate expensive SEC and public-fact stages against byte hashes, dependencies and upstream outputs. The evidence-only mode cannot certify the full analysis.
3. For an independent package check run `.\.venv_nt10k\Scripts\python.exe audit_tools/verify_release.py output/package/NT10K_evaluation.zip` from the workspace. With an extracted audit package the verifier also works with a standard Python 3.12 interpreter and the original ZIP path. It verifies all members, table totals, audit IDs and confusion counts. Full retraining requires authorized inputs.
4. audit_tools/release.py checks the master run again and renders the reports, dashboard and ZIP. Do not treat a report from a prior run as current. Package hashes cover separate release tooling and prose. The external ZIP contains aggregated predictions and calibration diagnostics only. Synthetic validation never enters an empirical table.

Independent recomputation covered 257 model-period records. Maximum AUC discrepancy 2.2e-16 and maximum log-loss discrepancy 2.2e-16. The model matrix preserves identical IDs for each comparison. Full event-level predictions, attribution rows, filed narratives, coding forms, local settings, fitted objects and contact information stay private. No public upload occurred.

*Evaluation 20261218T045102954265Z · [Dashboard](../output/final/dashboard.html) · [Audit](FINAL_RESEARCH_AUDIT.md)*
