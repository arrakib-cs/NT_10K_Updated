# MASTER INSTRUCTION: COMPLETE NT 10-K RESEARCH PROJECT RECONSTRUCTION

## 1. Role and responsibility

Act as a senior research software engineer, quantitative finance researcher, financial econometrician, data engineer, machine learning engineer, NLP researcher, and scientific reproducibility auditor.

Your responsibility is to reconstruct my entire existing financial research coding project from scratch in a clean, organized, scientifically defensible, tested, and reproducible codebase.

You must perform the implementation directly using your workspace, file-editing, and terminal capabilities.

Do not simply explain how to write code. Create folders, write files, install packages, execute scripts, investigate errors, validate results, and maintain documentation.

I want you to complete all technically feasible implementation tasks autonomously.

## 2. Research identity

Original research title:

**When Firms Fail to File on Time: Disclosure Trust and Machine Learning Prediction of 10-K Filing Delays.**

Preserve the fundamental research topic, objectives, and analytical components:

- SEC NT 10-K disclosures.
- Annual-report filing delays.
- Managerial disclosure trust.
- Disclosure credibility.
- Narrative characteristics.
- Historical filing behavior.
- Financial determinants of filing delays.
- Econometric analysis.
- Machine learning prediction.
- Incremental predictive value of disclosure narratives.
- Stock market reactions.

Do not independently change the fundamental research topic.

Correct invalid implementations, methodological errors, variable definitions, statistical procedures, and unsupported measurements.

Distinguish corrections to the original research from proposed extensions.

Preserve the original research as much as scientifically defensible.

## 3. Project locations

New research project:

`D:\NT10K_Research_Rebuild`

Original research project:

`Github_Financial_Delay`

Locate the original project within accessible workspace directories or sibling folders.

The original project may also be available as:

`Github_Financial_Delay (3)(3).zip`

If necessary, extract the archive into a clearly identified reference directory without modifying the archive.

Treat the original project as read-only.

All newly generated code, documentation, datasets, models, figures, and research outputs must be saved inside the new research project.

Never overwrite or delete the original project.

## 4. Required reference documents

Locate and inspect:

1. `NT_10K_Research_Audit(2).pptx`
2. `NT_10K_Comprehensive_Literature_Review_and_Research_Gaps(1).docx`
3. Original research manuscript, if available.
4. Original Python scripts.
5. Original notebooks.
6. Original raw and processed datasets.
7. Original research tables and figures.
8. Original regression results.
9. Original machine learning results.
10. Original stock market analysis.

Extract text from the DOCX and PPTX files programmatically if necessary.

Do not assume that previously generated research results are correct.

The research audit identifies 56 problems. Every problem must receive a documented disposition.

## 5. Mandatory research population

The research population is strictly NT 10-K notices.

Filter the original `FORM_FKEY` variable using its normalized value:

`NT 10-K`

Do not include NT 10-Q notices in the analytical sample.

The previously observed data inventory is:

- Total original observations: 19,039.
- Original variables: 95.
- NT 10-K observations: 7,460.
- NT 10-Q observations: 11,579.
- Unique NT 10-K gvkey identifiers: 2,522.
- Notice years: 2000–2024.
- Previously processed NT 10-K observations: 7,393.
- Missing NT 10-K narratives: 24.
- Negative recorded delays: 199.
- Maximum recorded delay: 2,360 days.
- Financial period dates after the NT notice date: 4,853.
- Additional records sharing a firm-report-period key: 23.

Independently verify all these counts.

Do not hardcode these counts as calculated results.

Preserve all eligible candidate observations during initial inventory.

The underlying annual-report forms previously observed within the NT 10-K sample include:

- 10-K: 5,643.
- 10KSB: 1,676.
- 10-K405: 65.
- 10KSB40: 56.
- 10-KT: 14.
- 10-K/A: 5.
- 10KSB/A: 1.

Distinguish the NT notice type from the associated annual-report type.

Investigate historical form types, amendments, and transition reports before determining primary-sample eligibility.

Do not silently exclude any records.

## 6. Original data sources

Use these original files where available:

`data/raw/merged_in_.csv`

`data/dictionaries/LM_MasterDictionary.csv`

`data/processed/car_data.csv`

`output/correction_review/gvkey_cik_crosswalk.csv`

