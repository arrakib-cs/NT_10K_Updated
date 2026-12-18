# Decisions and open research questions

**Version note.** Update for the evaluation release. The research question concerns incremental predictive information after accounting for known risk and structured notice content. P2 B4 versus B3 is the proposed primary contrast. Public retrieval has since occurred. See the verification report and release manifest.

## Corrections adopted for this reconstruction

1. The target population remains NT 10-K notices. The visible universe is a vendor-merged, matched subset. Preserve all original strings, even blanks and apparent inconsistencies. Use issuer-period and notice day for review. An internal record key does not certify an SEC event.
2. Reproduce questionable historical selections, Trust arithmetic, timing thresholds, row shuffles and random splits only under output/historical. Recoverability differs from validity. Never feed these scores into new estimates. Unexplained historical differences include XGBoost and the multiple incompatible versions of Trust and manuscript tables.
3. Keep the original analytical question about disclosure and delay. For diagnostics use an explicit proxy for the supplied delay exceeding 15 days. Do not label this an independently verified statutory breach. The historical 21-day cutoff is distributional. Negative values stay visible. No record with a conflicting negative label enters the exploratory classifiers. Unresolved filings outside this dataset could change every result.
4. The 199 negative records and the 89 extreme delays warrant an accession-based audit. An issuer observed across regulatory changes cannot be assigned a historical category from current status. Industry and auditor labels are not exogenous treatments. No causal or post-SOX claim is supported.
5. Exclude financial controls from new temporal prediction until public versions can be demonstrated. Include prior observed histories with maturity filters. Predictive comparisons H, HS and HSN are preliminary tests of incremental structure and language. Firm-cluster uncertainty is conditional on fitted models and this resolved subsample. Changes in AUC, probability loss and calibration can disagree.
6. The brief specifies comparison families and diagnostics. No independently time-stamped preregistration was supplied. Cohort rules, windows, algorithms and sensitivities in this rebuild are exploratory. Retain the original hypothesis even if additional text contributes little. No selective significance reporting. See [methods](METHODOLOGY.md) and [ML](ML.md).
7. The annual issuer-year universe, validated outcome clock, release vintages and human judgments are separate gates. An absent promised date, an unreadable narrative and a failed extraction are different states. A new input does not automatically lift a gate. Document provenance, adjudicate evidence, add checks and update the input version deliberately.

## Prior research and possible extensions

The supplied review is a research map. Its 112 entries have not all been independently verified. These three direct comparisons bound the novelty claim.

|Study|Overlap|What remains to establish|
|---|---|---|
|[Impink et al., Review of Accounting Studies (2012)](https://link.springer.com/article/10.1007/s11142-011-9172-5)|Annual filing timeliness under accelerated filing and internal-control requirements|The definition of late reporting changes with the filing regime. Reconcile historical eligibility first.|
|[Cao et al., International Journal of Accounting Information Systems (2010)](https://doi.org/10.1016/j.accinf.2010.07.010)|Reason categories and market response to late filings|A reason hit alone cannot separate disclosure detail from the severity of the underlying problem.|
|[Bartov and Konchitchki, Accounting Horizons (2017)](https://doi.org/10.2308/acch-51887)|SEC grace-period intentions and capital-market consequences|A grace-period representation differs from a voluntary calendar promise, subsequent revision and fulfillment history.|

A future investigation could compare reliability of specific prior, adjudicated commitments with prior reporting delays on identical later events. Establish the promise date, qualifications, evidence, subsequent revisions, outcome date, observation horizon and exposure count before testing B3 against B2. Censoring and delisting need explicit handling. The next comparison would add independently annotated attributes. A contribution requires replicated evidence on incremental information or a well-estimated null. Algorithm choice and an unverified novelty assertion are insufficient. No such extension is presented as completed.

The research team must decide whether and how to collect a full SEC universe, preregister a primary test, obtain authorized market and release vintages, and assign independent coders. No bulk download, paid call, private-data transfer, professor contact or publication occurred.
