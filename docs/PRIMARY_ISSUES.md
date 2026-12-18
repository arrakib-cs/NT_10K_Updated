# Additional scientific issues

The original [56-item ledger](RESEARCH_AUDIT_TRACKER.csv) is preserved. Additional findings have separate identifiers.

|Issue and cause|Threat|Correction and evidence|Remaining limitation|Disposition|
|---|---|---|---|---|
|P01. A market file and the historical research series have different component and missingness rules.|Substituting the market series changes the construct.|Isolated both. The [arithmetic check](../output/final/exhibits/archive_rules.csv) recovers all 7,393 market values with the available mean over four possible terms.|Original component generators and linked historical source versions are missing.|PARTIALLY_RESOLVED|
|P02. Firm means include later T updated by the current outcome.|Within estimates can reverse mechanically.|Earlier-only T construction and [feedback check](../output/audit/primary/econ_feedback.csv) covering 2,277 transitions, with a comparison excluding T.|A defensible dynamic specification needs longer independent histories and identifying assumptions.|BLOCKED_RESEARCH_DECISION|
|P03. Complete M1 requires past observable experience.|The 406 complete records select a different forecast distribution.|Re-scored fixed earlier forecasts on [the same rows and exclusions](../output/final/exhibits/common_cohort.csv).|Coverage outside this matched sample and performance in a genuinely new cohort are unknown.|PARTIALLY_RESOLVED|

[Tables and figures](../output/final/exhibits/index.html) · [Audit](FINAL_RESEARCH_AUDIT.md)