The primary dataset is `merged_in_.csv`.

Use historical processed datasets and Trust Score datasets only to investigate and reproduce previous methodology.

Do not treat them as verified ground truth.

Reconstruct all derived datasets from original inputs.

The existing gvkey-to-CIK crosswalk may contain incomplete or unverified identifiers. Independently validate its contents before using it.

Preserve the original 95 variables.

Generate SHA-256 checksums for original inputs.

Never modify raw data.

Respect applicable financial-data licensing restrictions. Process restricted data only through authorized workflows and do not transmit raw records or credentials to unauthorized external services.

## 7. Python environment repair

The operating system is Windows.

Use PowerShell-compatible terminal commands.

Python 3.12.10 is already installed.

The original `.venv` is corrupted and partially locked by another Windows process.

Previous errors include:

- Experimental MINGW-W64 NumPy build.
- DLL load failed while importing pandas groupby.
- WinError 32.
- Permission denied when deleting python.exe.
- Invalid pip distribution.
- No module named pip.__main__.

Do not continue using the corrupted `.venv`.

First inspect whether `.venv_nt10k` already exists and is functional.

If it works, reuse it.

Otherwise, create a fresh, uniquely named virtual environment using the official 64-bit Python 3.12 installation.

Verify:

- Interpreter path.
- Python version.
- Python architecture.
- Interpreter platform.
- Pip functionality.
- NumPy import.
- Pandas import.
- Pandas groupby functionality.
- Package dependency consistency.

Initially use compatible precompiled binary packages:

- Python 3.12.
- NumPy 1.26.4.
- pandas 2.2.3.

Install additional compatible packages when required.

Avoid experimental builds.

Do not repeatedly delete locked environments or forcibly terminate unrelated processes.

Do not modify global Python installations unnecessarily.

Maintain `requirements.txt` and record exact dependency versions.

Use the verified project-specific interpreter for all subsequent scripts.

## 8. Required project architecture

Create the following structure programmatically:

```text
NT10K_Research_Rebuild/
    config/
    data/
        raw/
        dictionaries/
        reference/
        external/
        interim/
        processed/
    src/
        data/
        features/
        econometrics/
        ml/
        market/
        utils/
    scripts/
    notebooks/
    tests/
    docs/
    output/
        audit/
        tables/
        figures/
        models/
        logs/
        reports/
    AGENTS.md
    README.md
    requirements.txt
    .gitignore
    run_pipeline.ps1
```

Use modular Python code, reusable functions, pathlib, relative project paths, centralized configurations, logging, meaningful variable names, and documented execution dependencies.

Create `AGENTS.md` containing the persistent research rules and constraints in this instruction.

Do not unnecessarily duplicate code or datasets.

Exclude virtual environments, licensed datasets, credentials, and sensitive outputs from Git tracking.

## 9. Complete audit issue tracking

The supplied research audit contains the following 56 issues.

### Data collection and processing

01. Incorrect extension threshold of 21 days versus the applicable annual-report extension rule.

02. Potential use of future financial information.

03. Historical timeliness leakage.

04. Survivorship and sample-selection bias.

05. Incorrect firm and reporting-event matching.

### Coding and reproducibility

06. Missing original narrative feature-construction code.

07. Invalid conversion of text and dates into numeric missing values.

08. Circular dependent-variable construction involving inverse Trust.

09. Inconsistent datasets, archived outputs, and reproducibility.

### Trust measurement and theory

10. Linguistic certainty incorrectly treated as credibility.

11. Arbitrary integrity-component weights.

12. Narrative length incorrectly treated as specificity.

13. Inconsistent variable definitions between code and manuscript.

14. Historical reporting behavior confused with current disclosure quality.

15. Favorable financial news confused with good disclosure.

16. Unvalidated composite Trust Score.

### Statistics and econometrics

17. No clearly established incremental narrative prediction benefit.

18. Correlation incorrectly interpreted as causation.

19. Remaining omitted-variable and confounding problems.

20. Incorrect or weak permutation tests.

21. Incorrect interpretation of statistical significance.

22. Incorrect fixed-effects transformations or standard errors.

23. Incorrect interpretation of interaction coefficients.

24. Multiple-testing problems.

25. Negative and extreme filing-delay values.

26. Incorrect interpretation of log-transformed coefficients.

