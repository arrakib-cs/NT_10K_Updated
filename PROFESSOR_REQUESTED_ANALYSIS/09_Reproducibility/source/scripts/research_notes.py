"""Render six aggregate research notes from a completed local NT 10-K run."""
from collections import Counter
import csv
import json
from pathlib import Path


def _read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _one(rows, **criteria):
    found = [r for r in rows if all(r[k] == v for k, v in criteria.items())]
    if len(found) != 1:
        raise ValueError(f"Expected one row for {criteria}, found {len(found)}")
    return found[0]


def _delta(row):
    return f"{float(row['estimate']):+.4f} [{float(row['low']):+.4f}, {float(row['high']):+.4f}]"


def _points(row):
    return f"{100*float(row['estimate']):+.2f} [{100*float(row['lower']):+.2f}, {100*float(row['upper']):+.2f}]"


def build(root: Path, dest: Path):
    out = root / "output"

    def load(path):
        return json.loads((out / (path + ".json")).read_text(encoding="utf-8-sig"))

    def audit(name):
        return load("audit/" + name)

    def table(name):
        return _read(out / "tables" / (name + ".csv"))

    raw = audit("01_inventory_summary")
    freeze = audit("10_freeze")
    validated = audit("10_validated")
    evidence = validated["fields"]
    gate = audit("06_eligibility")
    public = audit("universe/summary")
    bridge = audit("bridge/summary") if (out / "audit/bridge/summary.json").is_file() else None
    facts = audit("public_facts/summary")
    finance = audit("financial/summary")
    pilot = audit("pilot/summary")
    disclosure = audit("disclosure/summary")
    factors = audit("independent/factors")
    market = audit("17_market")
    verified_market = audit("market_verified/summary")
    old = load("historical/summary")
    legacy_ml = load("historical/ml/settings")
    replay = _read(out / "historical/ml/auc_comparison.csv")
    stats = audit("independent/stats")
    ml = load("reports/ml/summary")
    bench = audit("benchmarks/summary")
    test = bench["evaluated"]["main"]
    if len({freeze["sha256"], validated["source_sha256"], stats["dataset_sha256"],
            ml["dataset_sha256"], bench["dataset_sha256"], finance["events_sha256"]}) != 1:
        raise ValueError("Inconsistent event fingerprints across reports")
    if (ml["n"] != ml["train"] + ml["pending"] + ml["test"]
            or ml["test"] != test["rows"] or ml["n"] != bench["eligible"]
            or ml["n"] != gate["eligible_prediction"] or freeze["rows"] != raw["nt10k_rows"]
            or freeze["rows"] != validated["rows"] or raw["source_sha256"] != old["source_sha256"]):
        raise ValueError("Report sources disagree on sample lineage or counts")
    manifest = load("manifest")
    footer = (f"\n\n---\n\nRun `{manifest['run_id']}` · frozen events SHA-256 "
              f"`{freeze['sha256']}`. See [replication record](REPRODUCIBILITY_REPORT.md).\n")
    reports = {}

    tracker = dest / "FINAL_AUDIT_TRACKER.csv"
    status_text = ""
    if tracker.is_file():
        statuses = Counter(r["status"] for r in _read(tracker))
        status_text = (f"The [audit tracker](FINAL_AUDIT_TRACKER.csv) records {sum(statuses.values())} issues. "
                       f"{statuses['FIXED_AND_VERIFIED']} carry the fully verified status. "
                       f"{statuses['PARTIALLY_RESOLVED']} remain partial and "
                       f"{sum(n for s,n in statuses.items() if s.startswith('BLOCKED_'))} are blocked.")
    scope = (f"The supplied extract contains {raw['nt10k_rows']:,} NT 10-K candidates across "
             f"{raw['unique_gvkey']:,} recorded firm keys in {raw['notice_years'][0]}–{raw['notice_years'][1]}. "
             f"The filter excluded {raw['notice_forms']['NT 10-Q']:,} NT 10-Q records.")
    sec = (f"Separate SEC collection yielded {public['notices']:,} study notice keys across "
           f"{public['issuers']:,} issuer identifiers, with {public['study_quarters']:,} of 100 study quarters "
           f"represented and {public['part_iii_candidates']:,} Part III candidates. ")
    if bridge:
        sec += (f"The two-filing screen returned unique leads for {bridge['unique_screen']:,} of "
                f"{bridge['source_rows']:,} supplied rows. ")
    sec += (f"Reviewed evidence covers {evidence['notice_accession']:,} notice accessions and "
            f"{evidence['annual_accession']:,} annual accessions. An incomplete retrieval cannot establish nonfiling.")
    outcome = ("The proxy equals one when the supplied annual filing date falls more than 15 calendar "
               "days after the supplied deadline. It cannot establish a regulatory violation or a broken promise.")
    estimates = table("12_estimates")
    if len(estimates) != stats["terms"]:
        raise ValueError("Unreconciled independent coefficient count")
    main = _one(estimates, spec="linear_probability", term="filing_expectation")
    accounting = _one(estimates, spec="linear_probability", term="reason_accounting")
    rows = []
    for spec, term, label in [
        ("linear_probability", "filing_expectation", "Expectation cue"),
        ("linear_probability", "reason_accounting", "Accounting cue"),
        ("linear_probability", "reason_audit", "Audit cue"),
        ("logistic", "average_probability_contrast", "Expectation, logit average contrast"),
        ("firm_year", "filing_expectation", "Expectation, firm and year effects"),
        ("firm_year", "reason_accounting", "Accounting, firm and year effects"),
    ]:
        r = _one(estimates, spec=spec, term=term)
        rows.append(f"|{label}|{int(r['n']):,}|{_points(r)}|{float(r['se'])*100:.2f}|"
                    f"{float(r['p']):.4g}|{float(r['p_holm']):.4g}|")
    error = stats["max_errors"]
    low, high = stats["unadjusted_selection_gap_bounds"]
    omit_low, omit_high = stats["omit_year_range"]
    sens = table("independent/sensitivity")
    errors = table("independent/misclassification")

    def flips(term):
        return _one(errors, scenario="Supplied threshold", term=term, max_error_rate="0.0")["first_zero_crossing"]

    reports["STATISTICAL_VALIDATION_REPORT"] = f"""# Statistical validation

## What the estimates measure

{outcome} Of {gate['eligible_econometrics']:,} eligible observations, {int(main['n']):,} across {int(main['firms']):,} firms enter the linear probability regression. It includes filing-expectation, accounting and audit cues, log length, repeat status, notice year and supplied industry indicators. Inference clusters by recorded firm. All contrasts are exploratory. Estimates, pointwise 95% intervals and standard errors use percentage points.

|Contrast|N|Estimate [95% CI]|SE|Raw p|Holm p|
|---|---:|---:|---:|---:|---:|
{chr(10).join(rows)}

The accounting cue may capture severity, complexity or audit delays. Unmeasured risk can explain the association. The expectation interval allows either direction. The firm specification relies on within-firm changes among repeat observations and has a different denominator. The logit contrast averages fitted probability changes. [Full estimates and design terms](tables/12_estimates.csv) include the remaining specifications and the multiplicity family.

## Independent calculation

The audit returned **{stats['status']}** for {stats['terms']} reported terms in {stats['models']} models. It rebuilt membership, used explicit firm indicators to check the within transformation, solved logistic and Poisson score equations, differentiated probability contrasts numerically and formed cluster variances from grouped influences. It checked significance markers and recomputed Holm adjustments across the reported family.

|Quantity|Largest absolute discrepancy|
|---|---:|
|Coefficient or contrast|{error['estimate_error']:.3g}|
|Standard error|{error['se_error']:.3g}|
|Interval endpoints|{max(error['lower_error'],error['upper_error']):.3g}|
|Raw p|{error['p_error']:.3g}|
|Holm p|{error['p_holm_error']:.3g}|

The [independent calculations](tables/independent/coefficients.csv) share the original dates and extracted cues. Agreement establishes numerical consistency conditional on the design.

## How much depends on measurement and selection?

- Clustering by firm and year gives an expectation estimate of {_points(_one(sens, scenario='Firm and year clusters'))} points with {int(_one(sens, scenario='Firm and year clusters')['df'])} reference degrees of freedom. [Omitting one year](tables/independent/omit_year.csv) moves the point estimate between {omit_low*100:+.2f} and {omit_high*100:+.2f} points.
- Rolling the supplied endpoints under assumed eligibility and calendar closures changes {stats['calendar_changes']:,} labels. The expectation estimate becomes {_points(_one(sens, scenario='Calendar screen'))} points. Counting from the notice instead gives {_points(_one(sens, scenario='After notice >15 days'))}. That clock measures a different outcome. [Scenario estimates](tables/independent/sensitivity.csv) and [figure](figures/independent/sensitivity.pdf) use pointwise intervals outside the original Holm family.
- With the design held fixed, as few as {flips('filing_expectation')} strategically placed label changes can reverse the expectation sign and {flips('reason_accounting')} can reverse the accounting sign. These [worst-case bounds](tables/independent/misclassification.csv) do not estimate error frequency.
- Across {stats['n_observed_text']:,} observed narratives, allowing excluded outcomes to take either value bounds the unadjusted expectation gap at {low*100:+.2f} to {high*100:+.2f} points. These [selection bounds](tables/independent/selection.csv) leave absent issuers and errors in included observations unresolved."""

    base_metrics, extra_metrics = table("ml/metrics"), table("benchmarks/metrics")
    base_pairs, extra_pairs = table("ml/paired"), table("benchmarks/paired")
    models = []
    for group, names in [
        (base_metrics, ["Prior_Constant","Logit_H","Logit_HS","Logit_HSN","L1_HSN","Forest_HSN","XGB_HSN"]),
        (extra_metrics, ["Elastic_HSN","GAM_HSN","Ridge_HSN","Ridge_text","Ridge_HSN_text","Ridge_HSN_text_cal"]),
    ]:
        for model in names:
            r = _one(group, model=model, period="main")
            if int(r["n"]) != test["rows"]:
                raise ValueError(f"Different evaluation sample for {model}")
            models.append("|" + model + "|" + "|".join(f"{float(r[m]):.4f}" for m in
                ("roc_auc","average_precision","balanced_accuracy","brier","log_loss")) + "|")

    def pair(data, new, ref, period="main"):
        return _delta(_one(data, period=period, model=new, reference=ref, metric="roc_auc"))

    pairs = []
    for group, families in [(base_pairs, ["Logit","L1","Forest","XGB"]), (extra_pairs, ["Elastic","GAM","Ridge"])]:
        for family in families:
            h, hs, hsn = (family + "_" + tag for tag in ("H","HS","HSN"))
            pairs.append(f"|{family}|{pair(group,hs,h)}|{pair(group,hsn,hs)}|")

    def lexical(period):
        return pair(extra_pairs, "Ridge_HSN_text", "Ridge_HSN", period)

    cohorts = []
    for period, desc in [("main","2020–24"), ("earlier","2016–19"), ("unseen_firm","Unseen firms"),
                         ("novel_text","Previously unseen cleaned text"), ("pre_cutoff","Strictly before threshold")]:
        c = bench["evaluated"][period]
        cohorts.append(f"|{desc}|{c['rows']}|{c['firms']}|{c['positives']}|{lexical(period)}|")
    ridge = _one(extra_metrics,period="main",model="Ridge_HSN_text")
    utility = _one(table("benchmarks/utility"),period="main",model="Ridge_HSN_text",threshold="0.5")
    test_description = (f"Of {ml['n']:,} eligible cases, {ml['train']:,} had mature labels before 2020, "
                        f"{ml['pending']:,} earlier cases were pending and {test['rows']:,} formed the 2020–24 evaluation "
                        f"({test['firms']} firms, {test['positives']} positives, {test['positives']/test['rows']:.1%}).")
    reports["ML_VALIDATION_REPORT"] = f"""# Prediction validation

**Exploratory only.** {outcome} {test_description} The evaluation has already been examined. Confirmatory cases available in this run total {bench['confirmatory']}. Selection requires a matched, ultimately observed filing.

## Design and performance

Training requires notice and resolution before each origin. Phase 14 tunes on expanding windows starting in {', '.join(map(str,ml['settings']['validation_starts']))}. Phase 15 nests earlier tuning blocks inside the chronological split and reserves 2016–19 for the main sigmoid calibration. Mean validation log loss drives selection. Imputation, scaling, spline knots and TF-IDF vocabularies are fit within training. The recorded seed is {ml['seed']}. The two phases use different preprocessing and tuning designs.

H uses observed history. HS adds filing and reason cues and a text-availability flag. HSN adds descriptive text attributes. Ridge denotes L2 logistic regression, text denotes word unigram and bigram TF-IDF, and cal denotes pre-origin calibration. Balanced accuracy uses a 0.5 threshold. Lower losses are preferable.

|Model|ROC AUC|Average precision|Balanced accuracy|Brier|Log loss|
|---|---:|---:|---:|---:|---:|
{chr(10).join(models)}

[Core metrics](tables/ml/metrics.csv) and [extended metrics](tables/benchmarks/metrics.csv) also report precision, recall, F1, accuracy, confusion counts and trapezoidal PR area. Interpolation inflates PR area for tied constant scores. Average precision gives the prevalence benchmark.

## Incremental information

Entries are changes in ROC AUC and 95% percentile intervals. Each of {bench['draws']:,} paired draws resamples whole evaluation firms. Intervals condition on fitted predictions and omit refitting variation, common year shocks and multiplicity adjustments.

|Estimator|HS minus H|HSN minus HS|
|---|---:|---:|
{chr(10).join(pairs)}

Some structured-cue comparisons favor the larger model. The additional HSN features show no consistent gain. Refitting ridge without the reason flags gives a full-minus-reduced AUC difference of {pair(extra_pairs,'Ridge_HSN','Ridge_no_reasons')}. The [core](tables/ml/paired.csv) and [extended paired results](tables/benchmarks/paired.csv) retain the other comparisons.

### Adding TF-IDF to ridge HSN

|Cohort|Cases|Firms|Positive|AUC change [95% interval]|
|---|---:|---:|---:|---:|
{chr(10).join(cohorts)}

The same-day threshold creates {bench['cutoff_day']} mechanically positive cases in the eligible panel, including {bench['test_cutoff_day']} in evaluation. The last comparison removes them throughout fitting and testing. Unseen firms and exact new text address different sources of repetition. Earlier evaluation overlaps later validation. No lexical interval excludes zero.

## Calibration, decisions and independent checks

For uncalibrated ridge HSN with TF-IDF, mean predicted risk was {float(ridge['mean_probability']):.1%}, with diagnostic slope {float(ridge['calibration_slope']):.3f} and weighted absolute bin error {float(ridge['ece']):.3f}. At 0.5 the rule flagged {float(utility['review_rate']):.1%}. Net benefit versus no review was {float(utility['net_benefit']):.3f} [{float(utility['low']):.3f}, {float(utility['high']):.3f}] per case, assuming equal weights for true positives and false positives. [Threshold scenarios](tables/benchmarks/utility.csv) and [curves](figures/benchmarks/exploratory.pdf) illustrate uncertainty without assigning monetary value.

[Independent recomputation](tables/independent/performance.csv) checked {stats['forecast_checks']} phase 14 model–cohort combinations using saved forecasts, with maximum metric discrepancy {stats['max_metric_error']:.3g}. This checks scoring without retraining. Forest impurity, signed permutation losses and TreeSHAP log-odds contributions answer different questions. SHAP sums reproduced probabilities within {ml['max_shap_probability_error']:.3g}. None identifies a causal effect. Verified B0–B5 comparisons remain unavailable."""

    counts, numeric = old["disposition"], old["numeric_checks"]
    history = "\n".join(f"|{r['algorithm']}|{float(r['baseline_auc']):.4f}|{float(r['augmented_auc']):.4f}|"
                        f"{float(r['delta_auc']):+.4f} [{float(r['delta_auc_ci_2_5']):+.4f}, "
                        f"{float(r['delta_auc_ci_97_5']):+.4f}]|" for r in replay)
    reports["OLD_VS_NEW_COMPARISON"] = f"""# From archive replay to event-level analysis

{scope} The original retention rule removed {counts['missing_text']} records without text and suppressed {counts['collapsed_firm_year']} firm-year repeats. Of those repeats, {old['collapsed_distinct_period']} concerned different reporting periods. The resulting {counts['retained']:,} rows reconcile to the historical file. The rebuild preserves all {freeze['rows']:,} candidates and applies [analysis-specific exclusions](tables/10_attrition.csv).

|Topic|Archived approach|Reconstruction|
|---|---|---|
|Delay|Historical upper quartile of {old['p75_historical_days']:g} days. Its strict exceedance differs from above 15 days for {old['mismatches_gt15_all']:,} retained rows.|Separate provisional deadline and notice clocks. Legal and commitment outcomes require evidence.|
|Disclosure|Stored components reproduce {old['trust_matches']:,} equal-weight scores. Initial component generation remains incomplete. Severity included inverse Trust.|History, filing cues, reasons and textual characteristics enter separately. No score enters the outcome.|
|Regression|Script sample of {old['six_plus_sic_industry']['n']:,} versus {old['nine_controls']['n']:,} in the manuscript reconstruction. Membership differed on {old['different_regression_and_manuscript_members']} rows.|Explicit eligibility, firm-clustered inference, corrected within transformation and multiplicity checks.|
|Prediction|Random row split with inherited controls and disputed timing.|Expanding validation and paired firm draws. Unverified financial predictors excluded.|
|Market|{market['archived_one']:,} archived three-day returns. Stored Trust differed across versions on {market['Trust_Score_EW_different']:,} of {market['legacy_matched']:,} matched rows.|Separate coverage, overlap and dependence checks. Independent returns remain unavailable.|

## Historical incremental replay

Script 13 used {legacy_ml['n_used']:,} cases. Adding stored credibility and integrity to controls and timeliness gave the following random-split results with paired row-bootstrap intervals.

|Model|Baseline AUC|Augmented AUC|Difference [95% interval]|
|---|---:|---:|---:|
{history}

The XGBoost increment changed sign relative to the archive. Its cause remains unresolved. The [chronological experiments](ML_VALIDATION_REPORT.md) change the population, features and validation schedule. Comparing absolute scores across these designs would conflate those changes.

The archive audit matched {numeric['agreeing']:,} of {numeric['examined']:,} selected numeric cells across {numeric['tables']} tables. It leaves the missing component generator, manuscript sample discrepancies, tree tuning and underlying daily returns unresolved."""

    car = _one(table("market_review/means"),window="car_neg1to1_v",scope="available")
    archive_return = (f"The mapped archive has {int(car['n']):,} available three-day value-weighted "
                      f"cumulative abnormal returns with a mean of {float(car['mean']):.2%}. "
                      f"The verified market stage calculated {verified_market['calculated']:,} independent results.")
    reports["REMAINING_LIMITATIONS"] = f"""# Remaining limitations

## Population and outcomes

{sec} Source-conditioned matches require historical identity, accession, period, form and timestamp adjudication. Population coverage and industry filing rates remain unresolved.

The supplied file includes {raw['flags']['negative_provided_delay']:,} negative delays, {raw['flags']['provided_delay_over_365']:,} above one year and {raw['duplicate_period_extra_rows']} excess firm-period rows. The longest recorded delay is {raw['delay_days_range'][1]:,.0f} days. The analysis preserves these flags and documents [sequential exclusions](tables/10_attrition.csv). Verified legal outcomes total {evidence['regulatory_breach']:,}. Review filer status, calendars, relief and eligibility. Verified survival eligibility totals {validated['survival']:,}. Filing-resolution models require observed exits, competing events and documented follow-up for unresolved cases.

## Predictors and measurement

- Financial periods postdate the notice on {raw['flags']['financial_period_after_notice']:,} supplied rows. Earlier fiscal periods alone cannot establish public availability. The public accounting screen found {facts['matched_notices']:,} notices with candidate values among {facts['indexed_notices']:,} indexed notices ({facts['status']}). Reviewed financial vintages matched {finance['matched_events']:,} events. Require original releases, revisions, units, ratios, public timestamps and dated auditor histories.
- The [text screens](tables/disclosure/frequencies.csv) include {disclosure['date_screens']:,} date candidates and {disclosure['revision_cues']:,} revision cues. The blinded pilot sampled {pilot['pilot_n']} cases. Independent validation covers {disclosure['human_validated']} cases. Adjudication must distinguish regulatory representations from voluntary commitments and link changes to their prior versions. Evaluable prior commitments total {disclosure['prior_evaluable']:,}.
- Forecasts condition on observable matched outcomes and truncated history. Human-coded reasons, commitment histories, legal outcomes and the financial risk baseline remain outstanding. The examined test years cannot serve as prospective confirmation.

## Market evidence

{archive_return} A downloaded public factor file contains {factors['daily_observations']:,} daily records from {factors['first']} through {factors['last']}. Calendar and vintage review remain necessary. Independent analysis needs dated security links, issuer and delisting returns, trading sessions, dissemination times and overlapping news adjudication. [Archive sensitivity results](tables/market_review/means.csv) cannot identify delayed investor response."""

    reports["JOURNAL_READINESS_ASSESSMENT"] = f"""# Journal readiness

**Hold submission.** The project supports an audit of the supplied sample and exploratory tests. A paper claiming validated managerial credibility, a general forecasting advantage or investor learning would exceed the evidence. {status_text}

## What the evidence adds

The reconstruction identifies the historical selection rule, separates expectations from problem descriptions, and measures how much apparent forecast improvement remains after those cues enter. With {test['rows']} examined evaluation cases, the lexical AUC increment is {lexical('main')}. The interval allows both improvement and deterioration. Detecting a reliable gain requires an independent design. Using a different algorithm alone does not establish novelty.

## Evidence required before submission

1. Reconcile public coverage and adjudicate original reports, legal deadlines, missing outcomes and censoring. Document who is absent and why.
2. Establish blinded agreement and held-out extraction accuracy for explicit commitments, revisions and fulfillment. Benchmark the proposed reputation measure against prior filing failures and severity. Compare directly with earlier commitment and grace-period studies.
3. Verify financial and institutional vintages. Freeze the estimand, minimum meaningful improvement, evaluations, multiplicity plan and follow-up before observing a fresh cohort. Preserve timestamped forecasts.
4. Rebuild market windows from security-level inputs before making any market claim. Audit overlap, selection and event timing independently.

The [statistical](STATISTICAL_VALIDATION_REPORT.md) and [prediction](ML_VALIDATION_REPORT.md) checks support computational reproducibility within their stated scope. The [remaining limitations](REMAINING_LIMITATIONS.md) prevent a stronger scientific conclusion."""

    reports["EXECUTIVE_SUMMARY"] = f"""# When firms fail to file on time

**Evidence for incremental narrative prediction remains inconclusive.** Accounting-related language is associated with longer observed delays. The analyses cannot establish managerial honesty, causation or legal noncompliance.

{scope} The event panel retains all {freeze['rows']:,} candidates, preserving {raw['roundtrip_fields']} source fields among {freeze['fields']} columns. {sec}

## Main results

- **Association.** {outcome} In {int(main['n']):,} observations the adjusted probability difference for an expectation cue was {_points(main)} percentage points. For an accounting cue it was {_points(accounting)} points. Brackets denote firm-clustered 95% intervals. The [independent audit](STATISTICAL_VALIDATION_REPORT.md) checked {stats['terms']} terms across {stats['models']} specifications.
- **Prediction.** {test_description} Adding descriptive attributes to history and structured cues changed logistic ROC AUC by {pair(base_pairs,'Logit_HSN','Logit_HS')}. Adding TF-IDF to the extended ridge specification changed AUC by {lexical('main')}. These [paired intervals](ML_VALIDATION_REPORT.md) reflect firm resampling on previously examined data.
- **Market.** {archive_return} A return response to disclosure remains unverified.

The [historical comparison](OLD_VS_NEW_COMPARISON.md) reconciles the original {counts['retained']:,} retained rows. {status_text}

**Decision.** [Hold submission](JOURNAL_READINESS_ASSESSMENT.md) pending verified links, publication vintages, independent annotation and prospective validation. [Remaining limitations](REMAINING_LIMITATIONS.md) identify the unavailable evidence."""
    dest.mkdir(parents=True, exist_ok=True)
    for name, body in reports.items():
        (dest / (name + ".md")).write_text(body.rstrip() + footer, encoding="utf-8")
