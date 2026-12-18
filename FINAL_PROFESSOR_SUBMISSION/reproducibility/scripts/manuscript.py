"""Generate the exploratory manuscript from the current local, aggregate evidence."""
import csv
import json
from collections import Counter
from pathlib import Path

from word_styles import Paper


def build(root, target):
    root = Path(root)
    out = root / "output"

    def read(path):
        with path.open(encoding="utf-8-sig", newline="") as fp:
            return list(csv.DictReader(fp))

    def rows(name):
        return read(out / "tables" / (name + ".csv"))

    def audit(name):
        return json.loads((out / "audit" / (name + ".json")).read_text(encoding="utf-8-sig"))

    def one(data, **where):
        hits = [r for r in data if all(r[k] == v for k, v in where.items())]
        if len(hits) != 1:
            raise ValueError(f"Expected one row for {where}, found {len(hits)}")
        return hits[0]

    def num(value, d=3, scale=1):
        return f"{float(value)*scale:.{d}f}".replace("-", "−")

    def n(value):
        return f"{int(value):,}"

    def ci(r, d=4, scale=1, fields=("low", "high")):
        return "[" + ", ".join(num(r[k], d, scale) for k in fields) + "]"

    inv = audit("01_inventory_summary")
    flags = inv["flags"]
    prior = json.loads((out / "historical/summary.json").read_text(encoding="utf-8-sig"))
    select = prior["disposition"]
    eligibility = audit("06_eligibility")
    panel = audit("10_validated")
    stats = audit("independent/stats")
    pilot = audit("pilot/summary")
    text = audit("disclosure/summary")
    bench = audit("benchmarks/summary")
    test = bench["evaluated"]["main"]
    risk = audit("risks/summary")
    deadlines = audit("deadlines/summary")
    members = Counter(r["main"] for r in rows("ml/membership"))
    metrics = rows("ml/metrics")
    pairs = rows("ml/paired")
    extra = rows("benchmarks/paired")
    models = rows("12_estimates")
    sensitivity = rows("independent/sensitivity")
    market = rows("market_review/means")
    base = one(models, spec="linear_probability", term="filing_expectation")
    accounting = one(models, spec="linear_probability", term="reason_accounting")
    total = inv["nt10k_rows"]
    if (members["evaluate"] != test["rows"] or sum(members.values()) != eligibility["eligible_prediction"]
            or int(base["n"]) != stats["n_complete"] or total != panel["rows"]
            or any(int(r["n"]) != test["rows"] for r in metrics)
            or len({stats["dataset_sha256"], bench["dataset_sha256"], panel["source_sha256"]}) != 1):
        raise ValueError("Mismatched manuscript cohorts or input hashes")
    families = [("Logit", "L2 logit"), ("L1", "L1 logit"), ("Forest", "Random forest"), ("XGB", "Boosting")]

    def change(family, left="HSN", right="HS", metric="roc_auc", period="main", data=pairs):
        return one(data, model=family+"_"+left, reference=family+"_"+right, metric=metric, period=period)

    increments = [change(f) for f, _ in families]
    auc = [float(r["estimate"]) for r in increments]
    if any(not float(r["low"]) <= 0 <= float(r["high"]) for r in increments):
        raise ValueError("Reassess the empirical interpretation for changed intervals")

    lit = read(root / "docs/literature.csv")
    works = {}

    def cite(*keys):
        refs = []
        for key in keys:
            item, = [r for r in lit if key in r["author_year"]]
            entry = f'{item["author_year"]}. “{item["title"]}.” {item["venue"]}.'
            works[key] = (entry, item["url"])
            refs.append(f'{item["author_year"]}, “{item["title"]},” {item["venue"]}. {item["url"]}')
        return "\n".join(refs)

    p = Paper("When Firms Fail to File on Time",
              "Disclosure Trust and Machine Learning Prediction of 10-K Filing Delays")
    say = p.para
    h = p.h

    h("1. Abstract")
    say(f"Can the wording of a late-filing notice help readers anticipate a long wait for the annual report? "
        f"We study {n(total)} annual notice records from {inv['notice_years'][0]}–{inv['notice_years'][1]}. "
        f"We measure a long delay as a filing more than 15 calendar days after the supplied due date. "
        f"Among {n(test['rows'])} observed resolutions in the 2020–24 evaluation, "
        f"{n(test['positives'])} met that definition. Adding measures of language and detail to filing history, "
        f"stated reasons and expectation cues changed the area under the receiver operating characteristic curve "
        f"by {num(min(auc),4)} to {num(max(auc),4)} across four estimators. All four paired 95% intervals "
        f"include zero. The results leave room for modest gains or losses. The sample conditions on an observed "
        f"report, and the supplied dates lack case-by-case legal verification. These exploratory estimates cannot "
        f"establish compliance, managerial honesty or the reliability of specific promises.",
        note="Reconstruction tables 1–5 below. Cohorts come from the frozen annual notice file, the prediction membership ledger and the main paired estimates.")

    h("2. Introduction")
    say("A company announcing that its annual report will be late can describe the unfinished work, estimate when "
        "it will finish, or do both. A reader deciding which filings to monitor faces two problems. A detailed "
        "explanation may reveal a serious accounting difficulty. It may also reveal that management knows exactly "
        "what remains to be done. Those explanations make opposite predictions for the length of the delay.")
    say("We ask how much each part of a notice contributes once the reader knows the firm’s observed filing history. "
        "The distinction matters for firms with recurring delays. A familiar explanation may repeat last year’s "
        "template, while a new reference to an unresolved audit issue could change the expected wait. "
        "Our design compares forecasts for identical notices and separates the content of the explanation from its style.")

    h("3. Scientific contribution")
    say("Prior work already connects stated reasons, expected completion and eventual filing to market outcomes. "
        "We narrow the empirical question to incremental forecast performance within annual notices. We first add "
        "reason and expectation indicators to filing history. We then ask whether the form and detail of the prose "
        "add information once these indicators are visible. The second comparison guards against attributing the "
        "information in an accounting problem to the length of the explanation.", note=cite("Bartov & Konchitchki"))
    say("A second contribution concerns measurement. We quantify the sensitivity of the outcome to the choice of "
        "clock and distinguish three events that can occur on different dates. The reporting deadline can pass, "
        "management’s stated target can pass, and the report can arrive. Each requires its own evidence.")

    h("4. Institutional background")
    law = "https://www.law.cornell.edu/cfr/text/17/240.12b-25"
    form = "https://www.sec.gov/files/form12b-25.pdf"
    say("Under the ordinary annual-report provisions of Rule 12b-25, a registrant unable to file on time must "
        "notify the SEC no later than one business day after the due date. Conditional treatment as timely requires "
        "the applicable representations, exhibits where required and actual filing within the permitted period. "
        "The annual provision counts 15 calendar days from the prescribed due date. A notice does not by itself "
        "establish eligibility.", note=f"17 C.F.R. § 240.12b-25(a)–(c), ordinary annual provision. {law}")
    say("Part II of Form 12b-25 addresses the requested relief. Part III gives the explanation. A statement "
        "about finishing by a particular day can carry information beyond the standard representation. Historical "
        "application requires the contemporaneous form, period, filer classification, calendar and any specific "
        "relief. We leave disputed cases unresolved.", note=f"U.S. Securities and Exchange Commission, Form 12b-25, parts II–IV. {form}")

    h("5. Literature review")
    say("Alford, Jones and Zmijewski document differences in size, liquidity and leverage between late and other "
        "filers under an earlier reporting regime. Dalton and coauthors distinguish late firms that meet the "
        "requirements for relief from delinquent firms. These findings motivate two separate controls in a future "
        "study, financial condition observed before a notice and the legal schedule applicable to the issuer.",
        note=cite("Alford, Jones", "Dalton, Buchheit"))
    say("Dee, Hillison and Pacini relate the substance of annual explanations to short-window returns. Bartov and "
        "Konchitchki distinguish expected completion from eventual misses in a sample of first observed notices. "
        "Their analyses motivate separating promises from realized outcomes. A future miss can define a retrospective "
        "group but cannot enter a forecast at the notice date.", note=cite("Dee, Hillison", "Bartov & Konchitchki"))
    say("Recent work also narrows the scope for novelty. Ahn’s working paper uses notice narratives to study later "
        "correction disclosures across forms. Its extended abstract gives weaker evidence for annual notices alone. "
        "A practitioner analysis by Equibles already compares annual resolution across checkbox and reason groups. "
        "Its estimated deadlines and partial coverage limit direct comparisons. Our timing target differs from a "
        "subsequent restatement, and our evidence remains conditional on selection.", note=cite("Ahn (", "Equibles Research"))

    h("6. Economic theory")
    say("Suppose management observes the remaining audit work more precisely than outsiders. Giving a date can "
        "make a later miss easy to detect. Managers with little uncertainty could then be more willing to state a "
        "specific target. Yet a severe problem may demand a fuller explanation even when its resolution remains "
        "uncertain. Both mechanisms link text to duration through private information and reporting incentives.",
        note=cite("Rogers & Stocken"))
    say("A reader could update the weight given to a new date using the accuracy and length of the firm’s prior "
        "forecast record. Filing history alone cannot support that inference. A firm can repeatedly file late "
        "and still meet every date it announced. Our proposed reputation measure therefore requires previously "
        "observable promises with matured outcomes.", note=cite("Hutton & Stocken"))

    h("7. Hypothesis development")
    say("H1. Among notices with comparable observed histories, expectation and reason indicators jointly improve "
        "risk ranking. We examine the paired change in area under the curve (AUC) and check whether probability "
        "loss also falls. A gain for this block could arise from severity or from the availability of text.")
    say("H2. Given these indicators, additional narrative attributes improve predictive performance. Repetitive "
        "language, weak measures of specificity and offsetting severity effects could instead leave little gain. "
        "Both H1 and H2 are exploratory because historical outcomes were already available during reconstruction.")
    say("H3. A specific target is more informative for firms with a longer record of meeting comparable targets. "
        "This hypothesis remains prospective. Testing it requires dated commitments, revisions and past "
        "fulfillment decisions that an outside observer could have made at each forecast origin.")

    h("8. Data and sample construction")
    say(f"The supplied extract contains {n(inv['raw_rows'])} rows and {n(inv['raw_columns'])} fields. Normalizing "
        f"the notice type excludes {n(inv['notice_forms']['NT 10-Q'])} quarterly notices. The remaining annual "
        f"records span {n(inv['unique_gvkey'])} supplied firm identifiers. We retain all candidate rows, including "
        f"{n(inv['duplicate_period_extra_rows'])} additional records sharing a firm and reporting period. "
        f"An associated annual form can be a historical variant, transition report or amendment. "
        f"That field does not determine notice eligibility.", note="Inventory summary, original form counts and duplicate-period ledger in output/audit/01_inventory_summary.json.")
    say(f"The historical preparation lost {n(select['missing_text'])} rows without text and {n(select['collapsed_firm_year'])} "
        f"through firm-year consolidation. Of the latter, {n(prior['collapsed_distinct_period'])} involved distinct periods. "
        f"The resulting {n(select['retained'])} observations serve only for replay. The new analysis preserves "
        f"row identity through all joins and records each exclusion against a specific analysis.",
        note="Historical replay, output/historical/summary.json, disposition and collapsed periods. See also Original Pipeline Audit.")
    u = out / "audit/universe/summary.json"
    if u.is_file():
        universe = json.loads(u.read_text(encoding="utf-8-sig"))
        say(f"The independent SEC index reconstruction covers {n(universe['study_quarters'])} of 100 study quarters "
            f"and records {n(universe['index_notices'])} indexed annual notices. Across the staged sources, "
            f"{n(universe['source_consistent_candidates'])} cases meet the source consistency criteria and "
            f"{n(universe['unresolved'])} remain unresolved. Supporting quarters outside 2000–24 supply history "
            f"or follow-up only. Index counts cannot establish which supplied firms match or how many notices a "
            f"vendor omitted.", note="SEC universe ledger, output/audit/universe/summary.json and quarters.csv. The index and supplied extract use separate identifiers.")
    h("Table 1. Sample sizes by purpose", 2)
    p.table(["Population or analysis", "Records", "Selection basis"], [
        ["Annual candidates", n(total), "Normalized annual notice type"],
        ["Association sample", n(eligibility["eligible_econometrics"]), "Plausible form, period and timing"],
        ["Complete regression", n(base["n"]), "Observed model inputs"],
        ["Prediction sample", n(sum(members.values())), "Later resolution and cutoff still open"],
        ["Training", n(members["train"]), "Resolved before 2020"],
        ["Pending at origin", n(members["pending_at_origin"]), "Excluded from model fitting"],
        ["Evaluation", n(members["evaluate"]), "Eligible 2020–24 notices"],
    ], [2.05, .9, 3.5])
    say("The regression and prediction rows describe separate selections. The final three rows partition the "
        "prediction sample. Conditioning on observed resolution can remove the most difficult cases.",
        note="Sample construction, output/tables/10_attrition.csv. Prediction membership, output/tables/ml/membership.csv, main column.")

    h("9. Variable definitions")
    desc = one(rows("11_summary"), variable="provided_delay")
    say(f"Delay equals the supplied filing date minus the supplied due date. Its median is {int(float(desc['50%']))} days "
        f"and its mean is {num(desc['mean'],1)}. We preserve the full range of {num(desc['min'],0)} to "
        f"{num(desc['max'],0)} days, including {n(flags['negative_provided_delay'])} negative values and "
        f"{n(flags['provided_delay_over_365'])} over one year. The provisional outcome equals one when delay exceeds "
        f"15 days. The historical 21-day cutoff coincides with the upper quartile. It cannot identify legal lateness.",
        note="Descriptive statistics, output/tables/11_summary.csv and 11_delay.csv. Historical cutoff in output/historical/summary.json.")
    say(f"Time to resolution instead starts on the notice date. A commitment error would measure actual filing "
        f"minus a validated target date. Positive errors would indicate a missed date. The reviewed panel contains "
        f"{n(panel['fields']['commitment_date'])} target dates and {n(panel['fields']['regulatory_breach'])} "
        f"regulatory classifications. Unverified outcomes remain missing.",
        note="Reviewed evidence panel, output/audit/10_validated.json, fields.")
    say(f"The financial period ends after the notice for {n(flags['financial_period_after_notice'])} candidates. "
        "Even an earlier period end leaves open when the accounts became public. We exclude these supplied financial "
        "controls from forecasts. Their omission also leaves financial distress as a potential confounder.")

    h("10. Disclosure measurement methodology")
    say("A filing-expectation cue marks a textual pattern. It may describe a conditional plan. We retain evidence "
        "spans to distinguish the action, responsible party, timing, negation and qualification. Reason categories "
        "can overlap. Word counts capture length, while references to organizations and milestones are candidates "
        "for measuring detail. Financial dictionaries require context, and neither length nor tone measures integrity.",
        note=cite("Loughran & McDonald", "Hope, Hu"))
    say(f"Among {n(text['usable'])} usable texts, the rules flag {n(text['date_screens'])} date candidates, "
        f"{n(text['revision_cues'])} revision cues and {n(text['withdrawal_cues'])} withdrawal cues. "
        f"These counts can overlap. A date may refer to the fiscal period or an earlier event. "
        f"The pilot assigns {n(pilot['pilot_n'])} cases, with {n(pilot['validated_n'])} independently validated. "
        "Separate coders should review the source language without seeing outcomes, record disagreements and freeze "
        "the codebook before evaluating precision and recall on untouched records.",
        note="Disclosure audit and blind pilot summaries, output/audit/disclosure/summary.json and output/audit/pilot/summary.json.")

    h("11. Econometric methodology")
    say("The main linear probability model relates the delay indicator to a filing-expectation cue, accounting and "
        "audit terms, log text length and repeat status. Notice-year and industry indicators absorb differences in "
        "average risk across those groups. Multiplying a binary regressor’s coefficient by 100 gives the fitted "
        "percentage-point difference holding the remaining regressors fixed.")
    say(f"We cluster uncertainty by supplied firm identifier and examine sensitivity to year dependence. "
        f"Holm adjustment covers {n(stats['terms'])} reported contrasts across {n(stats['models'])} exploratory "
        "specifications. The confidence intervals remain pointwise. Neither clustering nor adjustment removes "
        "unobserved differences in the complexity of the underlying audit.", note=cite("Petersen ("))
    say(f"Verified follow-up covers {n(risk['covered'])} supplied candidates. A duration model would require "
        "credible observation ends for unresolved notices and separate adjudication of competing events. "
        "Treating a missing report as a filing on the last day of the sample would distort the risk set.",
        note="Competing-risk intake, output/audit/risks/summary.json.")

    h("12. Machine learning methodology")
    h("Table 2. Nested information sets at the notice date", 2)
    p.table(["Set", "Added information"], [
        ["H", "Prior notice and resolved counts, mean and last observable delay, history length and repeat status."],
        ["HS", "H plus five expectation cues, seven reason flags and an unavailable-text indicator."],
        ["HSN", "HS plus word and sentence measures, long-word share, detail, date, organization, milestone and boilerplate counts."],
    ], [.85, 5.6])
    say("We fit penalized logistic models, random forests and boosted trees on identical events. At each training "
        "origin, both notice and resolution must precede the cutoff. Training folds determine imputation and scaling. "
        "We choose tuning parameters by mean log loss across expanding evaluations in 2010–12, 2013–15 and 2016–19, "
        "using labels available before 2020. We then freeze the models for 2020–24.",
        note="Chronological prediction design, docs/ML.md, input sets and time selection. Fold assignments and scores in output/tables/ml.")
    say(f"AUC measures ranking. Brier score averages squared probability errors, and log loss penalizes confident "
        f"errors especially heavily. Lower losses are preferable. We resample entire evaluation firms together "
        f"across models in {n(bench['draws'])} paired draws. Percentile intervals condition on fitted models. "
        "They omit refitting uncertainty, common calendar shocks and adjustment across forecast comparisons.",
        note=cite("Gneiting & Raftery"))

    h("13. Empirical results")
    h("Table 3. Associations with the provisional outcome", 2)
    labels = {"filing_expectation":"Expectation", "reason_accounting":"Accounting", "reason_audit":"Audit",
              "repeat_filer":"Repeat filer", "log_words":"Log length"}
    p.table(["Variable", "Points", "SE", "95% interval", "Raw p", "Holm p"], [
        [labels[r["term"]], num(r["estimate"],2,100), num(r["se"],2,100),
         ci(r,2,100,("lower","upper")), *["<0.001" if float(r[k])<.001 else num(r[k]) for k in ("p","p_holm")]]
        for r in models if r["spec"]=="linear_probability"], [1.45,.8,.65,1.85,.8,.9])
    say(f"In {n(base['n'])} observations across {n(base['firms'])} firm identifiers, the estimated difference for "
        f"the expectation cue is {num(base['estimate'],2,100)} percentage points. Its interval includes both a "
        f"reduction and an increase. Accounting language has a larger positive association of "
        f"{num(accounting['estimate'],2,100)} points. Difficult accounting work could drive both this wording and "
        f"the eventual delay. The coefficients and firm-clustered standard errors use percentage points.",
        note="Table 3 draws on output/tables/12_estimates.csv, linear_probability. Independent verification in output/tables/independent/coefficients.csv.")
    h("Table 4. Predictive performance in 2020–24", 2)
    p.table(["Estimator", "AUC, H", "AUC, HS", "AUC, HSN", "Brier, HSN", "Log loss, HSN"],
            [[label, *[num(one(metrics,model=f+"_"+s)[m],4) for s,m in
                       [("H","roc_auc"),("HS","roc_auc"),("HSN","roc_auc"),("HSN","brier"),("HSN","log_loss")]]]
             for f,label in families], [1.35,.85,.95,1.0,1.1,1.2])
    say(f"The evaluation includes {n(test['firms'])} firms. The observed proxy rate is "
        f"{num(test['positives']/test['rows'],1,100)}%. A constant forecast using the mature training rate has "
        f"Brier score {num(one(metrics,model='Prior_Constant')['brier'],4)}. Discrimination remains modest even "
        "with all features. Better ranking need not translate into smaller probability errors.",
        note="Table 4 and figure 1 use output/tables/ml/metrics.csv and curves.csv, main chronological evaluation.")
    h("Table 5. Paired changes in AUC with 95% intervals", 2)
    p.table(["Estimator", "HS − H", "Interval", "HSN − HS", "Interval"], [
        [label, num(a["estimate"],4), ci(a), num(b["estimate"],4), ci(b)]
        for f,label in families for a,b in [(change(f,"HS","H"),change(f))]], [1.25,.8,1.75,.9,1.75])
    say("All four point estimates rise when we add reasons, expectations and text availability. Only the two "
        "tree models have pointwise intervals above zero for that step. Adding detail and style then gives "
        "mixed signs. H1 receives limited support for this proxy. H2 lacks a consistent gain. Neither comparison "
        "uses a fully verified institutional and financial baseline.",
        note="Paired AUC differences, output/tables/ml/paired.csv. Each change uses identical evaluation notices.")
    p.figure(out/"figures/ml/heldout_curves.png", "Figure 1. Chronological evaluation of the provisional delay outcome. Source data come from the common evaluation cohort.")

    h("14. Robustness analysis")
    basic = one(sensitivity,scenario="Supplied threshold")
    rolled = one(sensitivity,scenario="Calendar screen")
    alternative = one(sensitivity,scenario="After notice >15 days")
    say(f"Under assumed eligibility, rolling both calendar endpoints changes {n(deadlines['all_label_changes'])} "
        f"classifications across the full extract. In the complete regression sample the positive share moves "
        f"from {num(basic['prevalence'],1,100)}% to {num(rolled['prevalence'],1,100)}%. Starting the clock on "
        f"the notice date changes the expectation coefficient to {num(alternative['estimate'],2,100)} points. "
        f"That result addresses the reader’s waiting time and cannot settle legal timeliness.",
        note="Deadline scenarios, output/audit/deadlines/summary.json. Figure 2 uses output/tables/independent/sensitivity.csv.")
    p.figure(out/"figures/independent/sensitivity.png", "Figure 2. Sensitivity of the expectation coefficient to timing, sample definition and clustering. Intervals are pointwise.")
    bound = stats["unadjusted_selection_gap_bounds"]
    crossing = one(rows("independent/misclassification"),scenario="Supplied threshold",term="filing_expectation",k="0")
    say(f"Allowing excluded cases with observed text to take either outcome yields an unadjusted expectation "
        f"gap between {num(bound[0],2,100)} and {num(bound[1],2,100)} points. Separately, with the fitted design "
        f"fixed, changing {n(crossing['first_zero_crossing'])} strategically selected labels can move the adjusted "
        "coefficient through zero. These calculations describe vulnerability to selection and measurement errors. "
        "They do not estimate how often errors occurred.", note="Independent diagnostics, selection.csv and misclassification.csv in output/tables/independent.")
    lex = [change("Ridge","HSN_text","HSN",period=t,data=extra) for t in ("main","pre_cutoff","unseen_firm")]
    say(f"A separate ridge model adds training-derived word and word-pair frequencies to HSN. Its paired AUC "
        f"change is {num(lex[0]['estimate'],4)} {ci(lex[0])}. Removing notices on the cutoff day yields "
        f"{num(lex[1]['estimate'],4)}. Restricting evaluation to firms absent from mature training yields "
        f"{num(lex[2]['estimate'],4)}. These overlapping comparisons revisit the same historical period.",
        note="Additional prediction benchmarks, output/tables/benchmarks/paired.csv, Ridge_HSN_text versus Ridge_HSN. Vocabulary fitted within each training fold.")

    h("15. Capital-market implications")
    m = one(market,window="car_neg1to1_v",scope="available")
    clean = one(market,window="car_neg1to1_v",scope="report_later")
    say(f"The archived series labeled value-weighted has a mean three-day cumulative abnormal return of "
        f"{num(m['mean'],2,100)}% across {n(m['n'])} matched observations. The firm- and date-clustered 95% "
        f"interval is {ci(m,2,100)} percentage points. A report falls within one calendar day in "
        f"{n(m['near_report'])} cases. The remaining {n(clean['n'])} have a mean of "
        f"{num(clean['mean'],2,100)}%. These are summaries of stored returns on a selected subset.",
        note="Archived market review, output/tables/market_review/means.csv, three-day value-weighted series, available and report_later rows.")
    say("Missing security histories and daily inputs prevent independent attribution of these movements. "
        "A new event study would assign the public notice to its trading session and separately date any revision, "
        "missed target and report. Overlapping disclosures can move prices inside a longer window. A long-window "
        "return alone gives no evidence of delayed investor attention.")

    h("16. Research limitations")
    say("The analysis conditions twice on selection. Firms first appear in an extract of notices, then enter "
        "prediction only when we observe a plausible resolution. A firm that never files could be precisely the "
        "case a reader most needs to identify. Its absence could change both the frequency of long delays and "
        "the usefulness of the language. The available bounds exclude issuers entirely absent from the source.")
    say("The historical record starts partway through many firms’ lives. A first observed notice may follow "
        "earlier unobserved notices. Repeated text, changing deadlines, incomplete financial histories and the "
        "lack of independent coding limit generalization. The test period has already informed exploratory work. "
        "Confirmation requires newly observed notices, a locked design and forecasts recorded before outcomes mature.")

    h("17. Conclusion")
    say("The distinction between what a disclosure says and how it says it changes the reading of the evidence. "
        "The block containing reasons and expectations shows some promise for ranking subsequent delays. "
        "Additional detail and style measures yield small, uncertain changes. The strongest next test would compare "
        "specific, independently coded commitments against verified deadlines and prior fulfillment on a population "
        "that retains unresolved notices. Until then, the evidence supports no managerial trust score.")

    h("18. Verified references")
    say("The references below distinguish published studies, working papers and practitioner evidence. "
        "The literature audit records the extent of source review and the limitations of each comparison.")
    for entry,url in sorted(works.values()):
        identifier = url.removeprefix("https://doi.org/")
        say(entry + (" DOI " + identifier if identifier != url else ""))
    say("U.S. Securities and Exchange Commission. Form 12b-25, Notification of Late Filing, parts II–IV. "
        "Exchange Act Rule 12b-25, 17 C.F.R. § 240.12b-25(a)–(c). Links appear in section 4.")

    h("19. Technical appendices")
    h("A. Historical replication",2)
    check = prior["numeric_checks"]
    say(f"Of {n(check['examined'])} numeric cells examined in {n(check['tables'])} archived tables, "
        f"{n(check['agreeing'])} agree with the replay. Reconstructing the arithmetic from stored components "
        "leaves their original coding unresolved. The separate random-split prediction replay also retains an "
        "unexplained discrepancy in boosting performance. Historical results are unsuitable as prospective benchmarks.",
        note="Historical numeric checks in output/historical/summary.json. Model discrepancies in output/historical/ml/differences_from_archive.csv.")
    h("B. Independent numerical checks",2)
    say(f"A second implementation checked {n(stats['terms'])} econometric contrasts and "
        f"{n(stats['forecast_checks'])} forecast evaluations. The largest absolute metric discrepancy was "
        f"{stats['max_metric_error']:.2g}. These checks use the same source records and saved predictions. "
        "They verify calculations conditional on the data and specifications, without independently retraining "
        "the models or validating the event dates.", note="Statistical audit, output/audit/independent/stats.json and docs/STATISTICS_AUDIT.md.")

    h("20. Reproducibility statement")
    say(f"The project uses a dedicated 64-bit Python 3.12 environment and locked dependencies. Running "
        f"run_pipeline.ps1 from the project root records inputs, scripts, settings and output hashes. "
        f"The source extract has SHA-256 prefix {inv['source_sha256'][:16]} and the frozen analysis file "
        f"has prefix {stats['dataset_sha256'][:16]}. The supplementary benchmark seed is {bench['seed']}. "
        "The local manifest stores full identifiers. Reproduction requires authorized access to the underlying "
        "data. The analysis files preserve unresolved cases separately from estimated outcomes.")
    p.save(target)


if __name__ == "__main__":
    project = Path(__file__).resolve().parents[1]
    build(project, project / "output/final/REVISED_MANUSCRIPT.docx")
