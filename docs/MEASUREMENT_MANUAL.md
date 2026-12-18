# Human measurement supplement

This supplement accompanies the [20-label coding manual and release process](HUMAN_VALIDATION_PROTOCOL.md). The signed manual controls the coding schema. Preserve this supplement’s hash as well. Only the reader section below and the independent-reader material in the main protocol may accompany a reader’s own local packet.

## For independent readers

Read the whole explanation and compare clean wording with the source. Use the smallest passage that preserves the actor, qualification, action and time link. If a noncontiguous passage matters, record its second part and location in notes. Code every label independently. Use 1 for supported, 0 for assessed absence and U with an explanation for ambiguity or missing evidence. Never consult later reports, other raters, forecast outputs or the coding key. Keep all work private.

These short teaching examples are invented language, excluded from research records.

|Language|Coding decision|
|---|---|
|“The reconciliation of warranty reserves remains incomplete following migration to the new ledger.”|A concrete accounting issue and an outstanding step are identified. Evaluate the system change separately. Do not infer materiality.|
|“We need additional time to finalize our report.”|A request for more time alone does not establish a specific cause, responsible person or concrete deliverable.|
|“The audit committee completed its review of the acquisition valuation.”|A named actor and completed milestone are supported. A cause of delay requires a stated connection to the delay.|
|“Management will file the annual report by April 19, 2024.”|Assuming a preceding notice, no qualification and no conflicting context, code an undertaking, filing expectation and calendar target. Record the ISO target date and the linkage.|
|“We hope to file within the extension period, pending clearance.”|Record expectation, relative timing and qualification. A hope alone is insufficient for an undertaking or an exact date.|
|“We do not expect to file by April 19, 2024.”|Record a negative dated expectation. The denied date cannot serve as an unconditional undertaking.|
|“The fiscal year ended December 31, 2023.”|A reporting date alone gives no filing target.|
|“We previously anticipated April 15. We may need longer.”|Preserve both parts and flag the uncertainty. Do not create a new target, revision date or actual fulfillment decision.|
|“See the attached discussion.” with attachment missing|Use U for evidence dependent on that attachment. Provide the reason.|
|“The tax team reconciled the difference in Note 8.”|Identify the possible record and documented task. Verifiability concerns the availability of a check. Do not use later evidence to decide whether it proved true.|

## Coordinator only

The existing 60-case calibration draw remains unchanged. Give Reader A and Reader B their respective [A](../output/audit/pilot/pilot_coder_a.html) and [B](../output/audit/pilot/pilot_coder_b.html) files through authorized local access. Preserve their independent exports. A third person adjudicates after both are locked. Record disagreements, scope, date and offset errors, missing evidence and changes to the manual. Check role independence and access records. Attestation cannot establish these facts by itself.

### Held-out design proposal

The sampling file proposal.csv is private. It is a reproducible feasibility draw only. The pipeline creates no validation packet from the proposal. Never give readers any sample strata, weights, cues, mappings or outcome data. Near-identical texts beyond exact component grouping need an independent review for overlap before a lock. If this reveals material cross-partition contamination, redesign and rehash the sampling frame before opening validation. Never transfer pilot ratings to validation.

Use the held-out connected components from the original allocation. A component connects a supplied firm or an identical usable text. Assign each component to the highest-priority screen found in it, breaking ties by earliest five-year band and blind identifier. Priority runs from unusable through negative or conditional, dated, relative, other expectation and no predicate. Cross this screen with the selected five-year band. The sampling unit is the component. Select up to two components per stratum initially, then allocate remaining slots by the largest square root of population component count divided by the next sample count. Cap at each stratum size. Use the project seed to rank components uniformly within strata and make a second uniform draw of one notice per selected component.

For stratum h with N components, n draws and m records in the selected component, notice inclusion probability equals n / (N × m). Weight by its reciprocal. The estimand pertains to the reserved source records conditional on that partition. It excludes the calibration pool, and cannot represent the entire SEC population. Review [allocation](../output/audit/measurement/design.csv) and [coverage](../output/audit/measurement/strata.csv) by length, industry, observed prior notices, issue screen, year band, boilerplate and size before locking. These are marginal checks, without guaranteed coverage of every crossing. Size uses only reviewed prior log USD assets, grouped at $100 million and $1 billion as design conventions. Missing vintages are unverified. Current or undated vendor assets cannot establish historical size balance. If size coverage is required, recover prior vintages and redesign before approval.

### Precision and power

The initial 385-component draw illustrates a workload for one common proportion. With independent equal-probability observations, a normal 95% half-width of .05 at p = .5 requires ceiling(1.96² × .25 / .05²) = 385. Actual weights, positive-class frequency, abstention and design effects can substantially reduce effective sample size. This is **not** assurance of .05 precision for recall, precision, kappa or any subgroup. The [precision grid](../output/audit/measurement/precision.csv) divides the independent requirement by assumed denominator share and .90 usability, then inflates by the indicated design effect before rounding upward. Shares and design effects are hypothetical. Evaluate recall among adjudicated positives and precision among predicted positives. A rare target can make the entire reserved frame inadequate.

The [power grid](../output/audit/measurement/power.csv) searches independent binomial denominators in ascending order. For each null success rate, choose the smallest integer cutoff whose upper-tail probability is at most alpha. Show the first sample size with at least .80 power at the alternative. Use nominal .05 and Bonferroni .05 divided by the number of coding labels as illustrations. Discreteness can make power decrease at the next denominator. These scenarios set no scientific release criteria. Simulate the actual weighted design with justified error rates before a final lock. Do not equate enriched pilot frequencies with population prevalence.

### Lock, evidence and errors

After independent review, preserve the approved sampling frame, code and proposal hashes, error tolerances, weighting scheme, timing, manual versions and adjudication plan with the authorization. The plan.json contract and local input locations are in the main protocol. If the proposal is approved without change, the coordinator uses the blind IDs in proposal.csv. The pilot stage releases two separate validation interfaces only for a valid, locked plan. No procedure authorizes independent coding by the research software.

For an attested release on exactly the proposed draw, accuracy.csv reports inverse-probability weighted reader agreement, kappa, assessability, and directional precision, recall and F1. Only the adjudication comparison evaluates machine performance. Reader-to-reader directional metrics use the second reader as a convention. Unknowns do not count as absences. The scorer reports joint positive counts, exact spans, common positive target dates with exact agreement and average best character intersection-over-union with any corresponding machine span. These span and date diagnostics are unweighted and conditional on joint positives. Multiple proposed spans can inflate best overlap. Check missed positives and extra detections separately. Private annotation_errors.csv flags abstentions, false positives, false negatives and wrong dates for review. The main workflow retains both independent sheets, adjudication and disagreements.

The 999 paired replicates redraw selected components with replacement inside each stratum, preserving weights and using the same draws across outcomes. Percentile bounds are descriptive and pointwise. Suppress bounds for constant replicates or fewer than 95% finite draws. They cannot recover within-component variability from one observation, address one-component strata, or guarantee finite-population coverage. Inspect weight concentration and sparse cells before formal inference. Compare agreement across periods, sectors, lengths and issue classes where support permits. If the approved draw differs, the weighted routine emits empty tables until an appropriate estimator is reviewed. No metric or released sheet automatically validates disclosure trust.
