# Disclosure evidence codebook 2.0.0

Read only the assigned notice text and notice date. Do not search for the issuer. Preserve the meaning of negation, uncertainty, alternatives and revisions. Identify the delayed annual report, the specific obstacle and who is doing what. Do not assume a stated fact is true. Do not infer intent or moral character. Treat a conditional or negative plan as potentially clear. Confidence, distress, tone and length earn no points by themselves. Ignore statutory boilerplate when rating voluntary plans.

## How to rate

Each row has four independent checks separated by commas. Award 0.25 for each distinct check supported by this notice. Use the examples as illustrative readings under the stated circumstances. They are synthetic, abbreviated and never training labels. The full context governs. Enter 0 only for an applicable item in readable text with none of its checks supported. Use M for missing evidence or irreducible ambiguity, NA for a demonstrably inapplicable item, and U for an unusable narrative. Explain any exception. Never convert those codes to zero. No partial averages. Provide an exact contiguous excerpt for every positive item and notes for unresolved cases. A negative piece of news may support all four checks.

|Item|Four observable checks|
|---|---|
|C1 Claim clarity|Expresses a filing position, identifies whose position, identifies the report, states an interpretable horizon|
|C2 Relevant factual specificity|Identifies affected work, specifies issue subtype, anchors the issue to an entity or date or magnitude, quantifies the affected exposure|
|C3 Verifiability|Names an externally checkable task and object, attributes responsibility for an action, supplies a target date, identifies a dated or quantified milestone|
|C4 Internal consistency|Explains how cause connects to work, maintains a coherent actor and task, reconciles completed with unfinished work, reconciles a filing horizon with the work stated|
|C5 Appropriate uncertainty|Acknowledges a material limit, identifies a dependency, specifies what resolves it, states how the condition affects filing|
|I1 Obstacle|Names affected work, states a cause, gives the precise cause subtype, links cause to inability to file|
|I2 Accountability|Identifies a role or organization, assigns an action, identifies the action's object, states the responsible party's stage|
|I3 Remediation|Names a corrective step, identifies what it addresses, assigns the repair to a party, states the repair's status|
|I4 Progress|States remaining work, identifies a stage reached, identifies the task at that stage, specifies the next task|
|I5 Material completeness|States reason, identifies accountable action on it, reports work status, identifies the annual filing consequence|

## Illustrative anchors

Examples assume the item applies. Ellipses abbreviate unrelated language. For C4 assess at least two comparable propositions. An unexplained conflict requires M and a note. Score a clear reconciliation from the surviving statement. For C5 use NA only if uncertainty is explicitly immaterial to a resolved step. For I3 use NA only with positive evidence that no action was necessary. An omission in an applicable context is absence. Missing pages imply M.

|Item|0|0.25|0.50|0.75|1.00|
|---|---|---|---|---|---|
|C1|Additional time.|Filing is expected.|We expect to file.|We expect to file the 10-K.|We cannot file the 10-K before May 8.|
|C2|Certain matters.|An audit issue.|Inventory valuation issue.|March 4 inventory valuation issue.|Inventory error covers 18 accounts.|
|C3|Things continue.|Testing inventory.|Auditors are testing inventory.|Auditors test inventory and target filing May 4.|Auditors tested 12 sites and target filing May 4.|
|C4|Register closed. Weather improved.|A data gap requires testing.|Our auditors test because records were missing.|Our auditors tested restored records and still need two missing ledgers.|Our auditors tested restored records and need two ledgers by May 3 for filing May 5.|
|C5|Soon.|Timing is uncertain.|Timing depends on an unresolved audit.|Timing is uncertain until auditors sign their report.|We cannot file until auditors sign their report.|
|I1|More time.|The audit.|Because of audit work.|Because of inventory testing.|Inventory testing prevents filing.|
|I2|Work continues.|The controller.|The controller reconciles.|The controller reconciles inventory.|The controller completed inventory reconciliation.|
|I3|No details.|Reconciliation planned.|Reconcile inventory.|Controller will reconcile inventory.|Controller has begun reconciling inventory.|
|I4|Working diligently.|Work remains.|First phase complete, work remains.|Testing complete, more work remains.|Testing complete, next reconcile balances.|
|I5|A delay.|Due to audit.|Due to audit, controller checks balances.|Due to audit, controller is finishing checks of balances.|Due to audit, controller is finishing checks of balances before filing the 10-K.|

## Binary fields and claims

Enter 1, 0, M, NA or U for each binary item. Plan means an affirmative filing expectation or commitment, including a contingent plan. Explicit means a voluntary undertaking to file. A statutory representation alone is insufficient. Conditional means the filing depends on an identified event. Denial includes withdrawal or negated filing. Actor requires an identifiable responsible role performing work. Remedy requires an action addressing the obstacle. Specific means a particular affected accounting or operational issue. Severity flags a stated serious problem independently of quality. Code the latest explicitly reconciled position. Use M for unresolved conflicting positions. In notes record each filing clause separately with its verb, date or interval, conditions and supersession. Never convert relative periods without an authenticated anchor. Do not infer satisfaction from statements about anticipated work.

## Separate historical review team only

T1 counts timely original annual filings per verified prior obligation. T2 counts original annual filings within the verified conditional extension per eligible extension. T3 counts timely fulfillment per adjudicated voluntary date with observed resolution. These are rates, not ordinal text ratings. Do not rate them in this exercise. Historical review uses a separate team with underlying records and dates.
