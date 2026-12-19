# V2 threshold reporting

The live project directory is NT10K_FINAL_SCIENTIFIC_VALIDATION. The public filenames end in _V2.zip. Use the V2 suffix to distinguish this reporting revision from the earlier archives and from the V2 measurement comparator in the research.

The model and selection results have two separate fields. classification_metrics_threshold is 0.5 for the summary metrics. development_selected_threshold is the cutoff originally selected in development. The policy field of decisions.csv identifies the rule applied to each row. For a development row the actual classification threshold equals the model's development-selected cutoff. The rules can coincide. Use the full saved values for comparisons, even when the tables display fewer digits.

The correction preserves the original 500 model rows and their estimates. The 400 tests in tests.csv belong to the scientific release. See reporting_tests.csv for the 16 checks executed for this reporting update. These include a comparison with the original data cells across 95 worksheets, confusion matrix and classification metric calculations using the saved evaluation probabilities, checks on 1,354 saved development vectors and tests of the original development cutoff, paired identities and grouped predictions. Other validation and archive replay rows are checked against the original values and counts. No model fit is required. The earlier marks on data quality, independent review and statistical uncertainty remain in force.

For a public check extract verify.py from the root of either V2 archive and run Python with verify.py and the path to the archive. The verifier reads the actual packaged CSVs, opens the nested workbooks and reports, checks both policy cutoffs and classification counts, recomputes grouped prediction metrics and differences, and checks the inventory and SHA-256 manifest. It cannot authenticate the underlying private source records.

For local reproduction retain the original two unversioned archives at the root or in the project private directory, and the authorized project including private predictions. From the project root run the following PowerShell command with the locked interpreter.

    .\.venv_nt10k\Scripts\python.exe -B -m NT10K_FINAL_SCIENTIFIC_VALIDATION.reporting.run

This reporting-only route applies the label correction to the frozen public data, updates the live files, verifies the results and generates both archives. It does not run training or remote data collection. The audit ZIP contains the current implementation. The inventory excludes itself and SHA256.json. The hash manifest covers every member except the manifest itself. External package checksums are recorded separately.