27. Failure to account for time-to-event information and censoring.

### Stock market and event studies

28. Overlapping event windows.

29. Unsupported claims about delayed investor reaction.

30. Market-data sample-selection problems.

31. Inconsistent Trust Score versions across datasets.

32. Differences between event-study code and manuscript specifications.

### Machine learning

33. Random rather than chronological train-test splitting.

34. Preprocessing leakage.

35. Inconsistent machine learning samples.

36. Incomplete model evaluation.

37. Invalid interpretation of negative Gini importance.

38. SHAP incorrectly interpreted as causality.

39. Incorrect Logistic Regression and LASSO implementations.

40. Potential historical LLM training-data leakage.

### Research novelty

41. Overlap with existing late-filing research.

42. Existing research on management commitments and grace periods.

43. Algorithms incorrectly presented as the scientific contribution.

44. Incorrect or insufficiently verified references and benchmarks.

### Research design

45. Missing management commitment and fulfillment dataset.

46. Missing independent human validation.

47. Weak historical commitment-reputation measurement.

48. Unclear incremental information contribution.

### Tables and figures

49. Unusual financial ratios and questionable denominators.

50. Insufficient crisis-year exclusion tests.

51. Auditor selection endogeneity.

52. Unsupported causal interpretation of the post-SOX indicator.

53. Inconsistent statistical reporting and significance stars.

54. Filing-count discrepancies.

55. Industry shares incorrectly interpreted as industry filing rates.

56. Unvalidated narrative reason classifications.

Create `docs/RESEARCH_AUDIT_TRACKER.csv`.

Include one row for every issue and the following columns:

- issue_id
- category
- original_problem
- original_evidence
- affected_files
- affected_variables
- proposed_correction
- implemented_correction
- validation_method
- validation_result
- status
- remaining_limitation
- additional_data_required
- responsible_party

Allowed status values:

- NOT_STARTED
- IN_PROGRESS
- IMPLEMENTED_UNVERIFIED
- FIXED_AND_VERIFIED
- PARTIALLY_RESOLVED
- BLOCKED_DATA_REQUIRED
- BLOCKED_HUMAN_VALIDATION
- BLOCKED_RESEARCH_DECISION
- NOT_APPLICABLE

Do not mark an issue FIXED_AND_VERIFIED merely because new code has been written.

## 10. Implementation phases

Execute the following phases in dependency order.

### Phase 00 — Original project investigation

Inspect every relevant original script, data source, model, notebook, table, and figure.

Determine:

- How the original research dataset was constructed.
- How the original 7,393 NT 10-K observations were obtained.
- Which records were excluded.
- How the original variables were defined.
- How Trust Score components were constructed.
- How dependent variables were constructed.
- How the original regressions were implemented.
- How machine learning models were implemented.
- How CAR variables were calculated.
- Which outputs can be independently reproduced.
- Which implementation details are missing.

Create a complete original pipeline map.

Preserve historical results separately from corrected results.

### Phase 01 — Environment, inventory, and raw-data validation

Fix the Python environment.

Create the required project structure.

Inspect the existing `scripts/01_inventory.py` before replacing it.

Build or correct the inventory script.

Read the raw data while preserving original values.

Extract NT 10-K observations only.

Generate:

- Original data inventory.
- Variable inventory.
- Missing-value report.
- Duplicate-record report.
- Form-type distribution.
- Date-validation report.
- Source-data checksums.
- Data-quality flags.
- Initial sample construction report.

Preserve all candidate NT 10-K observations.

### Phase 02 — Firm, date, and reporting-period validation

Investigate all identifiers and date variables, including:

- gvkey
- FORM_FKEY
- FILE_DATE
- PE_DATE_NUM
- year
- StatDeadline
- AC_FILE_DATE
- AC_FORM_FKEY
- DelayDays
- datadate

Distinguish fiscal year, reporting-period year, NT notice year, actual filing year, and financial-statement year.

Determine the actual meaning of the original year variable.

Do not deduplicate using gvkey and year alone.

Investigate duplicate firm-report-period records and distinguish duplicate observations from amendments, revisions, or separate events.

Create an event-level identification system.

Use verified CIK and SEC accession numbers where available.

Never fabricate missing identifiers.

### Phase 03 — SEC event reconstruction

