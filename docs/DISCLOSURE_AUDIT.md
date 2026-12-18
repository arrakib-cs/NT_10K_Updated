# Disclosure measurement and commitment evidence

Run scripts/09_disclosure.py after 10_validate.py. The script checks the validated and source panel hashes, human release fingerprint, lexicon snapshot, annual form, ordered source IDs, firm keys, notice dates and periods. It preserves the original 10_events.csv and 10_validated.csv. The new screens are retrospective diagnostics. No predictor or outcome is revised. See [the archive and text reconstruction](NARRATIVE_METHODS.md), [the human protocol](HUMAN_VALIDATION_PROTOCOL.md) and [the review contract](VALIDATED_INPUTS.md).

## Output boundaries

* output/audit/disclosure/summary.json lists denominators, status, source fingerprints and aggregate hashes. The private review.csv joins by source_record_id. Its flags and direct_date_iso come only from notice text and notice date. Its current_fulfilled and current_error_days contain follow-up and must never be predictors. The private evidence.csv stores original cleaned-string quotes, half-open Python character offsets, corresponding sentence offsets and parsed endpoints. Preserve raw NARRATIVE_TEXT for verification. Unusable texts have missing cue values.
* output/tables/disclosure contains six aggregate CSVs. No raw texts, individual predictions, vendor codes, security identifiers or human judgments belong in the public tables. All windows and screens remain exploratory.

## Operational definitions

The former composite mixed history with current language and depended on full-sample scaling. The archived transformations remain a separate replication. No replacement composite is calculated.

| Construct | Diagnostic and limits |
|---|---|
| Certainty, uncertainty and financial sentiment | Separate strong modal, uncertainty, positive and negative word shares. A strong denial can score as certain. Financial news and communication quality are independent questions. |
| Specificity | Amounts, dates, organizations and concrete milestones stay separate. Word count is a denominator or length control. |
| Potential verifiability | A record reference names an exhibit, note, item, Form 8-K or dated document. Checking the claim requires a matched independent record. |
| Transparency and reasons | A sentence combining a causal connector and a topic is reviewable evidence of an explanation. Each of seven topic rules is contrasted with a short exact-word list in the code. Neither establishes the reason for delay. |
| Severity and progress | Material weaknesses, non-reliance, restatement and other explicit issue terms are screened separately from completed or ongoing work. The screens may include denials or generic risk factors. |
| Boilerplate | Fixed stock phrases, exact prior text and digit-masked repetition answer different questions. None receives an automatic penalty. |
| Discipline | Prior NT counts and observable delay history stay in their existing fields. They are separate from current text and promise fulfillment. |

frequencies.csv counts notices with at least one cue. The standard error is the intercept-only cluster sandwich for that rate, with clusters linking common supplied firms or identical usable narratives. For G components, total n, component totals y and sizes m, the variance is G/(G−1) times the sum of squared (y−m × pooled rate) divided by n². Degenerate or fewer than two positive components suppress the error. These descriptive errors assume independent components. They do not measure extraction accuracy, multiple testing, common time shocks or population selection.

## Filing statements

Part II B is the supplied checkbox representation. Its comparison with extension wording tests source differences only. Neither proves eligibility or a voluntary undertaking. The base filing predicate includes denials. The second calendar rule requires a local filing verb and forward language plus a linked preposition. Its parser withholds partial years, impossible dates and ambiguous numeric month/day order. Conflicts, nearby alternative reports, extension language, qualifying words, uncertainty, competing targets and date pairs can withhold direct_date_iso. A matching date can still describe a statutory requirement.

date_pair preserves candidate pairs, including possible period ends. date_range additionally requires a nearby filing verb, fully specified ordered dates on or after notice and range syntax. A bare conjunction is insufficient. Shared-month ranges stay unresolved. duration_range marks a numeric day interval without inferring its anchor. Qualification, revised expectation, withdrawal language and inability to forecast are independent sentence flags. They can refer to unrelated matters. No count of actual revisions or withdrawals follows. Establishing either requires a separate public event, matching issuer, reporting period and earlier undertaking, exact timestamp and adjudication. Conditional or superseded targets are excluded from the original-unconditional estimand.

agreement_screens.csv compares the existing topic screens with exact-word lists, original dates with independent parsing, and the supplied checkbox with extension cues. The first and second columns describe paired screening decisions. Agreement between overlapping rules cannot substitute for blinded adjudication.

## Reputation feasibility

history_support.csv counts later notices at several history depths. prior_date_screens counts earlier supplied firm records from other reporting periods with a provisional date. This is a feasibility check. No performance is scored against vendor dates. Evaluated histories additionally require the same verified CIK and a reviewed outcome known strictly before the next notice day. A commitment must be an attested explicit undertaking with a linked unconditional date and a corroborated original statement. The script independently checks count agreement against the validated panel. Missing histories have a count of zero and an undefined rate.

A timely filing matures on its filing day. A known missed target matures the next calendar day under the reviewed follow-up contract. Only an actual verified filing supplies signed error in calendar days, actual minus committed, and absolute error. A late annual filing can become observable after a missed commitment. The separate history clock prevents premature use of its error. The private table retains raw historical proportions and an illustrative Jeffreys binomial posterior mean (successes + 0.5)/(trials + 1) and equal-tail 95% interval for nonempty histories. This sensitivity assumes exchangeable independent trials within firm, ignores the decision to make a commitment and is unsuitable for ranking or strict forecasts without further design review.

## Historical leakage and semantic validation

dictionary.csv recounts categories independently using character classes and frequency maps. Positive code membership reproduces the frozen regex. The source expression also accepts nondecimal numeric symbols. The literal letters-only count excludes fractions ½ and ¾, changing two notice counts in this snapshot. Corrected counts and deltas appear separately in review.csv. Earlier fits retain their documented frozen inputs. Category hits can overlap. Same-year and later integer codes measure exposure to potentially unavailable classifications. The codes cannot establish exact historical release dates or recover deleted entries. No lexicon shares qualify as historical forecasts.

temporal_overlap.csv screens each January cutoff using earlier usable notices only. It records later exact repetitions, matches from unseen firms, repetitions after lowercasing and masking digit runs, and unseen ASCII-letter tokens. This tests potential corpus reuse. It cannot establish membership in an external model's training data. No pretrained representation is admitted. A future one would need documented pre-event training cutoffs, a versioned checkpoint, training-corpus review and independent prospective evaluation.

label_benchmark.csv stays blocked without attested adjudication. It excludes pilot observations, abstentions and unusable cases. For each human label with both classes represented, a fixed L2 logistic classifier uses unigram and bigram TF-IDF learned on pre-2020 coded cases only. Entire components represented in the later coded set are withheld from fitting. Average precision and Brier score describe the reviewed 2020–2024 subset only. These exploratory metrics lack sampling weights and calibration guarantees. They cannot be interpreted as performance on an untouched population. Human semantic validity, coder agreement and date accuracy remain open until independent readers and an adjudicator supply evidence.
