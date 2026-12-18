# Baseline audit

Captured 2026-12-17T08:14:24.251152+00:00 before changes to research code. Previous master run `20261214T054800892966Z`. [Machine inventory](baseline_inventory.json) records checksums and discrepancies. The private read-only comparison set is in output/checkpoints/pre_upgrade. Rerun scripts/baseline_audit.py against that original checkpoint only. Its full baseline.json identifies every one of 688 inventoried files by SHA-256. Source evidence was hashed in place. Code, reports and derived outputs were privately snapshotted and rehashed.

|Independent check|Observation|
|---|---|
|Original CSV|19,039 logical rows, 95 fields. All four pinned inputs match.|
|Normalized form|7,460 annual candidates from 2,522 firms. 11,579 quarterly rows stay outside analysis.|
|Historical ledger|7,393 retained after 24 missing texts and 43 collapsed rows. Apply those exclusions only in the historical replay.|
|Public index|41,073 distinct annual issuer-accession keys. These require separate adjudication.|
|Issue ledger|56 separate dispositions. 6 narrow fixes verified.|
|Software|Prior JUnit recorded 147 passes. Executing the expanded pre-edit test tree returned 211 passes, 0 failures and 0 errors. The two trees differ.|
|Exploratory forecast|Ridge_HSN_text scored 0.6185809 AUC by all positive-negative pairs on 511 historical test notices, 240 positive. The later benchmark export was outside the old manifest. The original phase 14 comparison did not include that model.|

The manifest was stale. Among 77 previously tracked code and configuration entries, 6 changed. Of 208 previously listed outputs, 10 failed hash comparison. Those ten all belong to the SEC stage. Additional files absent from the old manifest cannot be certified by that run. The later retrieval ledger includes 28 support indexes and a locally revalidated notice after an envelope parsing failure. Rebuild from selected receipts and locked bulk archives before using any new evidence.

AUC describes ranking on a previously inspected, selected cohort using the supplied deadline proxy. It cannot substantiate disclosure trust or an out-of-time legal compliance claim. No untouched cohort was opened.

Private snapshot SHA-256 `7c995b42218ff5c877b88257d8254060f202763e0342fc03522c35f28400ec24`.
