# NT 10-K | Reporting V2

## Classification thresholds

Model and selection summaries show the default classification results at 0.5. The development-selected cutoff is a separate reference value. In decisions.csv, policy identifies the decision rule and classification_metrics_threshold gives the actual cutoff applied on that row. A development row uses development_selected_threshold. The two rules can coincide. Compare the same model across both rows using the Decisions sheets in ALL_ML_RESULTS and Calibration_Results. Validation and legacy replay metrics use 0.5.

Classify as positive when predicted probability is at least the applied cutoff. This applies to the confusion matrix, accuracy, balanced accuracy, precision, recall, specificity, F1, MCC and NPV where reported. If no notices are flagged, the model summary records precision as zero and the decision table leaves it undefined. ROC area, PR area, average precision, log loss, Brier score and calibration use probabilities. Review-budget measures follow their own ranking rules.


Start with 01 and the manuscript in 15. The master workbook under 13 presents the principal results. Review 02 and 03 for provisional endpoints, 10–12 for prediction and inference, 16 for the evidence guide and 17 for verification. Every evaluation cohort was previously inspected. No legal, independent human or prospective validation is claimed.

For public verification extract verify.py, then run Python with verify.py and the ZIP path. It uses standard-library checks on inventories, nested Office files, grouped loss, Brier and concordance sums, paired differences and test evidence. It cannot authenticate raw data or reconstruct cluster membership. INVENTORY.csv covers all payload files before the inventory. SHA256.json covers the inventory and payload.

See 16_Reproducibility/Reporting_instructions.md for the reporting-only command. The source archives without the V2 suffix are preserved as inputs. This revision changes reporting labels only.