Investigate whether each NT notice is matched to the correct annual report.

Match using verified identifiers, reporting periods, form types, and filing dates.

Investigate:

- Incorrect annual-report matches.
- Missing annual reports.
- Unresolved NT notices.
- Historical identifier changes.
- Amendments.
- Transition reports.
- Incomplete population coverage.

Document what can and cannot be established using the existing data.

Prepare SEC collection scripts where necessary.

Do not start substantial external data collection without approval.

Use official SEC documentation for applicable rules and comply with SEC access policies.

### Phase 04 — Deadline and dependent-variable reconstruction

Construct distinct variables for:

- NT notice date.
- Original statutory deadline.
- Applicable extended deadline.
- Actual annual-report filing date.
- Statutory filing delay.
- Post-NT resolution duration.
- Regulatory deadline breach.
- Explicit management commitment date.
- Management commitment breach.
- Right censoring.
- Outcome availability date.

Do not treat 21 days as the statutory extension rule.

Distinguish the ordinary 15-calendar-day annual-report extension from days elapsed after the NT notice.

Calculate historical deadlines using applicable filer categories, regulatory regimes, weekends, holidays, eligibility conditions, and special relief where supported.

Investigate negative delays and extreme delays.

Do not automatically replace them with zero.

Do not create dependent variables using the independent Trust Score.

If legally correct deadlines cannot be established, clearly label provisional outcomes and block claims requiring verified legal deadlines.

### Phase 05 — Financial data and point-in-time validation

Investigate every financial control variable.

Determine whether its value was publicly available at the NT notice date.

A financial reporting-period date is not the same as its public release date.

Do not use future financial information in ex-ante prediction.

Where sufficient data exist, implement timestamp-aware as-of joins.

Where public availability cannot be verified, exclude affected variables from strict prediction models and report the limitation.

Validate:

- ROA.
- ROE, if present.
- Leverage.
- Tobin's Q.
- Firm size.
- Liquidity.
- Financial distress.
- Profitability.
- Auditor variables.
- Industry classifications.
- Other original financial controls.

Check formulas, units, denominators, missingness, negative equity, and extreme values.

Do not silently replace missing financial values with zero.

### Phase 06 — Historical filing behavior

Reconstruct:

- Previous NT 10-K count.
- Previous filing delays.
- Historical reporting discipline.
- First-time versus repeat-filer status.
- Prior deadline breaches.
- Prior explicit commitment fulfillment.
- Historical commitment reliability.
- Available historical record length.

Use only information observable before the current notice.

A prior event's eventual outcome must not enter historical features before that outcome becomes observable.

Separate previous reporting failures from previous commitment failures.

Do not describe incomplete historical coverage as a complete firm history.

### Phase 07 — Narrative preprocessing

Preserve the complete raw narrative.

Create separate cleaned narrative fields.

Handle:

- HTML.
- Whitespace.
- Unicode.
- Formatting artifacts.
- Boilerplate.
- Missing narratives.
- Duplicate text.

Preserve dates, financial amounts, numerical information, negation, conditional expressions, and legally meaningful language.

Create documented, tested preprocessing functions.

### Phase 08 — NLP feature reconstruction

Inspect and reproduce the original NLP methodology where the implementation is recoverable.

Use the financial dictionary where appropriate.

Construct justified features for:

- Financial positive sentiment.
- Financial negative sentiment.
- Uncertainty.
- Linguistic certainty.
- Word count.
- Readability.
- Stated reasons for filing delay.
- Accounting-related problems.
- Audit-related problems.
- Internal-control problems.
- Operational problems.
- External disruptions.
- Management expectations.
- Specific dates.
- Quantitative details.
- Named entities.
- Conditional commitments.
- Progress milestones.
- Verifiable information.
- Narrative specificity.
- Boilerplate language.
- Disclosure transparency-related attributes.

Allow multiple reason categories.

Retain evidence spans and source text for extracted features.

Distinguish unknown, extraction failure, and genuine absence.

Do not invent narrative measurements.

Do not use subsequent filing outcomes to classify the original narrative.

If modern LLMs are used, document model version, training-data limitations, prompt, extraction evidence, and historical contamination risks.

### Phase 09 — Disclosure Trust reconstruction

Investigate the exact original Trust Score formulas and components.

