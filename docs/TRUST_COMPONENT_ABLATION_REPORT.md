# What changes when each component enters?

M1 is the primary candidate throughout. The historical ridge composite comparison on 406 records gives an AUC of 0.5863 versus 0.5939 without the score. The paired change is -0.00751 [-0.02647, +0.01088]. Both include prior counts, history span, prior mean delay and structured cues. The requested financial benchmark remains blocked.

|Added domain|Four matched changes|
|---|---|
|TIMELINESS|M0 → M6, M5 → M4, M7 → M3, M2 → M1|
|CREDIBILITY|M0 → M5, M6 → M4, M7 → M2, M3 → M1|
|INTEGRITY|M0 → M7, M5 → M2, M6 → M3, M4 → M1|

[Table 7](../output/final/exhibits/T07.csv) contains 12 additions × 12 learners × two representations × four metrics. A change is the larger set minus its reference. The two score constructions differ. The composite changes the weight on retained components. The separate-term comparison gives each term a fitted coefficient. Separate variables change ridge AUC by +0.00099 [-0.02199, +0.02327]. Regularization can redistribute influence across correlated predictors. No difference identifies an intervention.

**History overlap.** The stronger matched analogue includes T explicitly before M1 enters. Adding M1 changes ROC AUC by +0.00137 [-0.00040, +0.00306] and log loss by -0.00010 [-0.00052, +0.00032]. Adding C and I separately changes ROC AUC by +0.00303 [-0.00086, +0.00764]. Lower log loss is favorable. Once T is present, entering the linear composite chiefly constrains the residual C and I contributions. Differences in penalty geometry remain. These tests provide little evidence of incremental information.

[Separate regression changes](../output/audit/primary/econ_nested.csv), [joint tests](../output/audit/primary/econ_joint.csv) and [case diagnostics](PRIMARY_ECON.md) test different questions. The strong pooled association does not translate into a reliable forecast gain. Equal weights remain the proposed main measure even where fitted components or principal components rank higher.

[Tables and figures](../output/final/exhibits/index.html) · [Audit](FINAL_RESEARCH_AUDIT.md)
