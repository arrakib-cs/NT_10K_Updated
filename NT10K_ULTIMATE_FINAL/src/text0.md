@executive|Judging the evidence|Professor briefing
The updated study supports a narrower claim than the original draft. Lower scores accompany longer delays in the historical pooled data. Within the same firm, the provisional outcome moves in the opposite direction. Adding the primary score to a model that already reads the notice and its filing history does not improve probability accuracy.
|Evidence|Result|Interpretation
|Matched test|222 notices, 133 firms|Previously inspected
|Composite vs basic|AUC +0.0353|Interval crosses zero
|Beyond text and history|Loss +0.00055|No demonstrated gain
|Short-window return|443 matched events|Score gradient uncertain
The score retains equal weights. It measures observable disclosure attributes and prior filing reliability. Independent readers have yet to establish how well those attributes represent the intended constructs.
!Review priorities are the outcome definition, missing histories and disclosure evidence. External confirmation requires a locked protocol and a new cohort.
@opening|When Firms Fail to File on Time|Abdur Rahman Rakib   /   Research manuscript
+Disclosure Trust and Machine Learning Prediction of 10-K Filing Delays
A late-filing notice gives investors a reason to revise expectations before the annual report arrives. Can the explanation and the firm’s filing record distinguish a brief delay from a prolonged one? We examine 7,460 annual notices from 2000–2024. The historical outcome labelled as extension failure identifies the upper quartile of delays. We preserve that measure and separately reconstruct a conditional filing clock.
Among 2,283 screened notices with all components, higher scores predict lower provisional lateness in pooled regressions. The coefficient reverses in repeat-firm comparisons. Freezing the historical component greatly attenuates the within-firm estimate.
In a chronological evaluation of 222 notices, adding the equal-weight score to structured controls raises ROC area from 0.553 to 0.588. The paired interval includes zero. With history and text already present, adding the score slightly increases log loss. Supplied market returns show an average decline around notices, with uncertain differences by reconstructed score.
!Exploratory evidence. Keywords include disclosure specificity, reporting reliability, annual filings and forecast calibration.
@motivation|What does a late notice reveal?|01   /   Introduction
Delay creates two distinct information problems. A missing report makes valuation harder. At the same time, the explanation can reveal why the report is unavailable. An unresolved accounting estimate may take longer to clear than a scheduling conflict even when managers describe both with equal care. A long explanation can therefore indicate a difficult problem, a serious attempt to inform investors, or both.
Consider two firms that expect to finish within the permitted period. One names unfinished work and its responsible team. The other repeats a general expectation. The former supplies more facts a reader can check. Yet its problem may be the more consequential one. A valid test must let severity work against the favorable interpretation of detail.
We condition on the decision to file an annual notice. This changes the empirical question. We ask how quickly a disclosed delay resolves and whether the notice improves forecasts beyond public filing history. The design cannot explain which firms in the economy will miss an ordinary deadline.
The contribution is to hold the observations, controls and score weights fixed while changing the historical information behind the score. A second comparison asks how much information remains once a flexible text representation can use the same words directly.
@literature|Evidence and competing mechanisms|02   /   Prior research
Dee, Hillison and Pacini (2010) examine market reactions to explanations for late annual filings. Cao et al. (2010) distinguish information systems and accounting issues. Both motivate separating the type of problem from the specificity with which the firm describes it. Our primary endpoint is subsequent filing relative to a conditional date. Returns supply a separate test.
Bartov and Konchitchki (2017) connect late notices, regulatory deadlines and capital-market consequences. This study shares their interest in whether firms can resolve a delay. Its narrower contribution is the paired comparison of an explicit historical reliability ratio with a count penalty and with information already available in the disclosure.
Impink et al. (2012) examine changing filing requirements and reporting timeliness. A fixed statutory interval imposed across years would mix changes in regulation with changes in reporting ability. A historical status screen reduces that risk but leaves unresolved filer classifications.
Ahn (2026, working paper) investigates subsequent correction disclosures using Form NT narratives. A filing-time outcome differs from a correction indicator. The overlap in text and population limits claims of priority. The strongest novelty claim here concerns measurement and controlled comparisons.
@theory|Why disclosure and history might matter|03   /   Constructs and hypotheses
Rogers and Stocken (2005) relate forecast credibility to incentives and detectability. A verifiable milestone may allow readers to assess progress later. Hope, Hu and Lu (2016) show why specificity merits study in a different disclosure setting. An annual notice offers a short, partly standardized text in which even a precise date can refer to unrelated work.
H1 predicts longer and more severe delays for lower scores. The historical test uses log delay and above-quartile severity. The scientific sensitivity uses provisional conditional lateness. Repeated observations allow an additional test of whether changes within a firm follow the same direction.
H2 predicts that a history of resolving eligible prior delays adds information beyond frequency. H3 predicts incremental probability accuracy from including the full index after accounting for history and text. A smaller paired log loss is the criterion for H3.
H4 predicts less negative abnormal returns for higher scores. Problem severity can produce the reverse pattern if informative explanations reveal costly difficulties. The window and security link are therefore part of the hypothesis test.
We treat these hypotheses as retrospective. Repeated inspection of the historical cohorts prevents prospective inference.
@sample|From source records to estimation|04   /   Data and eligibility
|Selection|Notices|Firms
|Annual source|7,460|2,522
|Archived panel|7,393|2,522
|Nine controls|7,199|2,477
|Six controls and industry|7,198|2,474
|Scientific screen|5,861|2,096
|Complete score|2,283|938
The archive drops 24 missing texts and 43 additional firm-year rows. The current master retains all annual source keys. The two control routes overlap on 7,166 observations. The nine-control route uniquely includes 33 observations and the six-control industry route uniquely includes 32. The reported 7,165 requires a further restriction that has not been documented.
The scientific screen branches directly from the annual source. It checks the linked report, supported term, date order, relief risk, SEC conflict, notice timing and the conditional filing representation. Applying the text checks then costs 2,226 cases. Missing usable history costs 1,352 more.
!Table 1. Parallel filters, 2000–2024. A positive outcome requires resolved timing. Selection on an observed filing can remove long unresolved spells.
@data|Preserving values and issuer identities|04A   /   Source audit
The master references the immutable 19,039-row file. Its 11,579 quarterly notices never enter estimation. A source key is the one-based record position after the CSV header. The retained historical panel has a unique firm-year key. We join that panel through its disposition ledger and check notice and period dates. Only the historical bridge relies on uniqueness at this level.
All 95 fields are present in the 151-column professor panel. Of 702,335 compared cells, 642,525 agree literally. The other 59,810 are numeric representations agreeing within absolute and relative tolerances of 10⁻¹². Retaining original strings avoids reliance on that tolerance.
Every source annual row lies in the requested years. The supplied filer flag is binary throughout. No transition, blank CUSIP or observed financial SIC appears. Upstream exclusions cannot be inferred from a delivered extract. The French mapping reproduces the labels where SIC is usable. The original labels classify 34 missing codes as Other, including 33 archived cases.
Security identifiers cross firm boundaries on 15 records. Five firms change names. Historical ownership and security histories require independent evidence before event-level attribution.
@clock|Three meanings of delay|05   /   Outcome construction
The supplied delay dummy agrees with positive delay on every archived observation. The median is 15 days. The upper quartile is 21 days. The archived exceed_ext variable exactly identifies 1,839 delays above 21 days. Calling that outcome a breach would confuse a distributional cutoff with a filing rule.
|Archived notices|Within adjusted|Beyond adjusted
|Within nominal|3,808|0
|Beyond nominal|1,214|2,371
We roll the supplied ordinary date to a business day, add 15 calendar days, then roll the conditional end. We compare the supplied original report date with this end, counting equality as within. A notice representation alone cannot establish eligibility. The schedule, relief, amendments and actual report identity require case-level review.
The comparison describes a calendar change on 7,393 records. It includes records outside the scientific screen. The alternative inferred schedule changes 1,629 nominal classifications here and 1,643 across all annual rows. Neither transition reproduces an undocumented count of 1,647 or 334.
!Table 2. Dates are provisional. Signed outcomes and competing exits remain unobserved. See SEC staff interpretations of Rules 12b-25 and 0-3.
@sec|What the filing evidence establishes|05A   /   Verification
The broader discovery frame contains 41,073 notices. There are 4,943 without an original candidate and 1,351 with an original candidate outside the mechanical pair screen. Missing candidates can reflect an incomplete search, changes in identity, an exit, or an outstanding obligation. No event is coded as permanent nonfiling on this basis.
The 385-case probability review covers 847 stored objects. It yields 279 candidate pairs and flags amendments in 96 cases. A prior supplement adds 12 documents. A further eight documents cover four development notices selected by a fixed hash within the missing-C stratum. All eight headers aligned. We retain this convenience diagnostic separately from the probability design.
An independent reviewer should confirm the reporting entity and period, identify the first annual report and inspect each amendment. Record the applicable rule, filer category at that date, ordinary deadline, representation, relief, actual filing and a documented observation end. Trace possible exits to contemporaneous filings. Require a second reader for disagreements.
The new header flag joins the master by source key. It cannot create a score, move a screen or establish a legal conclusion.
@finance|Which controls were observable?|06   /   Accounting information
Track A uses supplied lagged values where available and the audit indicator. Track B retains current-year ROA1, R&D, Tobin’s Q, leverage, cash, capital expenditure, log assets, Big Four and firm age. Both describe retrospective associations.
For the six requested winsorized controls we compare empirical order statistics with linear interpolation before and after complete-case selection. On 7,199 cases, mean ROA1 is −19.661 raw, −8.668 after fitting empirical cuts before selection and −8.784 after fitting them on complete cases. Interpolated complete-case cuts reproduce the stored ROA1_w. The Python implementation still requires a Stata comparison.
Track C would require proof of the original public vintage. Cached public facts link to 303 notices. Under a strict prior-year, date, form, amendment and revision screen, 176 retain both assets and income candidates. Only 13 evaluation notices meet that preliminary filter. Scale, economic definition and issuer lineage remain open.
None of the 42 fields clears the forecasting gate. Tiny asset denominators can produce extreme ratios. EBITDA divided by assets cannot identify a net income margin. Rating categories remain unordered pending documentation.
@history|What a prior success means|07   /   Timeliness
T0 applies one minus the stored count penalty, clipping count minus one to zero through three and dividing by three. T1 applies the penalty to earlier visible distinct periods. The primary T2 is S/N. S counts successful eligible earlier outcomes and N counts unique mature opportunities. A zero denominator stays missing.
For each notice, require an earlier period and notice and an actual filing strictly before the current origin. Check repeated periods, observed filing dates and accessions. A later resolution cannot inform an earlier forecast. Missing ordinary notices supply no evidence of compliance.
Among complete rows the average rises from 0.264 for T1 to 0.775 for T2. Of 1,279 observations at the T2 ceiling, 622 have a single prior success. The shared point value conceals considerable variation in precision.
T3 uses (S + α)/(N + α + β), with a beta-binomial prior fitted to distinct development opportunities. The final origin gives α = 4.958 and β = 1.915. Halving and doubling the prior strength test sensitivity. Conditional credible intervals omit uncertainty about the fitted prior.
!One-, three- and five-year windows use prior notice anniversaries. T4 halves weight every 1,095 days. T5 averages exp(−max(excess days, 0)/15).
@language|What the narrative contributes|08   /   Measurement
Each primary language component averages five rubric items. Each item awards one quarter per supported check. C covers claim structure, concrete issues, checkability, coherence across statements and conditions. I covers acknowledgment, accountability, response, progress and evidentiary linkage. These are observable attributes. A pledge alone cannot establish fulfillment.
C4 distinguishes assessable absence from unresolved scope. Across 7,460 notices, 4,072 have assessable absence and 686 have observed evidence. Unknown scope accounts for 2,498, conflict for 179, unusable text for 24 and an applicability exception for one. These distinctions produce 4,758 observed C values.
I5 repeats four checks. On 4,758 paired cases, dropping it reduces the C–I correlation from 0.290 to 0.115. The rank correlation between the two I versions is 0.965. On the 2,283 complete cases the primary correlation is 0.254 and the adjusted correlation is 0.227.
Shared checks and selection make a low correlation an insufficient validation test. The linguistic construct remains provisional until independent readers assess the evidence spans.
@score|A fixed formative index|09   /   Measurement and alternatives
Normalize each component by its range and apply a second range transformation to their arithmetic mean. The model uses the training fold as its reference and clips subsequent values to the fitted range. The descriptive index uses a separate reference. All components are required.
+TS_PRIMARY = MinMax((C_normalized + T_normalized + I_normalized) / 3)
|Variant|Input or aggregator|ROC area
|A|Primary arithmetic|0.5881
|B|Replace T by T3|0.5735
|C|Cube root of product|0.5545
|D|3 / sum of reciprocals|0.5556
|E|Mean training midrank|0.5659
|F|Lower 2.5% T bound|0.5716
|G|Minimum component|0.5544
!Table 3. Common Ridge evaluation, 222 notices. All variants use an outer range transform. C and D return zero for any zero. A strong input can compensate for a weak one in A. No alternative replaces A on the basis of these results.
@separate|Transparency and Consistency|09A   /   Separate disclosure tests
In the archive, the Transparency field is reproduced by its date flag. The reason, party, date and history columns remain available. A generic date may refer to another filing obligation or an auditor’s work. Our separate candidate averages specific cause, supported actor action, scoped annual timing and a past-reporting reference when the disclosure is assessable. It is sparse, with a mean of 0.0166.
Consistency may reflect routine wording or genuinely similar circumstances. The original values and first-filer flag remain available. We compare each narrative to its latest unambiguous earlier text from an earlier fiscal period using cosine similarity between hashed unigram and bigram vectors. The vocabulary requires no future fitting. Seven complete notices lack usable comparisons.
The interaction of the archived score with Consistency is positive for log delay among 3,273 repeat observations. On 2,276 matched notices the interaction of reconstructed Trust with continuity has an estimated slope of 0.257 for provisional lateness (p = 0.346). The analogous disclosure interaction is 0.953 (p = 0.340). Different outcomes and samples preclude a direct magnitude comparison.
Neither construct enters the primary score. The interaction tests remain exploratory.
@readers|A design for independent measurement|09B   /   Validation protocol
A reader must identify the actor, action, object, timing and relevant conditions in the displayed notice. A tax filing, a review deadline and the annual report are distinct objects. A positive rating requires a literal excerpt for the individual check. Record contradictory wording separately. Regulatory representations, expectations, unconditional targets and observed fulfillment must remain distinct.
The existing blinded pilot has 60 cases. Readers A and B work independently. Reader C completes an independent assessment before adjudication. The 1,588-group probability design and 86 enriched groups serve different purposes. Enrichment can expose rare errors but cannot estimate prevalence without design correction.
Once the pilot returns, estimate item prevalence, missingness, disagreement, masking failures and cluster dependence. Recalculate the held-out requirement for the desired confidence widths and joint endpoints. Report agreement, nominal or weighted κ as appropriate, completeness, reliability and confusion statistics with cluster intervals.
No independent returns were available. Automated spans, adversarial tests and perturbation checks demonstrate code behavior. They cannot establish human agreement, truthfulness or criterion validity.
@design|Forecasts at the notice date|10   /   Empirical design
Training expands across development windows in 2010–2012, 2013–2015 and 2016–2019. Each fit requires filing outcomes observed before the origin with a seven-day embargo. Model selection minimizes mean development log loss with equal window weights. The chronological 2020–2024 evaluation has already been examined.
The complete panel yields 2,049 training rows from 887 firms, 12 excluded for maturity at the final origin, and 222 evaluation rows from 133 firms. Of 66 provisional positives, a probability model may rank some near the top yet assign all risks below 0.5.
Basic controls are month, three form indicators, log narrative length, severity and template use. History adds log prior opportunities, log mean delay and the last outcome. Word unigrams and bigrams and character sequences of length three or four receive training-only inverse document weights. Correlated features can make the score redundant even if it is informative alone.
Each configuration is evaluated on the same observations within its comparison. Family A pools normalized components. Family B offers each selected component separately. Each of six orders traverses three additions. Their path averages weight the first and last positions differently from a simple average over four edges.