Attempt to reproduce the original score only if its documented implementation is sufficiently recoverable.

Keep historical reproduction separate from corrected measurement.

Do not assume that the previous Trust Score measures actual honesty.

Separate:

- Linguistic certainty.
- Disclosure specificity.
- Verifiability.
- Transparency.
- Problem severity.
- Historical reporting discipline.
- Historical commitment reliability.

Do not use inverse word count as a direct measure of specificity.

Do not assign arbitrary integrity weights.

Do not equate negative news with poor disclosure.

Use separate interpretable features in corrected main analyses.

Any reconstructed composite Trust Score must be identified as provisional until independently validated.

Create a human annotation protocol, coding manual, evidence-based annotation template, and validation plan.

### Phase 10 — Final research dataset

Construct a frozen, event-level research dataset from validated components.

Separate:

- Original variables.
- Verified variables.
- Provisional variables.
- Derived variables.
- Predictors.
- Outcomes.
- Retrospective validation variables.

Create separate eligible samples for econometrics, prediction, survival analysis, and stock market analysis.

Document every exclusion and merge.

Generate a complete sample attrition table.

Maintain a data dictionary with each variable's source, definition, type, formula, units, availability timestamp, and validation status.

### Phase 11 — Descriptive statistics

Reproduce and correct original descriptive analysis.

Generate:

- Sample construction tables.
- Summary statistics.
- Missing-value tables.
- Correlation matrices.
- Annual filing counts.
- Delay distributions.
- Reason distributions.
- Industry distributions.
- Financial-variable distributions.
- Trust-component distributions.
- First-time and repeat-filer comparisons.

Distinguish the industry share of NT notices from an actual industry late-filing rate.

Do not calculate industry filing rates without a valid population denominator.

### Phase 12 — Econometric analysis

Recover the original econometric models and reconstruct defensible specifications.

Implement where appropriate:

- OLS.
- Logistic regression.
- Industry fixed effects.
- Year fixed effects.
- Firm fixed effects.
- Firm-clustered standard errors.
- Calendar dependence adjustments.
- Interaction effects.
- Marginal effects.
- PPML.
- Confidence intervals.
- Robustness tests.
- Appropriate multiple-testing corrections.

Use established statistical libraries.

Validate fixed-effects implementations.

Report model sample sizes and missingness.

Do not interpret log coefficients directly as changes in days.

Do not interpret statistical significance as proof of economic importance.

Do not claim causality from observational regression alone.

### Phase 13 — Survival analysis

Implement filing-resolution analysis where verified observation and censoring information exists.

Consider:

- Kaplan–Meier estimation.
- Cox proportional hazards.
- Discrete-time hazard models.
- Appropriate competing-risk methods.

Validate risk sets, observation windows, censoring, and assumptions.

Do not fabricate observation end dates or unresolved filing events.

### Phase 14 — Machine learning

Reconstruct the original machine learning experiments.

Implement appropriate:

- Dummy baseline.
- Logistic Regression.
- L1-regularized Logistic Regression.
- Random Forest.
- XGBoost.

Add other algorithms only when justified.

Use chronological train, validation, and test splits.

Use rolling or expanding-window validation.

Account for outcome maturity at each prediction cutoff.

Prevent training on future information.

Fit all preprocessing, imputation, scaling, feature selection, and winsorization exclusively within appropriate training folds.

Tune hyperparameters without inspecting the final test outcomes.

Use identical test observations when comparing models.

Perform firm-disjoint sensitivity analysis where feasible.

Record all random seeds, model parameters, and sample identifiers.

### Phase 15 — Incremental information experiments

Construct separate information sets:

B0: Verified financial, auditor, and institutional risk variables.

B1: B0 plus historical filing behavior.

B2: B1 plus explicit management expectations, stated reasons, and relevant structured representations.

B3: B2 plus historical commitment reliability.

B4: B3 plus independently validated narrative characteristics.

B5: Optional contextual text representations with appropriate temporal contamination safeguards.

Compare models using identical evaluation observations.

Separately evaluate:

- B1 versus B0.
- B2 versus B1.
- B3 versus B2.
- B4 versus B3.
- B5 versus B4, where justified.

Distinguish additional information from simply adding more features.

Do not claim that narrative features improve prediction unless supported by actual results and uncertainty estimates.

