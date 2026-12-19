# Reporting-only release

Start with START_HERE.md. The corrected CSV fields and corresponding Excel headers distinguish the threshold used for classification from the threshold selected on development data. All source cutoffs were copied without optimization. No model, transformation, score, target, confidence interval or research conclusion was modified.

## Verification scope

The corrected public payload comes from the two checksummed submission archives. Files in source/NT10K_FINAL_SCIENTIFIC_VALIDATION are the unchanged historical research source. The additional reporting overlay is in source/NT10K_FINAL_SCIENTIFIC_VALIDATION_REPORTING_CORRECTION. Only the overlay implements this release. The public verifier is at the root of both archives.

The 400 entries in tests.csv and the upstream execution history document the original scientific phase. The current reporting checks are recorded separately in reporting_tests.csv. They compare the frozen data values, test the 1,000 policy rows using saved evaluation predictions, and check both tables and figures. Of 1,460 development rows, 1,354 have archived fold vectors. The remaining supplemental and stacking or calibration rows are checked against the original CSV data and confusion counts. The 505 historical replay rows also retain their original values and use the same 0.5 rule. No new threshold was selected. Public verification reconstructs threshold metrics from counts. Only the authorized local checks access the original predictions.

All 95 worksheets were reopened. The corrected copies contain 524,780 data cells. The changes are listed in threshold_worksheets.csv. For undefined precision, the original summary uses zero and the decision table uses a blank. Development thresholds retain their original precision in the CSVs. The two Word comparison tables and Figure 14 round only for display. Document previews approximate Word layout with local fonts.

## Reproduce

Use the locked 64-bit project interpreter at the original project root. Retain the two unmodified ZIPs at the root and the frozen release directory with its private predictions. Run the following reporting-only command in PowerShell.

    .\.venv_nt10k\Scripts\python.exe -B -m NT10K_FINAL_SCIENTIFIC_VALIDATION_REPORTING_CORRECTION.reporting.run

For public checks extract verify.py and run Python with the script and either corrected ZIP path. The original research runner is unnecessary for this correction. Each manifest includes the inventory. The manifest itself is excluded from its own hash. Each inventory excludes the inventory and manifest. The outer ZIP hashes are recorded alongside the two corrected archives.

## Build notes

An initial XML encoding spelling prevented a workbook preview. The writer now emits explicit UTF-8. Initial reporting checks caught the Excel convention of omitting trailing blank cells and an incomplete threshold label in the interpretation note. The corrected checks pad only blank trailing positions, compare all original values, and require explicit terminology in the affected reports.