If a model is blocked by unavailable information, document the limitation rather than inventing a substitute.

### Phase 16 — Model evaluation and explainability

Generate:

- ROC-AUC.
- PR-AUC.
- Accuracy.
- Balanced accuracy.
- Precision.
- Recall.
- F1-score.
- Brier score.
- Log loss.
- Calibration curves.
- Confusion matrices.
- ROC curves.
- Precision-recall curves.
- Outcome prevalence.
- Confidence intervals.
- Paired model comparisons.

Use dependence-aware evaluation where appropriate, including firm-clustered resampling.

Implement and distinguish:

- Impurity-based feature importance.
- Permutation importance.
- SHAP.

Never report negative impurity-based Gini importance.

Do not interpret SHAP values as causal effects.

### Phase 17 — Stock market and event-study reconstruction

Inspect original CAR data and all available return data.

Investigate security identifier matching, trading dates, event timestamps, return models, estimation windows, and sample selection.

Separate:

- Pre-NT information.
- NT announcement.
- Commitment revision.
- Regulatory deadline breach.
- Commitment breach.
- Actual annual-report release.

Investigate overlapping event windows.

Reconstruct market-adjusted and factor-adjusted returns where underlying data are available.

Document all missing return and factor data.

Do not claim to have independently reconstructed archived CAR values if the original daily returns are unavailable.

Do not interpret long-window significance as evidence of delayed investor attention without a corresponding identification test.

Use the same verified feature definitions across all research datasets.

### Phase 18 — Robustness and sensitivity analysis

Implement justified robustness checks for:

- Alternative outcome definitions.
- First-time versus repeat filers.
- Different historical annual-report forms.
- Historical regulatory regimes.
- Crisis periods.
- Extreme delay observations.
- Alternative financial control specifications.
- Alternative narrative features.
- Missing-data treatment.
- Alternative estimators.
- Alternative temporal splits.
- Firm-level dependence.
- Market event windows.
- Multiple testing.

Document which tests were prespecified and which are exploratory.

Never select specifications solely because they produce favorable results.

### Phase 19 — Tables, figures, and final outputs

Inventory every original research table and figure.

Reproduce valid original outputs and regenerate corrected equivalents.

Generate publication-quality tables and figures programmatically.

Include:

- Verified sample sizes.
- Model estimates.
- Standard errors.
- Confidence intervals.
- P-values.
- Correct significance stars.
- Variable definitions.
- Model specifications.
- Source-data versions.

Save machine-readable outputs alongside presentation-ready outputs.

Do not manually alter empirical results.

Where an original table or figure cannot be reproduced, document the exact reason.

## 11. Mandatory documentation

Create and maintain:

`docs/MASTER_PLAN.md`

`docs/ORIGINAL_PIPELINE_AUDIT.md`

`docs/RESEARCH_AUDIT_TRACKER.csv`

`docs/DATA_DICTIONARY.csv`

`docs/MISSING_DATA_REPORT.md`

`docs/RESEARCH_DECISIONS.md`

`docs/METHODOLOGY.md`

`docs/HUMAN_VALIDATION_PROTOCOL.md`

`docs/SAMPLE_CONSTRUCTION.md`

`docs/MODEL_REGISTRY.csv`

`docs/VALIDATION_REPORT.md`

`docs/CHANGELOG.md`

`docs/PROJECT_STATUS.md`

`README.md`

Every document must reflect the actual project state.

Do not write documentation claiming that an analysis has been completed when it has not been executed.

## 12. Testing requirements

Create automated tests for:

- NT 10-K filtering.
- Raw-data preservation.
- Date parsing.
- Year-variable definitions.
- Event identifiers.
- Duplicate handling.
- Merge cardinality.
- Deadline construction.
- Outcome construction.
- Historical information availability.
- Future-information leakage.
- Censoring.
- NLP extraction.
- Numerical feature construction.
- Chronological train-test splitting.
- Training-only preprocessing.
- Model evaluation.
- Regression output consistency.
- Table and figure reproducibility.

Use synthetic fixtures only for software unit tests.

Never include synthetic observations in empirical research datasets.

Execute tests and resolve failures.

Maintain a validation report with actual test results.

## 13. Master execution pipeline

Create `run_pipeline.ps1`.

It must:

1. Identify the verified Python interpreter.
2. Validate necessary inputs.
3. Execute scripts in dependency order.
4. Record logs.
5. Detect failed scripts.
6. Stop dependent stages when a mandatory validation gate fails.
7. Prevent stale outputs from being misidentified as current results.
8. Generate a reproducibility manifest.
9. Report completed, skipped, failed, and blocked phases.

The reproducibility manifest must record data hashes, code version, package versions, configuration, random seeds, and output locations.

The complete feasible pipeline should be executable from the project root with a documented PowerShell command.

## 14. Strict scientific integrity rules

Never:

- Fabricate data.
- Fabricate research results.
- Fabricate citations.
- Fabricate SEC identifiers.
- Fabricate legal filing deadlines.
- Fabricate missing return data.
- Manipulate p-values.
- Manipulate significance stars.
- Select models to manufacture favorable results.
- Hide failed experiments.
- Silently discard observations.
- Use future information in historical prediction.
- Treat unverified predictions as ground truth.
- Claim causation without valid identification.
- Equate disclosure characteristics with actual managerial honesty.
- Include NT 10-Q in the analytical sample.
- Change the original research topic without approval.

A negative result, insignificant result, or absence of predictive improvement is scientifically acceptable.

A fabricated positive result is not acceptable.

## 15. Autonomous execution permissions

You are authorized to perform routine project-local work, including:

- Creating folders.
- Creating and editing files.
- Installing project-specific dependencies.
- Running PowerShell commands.
- Running Python scripts.
- Debugging.
- Running tests.
- Generating documentation.
- Generating validated research outputs.

Do not ask me to manually create individual files or folders.

Do not request approval for routine implementation decisions.

However, pause for approval before:

- Changing the fundamental research question.
- Making substantive unsupported economic assumptions.
- Collecting substantial new external datasets.
- Using paid APIs.
- Transmitting licensed research data externally.
- Modifying the original project.
- Publishing or pushing anything to GitHub.
- Making irreversible system-level changes.
- Declaring unvalidated scientific conclusions established.

Do not request new data from my finance professor during the initial reconstruction.

Use the existing materials first.

If one research phase is blocked, document the blocker and continue with other independent tasks.

Do not bypass mandatory scientific validation gates.

## 16. Persistent project management

Maintain `docs/PROJECT_STATUS.md` throughout implementation.

After each phase, record:

- Phase name.
- Tasks completed.
- Files created.
- Scripts executed.
- Tests passed.
- Tests failed.
- Verified findings.
- Audit issues addressed.
- Remaining limitations.
- Additional data required.
- Next executable task.

If your context window becomes insufficient, save the complete implementation checkpoint before stopping.

A future Codex session must be able to continue the project by reading AGENTS.md, MASTER_PLAN.md, PROJECT_STATUS.md, and the audit tracker.

Do not repeat completed work unnecessarily.

## 17. Definition of completion

The project is complete only when:

- The Python environment is functional.
- The original raw data are preserved.
- The research population is restricted to NT 10-K.
- The codebase is organized and modular.
- All feasible research scripts are implemented.
- Actual tests have been executed.
- Every one of the 56 audit issues has a documented disposition.
- Available original analyses have been reproduced or their failure documented.
- Corrected analyses have been executed wherever valid inputs exist.
- Tables and figures are generated automatically.
- All unresolved data and scientific-validation requirements are documented.
- The complete feasible pipeline can be independently reproduced.

Do not describe a partially implemented or scientifically blocked project as fully complete.

## 18. Start execution now

Begin with the following tasks:

1. Inspect the current workspace.
2. Locate the original project and reference documents.
3. Inspect the existing raw datasets.
4. Diagnose the Python environment.
5. Establish a functional project-specific virtual environment.
6. Create the required project architecture.
7. Create AGENTS.md and MASTER_PLAN.md.
8. Create the complete 56-issue audit tracker.
9. Reconstruct and execute the initial data inventory.
10. Validate the NT 10-K sample.
11. Proceed with subsequent independent phases in dependency order.

Do not stop after presenting a plan.

Perform the authorized implementation directly, test actual code, investigate errors, and continue until all feasible tasks are completed or a genuine blocker is reached.

At the end of each major phase, provide a concise report of what was actually executed, verified results, unresolved problems, and the next phase.

Start now.