"""Independent SEC review, timing and selection checks. All row-level outputs are private."""
from __future__ import annotations

from bisect import bisect_left
from collections import defaultdict
from datetime import timedelta
import json
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from src.data.evidence import ACC, FORMS, HEX, bundle, day, instant
from src.data.public_facts import TAGS
from src.data.sec_transport import fingerprint, read_plan
from src.utils.core import KEY, ROOT, digest, require, save, strings

PAIR = ["cik", "accession"]
NY = ZoneInfo("America/New_York")
DOC_FLAGS = {"annual_document_unconfirmed", "annual_header_clock_unconfirmed",
             "notice_document_unconfirmed", "notice_header_clock_unconfirmed"}


def distinct(d: pd.DataFrame, keys: list[str]) -> None:
    require(d[keys].ne("").all().all() and not d.duplicated(keys).any(), f"Blank or duplicate {keys}")


def attach(left: pd.DataFrame, right: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    """Attach an exact subset only, with stable order and no field collisions."""
    distinct(left, keys)
    distinct(right, keys)
    require(set(left).intersection(right) == set(keys), "Ambiguous column")
    out = left.merge(right, on=keys, how="left", validate="1:1", indicator=True)
    require(int(out._merge.eq("both").sum()) == len(right), "Orphan evidence")
    return out.drop(columns="_merge").fillna("")


def screen_events(events: pd.DataFrame) -> pd.DataFrame:
    """Metadata correspondence never populates the reviewed endpoint fields."""
    d = events.copy()
    distinct(d, PAIR)
    require(d.form.eq("NT 10-K").all(), "Unexpected SEC form")
    require(d.cik.str.fullmatch(r"[0-9]{10}").all() and d.accession.str.fullmatch(ACC).all(),
            "Malformed issuer or accession")
    d["notice_year"] = d.filed.str[:4].replace("", "date_conflict")
    d["indexed"] = d.index_count.eq("1")
    d["metadata_notice"] = (d.indexed & d.submissions_count.eq("1") & d.period.ne("") &
                            d.period.le(d.filed) & d.accepted_utc.ne("") & d.duplicate_accession.eq("False"))
    flags = d["flags"].map(lambda s: set(s.split("|")) - {""})
    d["metadata_pair"] = (d.metadata_notice & d.history_complete.eq("True") &
                          d.original_count.eq("1") & d.original_form.isin(FORMS) &
                          d.original_accession.str.fullmatch(ACC) & d.original_accession.ne(d.accession) &
                          d.index_confirmed.eq("True") & d.original_filed.ge(d.filed) &
                          d.original_accepted_utc.gt(d.accepted_utc) &
                          flags.map(lambda x: x <= DOC_FLAGS))
    d["notice_doc"] = d.document_sha256.str.fullmatch(HEX)
    d["annual_doc"] = d.original_document_sha256.str.fullmatch(HEX)
    d["documents_aligned"] = d.metadata_pair & d.notice_doc & d.annual_doc & d["flags"].eq("")
    d["notice_acceptance_before_filing_day"] = [
        instant(stamp).astimezone(NY).date() < day(filed) if stamp and filed else ""
        for stamp, filed in zip(d.accepted_utc, d.filed, strict=True)]
    return d


def indexed_history(d: pd.DataFrame, support: pd.DataFrame) -> pd.DataFrame:
    """Earlier distinct indexed accessions by CIK, with no outcomes and no date ties."""
    require(support.form.eq("NT 10-K").all(), "Invalid history scope")
    observed = pd.concat([d.loc[d.indexed & d.filed.ne(""), PAIR+["filed"]],
                          support.loc[support.origin.eq("index") & support.filed.lt("2000"), PAIR+["filed"]]])
    dates = defaultdict(list)
    for cik, _, when in observed.loc[~observed.duplicated(PAIR, keep=False)].itertuples(index=False, name=None):
        dates[cik].append(day(when))
    for values in dates.values():
        values.sort()
    rows = []
    for r in d.itertuples():
        rec = dict(cik=r.cik, accession=r.accession)
        if r.filed and r.indexed:
            values, today = dates[r.cik], day(r.filed)
            count = bisect_left(values, today)
            rec["earlier_indexed_nt"] = count
            rec["days_from_last_indexed_nt"] = (today-values[count-1]).days if count else ""
            for n in (365, 1095, 1825):
                rec[f"earlier_indexed_nt_{n}d"] = count-bisect_left(values, today-timedelta(days=n))
        rows.append(rec)
    return pd.DataFrame(rows, columns=PAIR + ["earlier_indexed_nt", "days_from_last_indexed_nt",
                         "earlier_indexed_nt_365d", "earlier_indexed_nt_1095d", "earlier_indexed_nt_1825d"])


def source_map(frozen: pd.DataFrame, history: pd.DataFrame, bridge: pd.DataFrame) -> pd.DataFrame:
    """Keep historical filters and modern linkage screens on the full supplied denominator."""
    require(frozen.FORM_FKEY.str.strip().str.upper().eq("NT 10-K").all(), "Unexpected vendor form")
    require(len(frozen) == len(history) == len(bridge), "Source ledger lost cases")
    d = attach(frozen, history[[KEY, "historical_status"]], [KEY])
    require(set(d.historical_status) <= {"retained", "collapsed_firm_year", "missing_text"}, "Archive statuses")
    d = attach(d, bridge.drop(columns=["gvkey", "notice_date"]), [KEY])
    require(d.report_period.eq(d.source_period).all(), "Source period mismatch")
    flags = d[["contradictory_firm", "competing_firm", "reused_accession"]]
    require(flags.isin(["True", "False"]).all().all(), "Missing bridge review flags")
    d["source_lead"] = d.status.str.endswith("lead") & flags.eq("False").all(axis=1)
    d["retained"] = d.historical_status.eq("retained")
    return d


def ordered_stamps(earlier: str, later: str) -> bool:
    """An unreadable, equal or reversed timestamp cannot support a chronology check."""
    try:
        return instant(earlier) < instant(later)
    except (ValueError, TypeError):
        return False


def finance(detail: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Review candidate version scope and denominators without supplying model inputs."""
    d = detail.rename(columns={"notice_accession": "accession"})
    distinct(d, PAIR+["field"])
    require(set(d.field) <= set(TAGS) and d.unit.eq("USD").all() and d.taxonomy.eq("us-gaap").all(),
            "Unknown fact field, unit or taxonomy")
    require((d.selected_filed.lt(d.notice_filed) & d.original_filed.le(d.selected_filed) &
             (d.notice_period.eq("") | d.period_end.lt(d.notice_period))).all(),
            "Late or future fiscal release")
    header = ["selected_accession", "selected_filed", "selected_accepted_raw", "selected_form",
              "period_end", "notice_period", "notice_filed", "notice_accepted_raw", "member_sha256"]
    one = d[PAIR+header].drop_duplicates()
    distinct(one, PAIR)
    require(d.groupby(PAIR).size().eq(len(TAGS)).all(), "Incomplete set of candidate fact statuses")
    valid = d[d.status.eq("candidate")].copy()
    valid["amount"] = pd.to_numeric(valid.value, errors="raise")
    require(np.isfinite(valid.amount).all(), "Invalid amount")
    values = valid.pivot(index=PAIR, columns="field", values="amount").reindex(columns=list(TAGS))
    summaries = []
    for field in TAGS:
        nums = values[field].dropna()
        block = d[d.field.eq(field)]
        summaries.append(dict(field=field, selected_versions=len(one), observed=len(nums),
                              missing_or_rejected=len(one)-len(nums), genuine_zeros=int(nums.eq(0).sum()),
                              negative=int(nums.lt(0).sum()), revised_version=int(
                                  (block.status.eq("candidate") & block.selected_form.str.endswith("/A")).sum()),
                              p01_usd=nums.quantile(.01), median_usd=nums.median(), p99_usd=nums.quantile(.99)))
    one = one.set_index(PAIR)
    one["fact_fields"] = values.count(axis=1).reindex(one.index, fill_value=0)
    one["candidate_for_size"] = values.assets.gt(0).reindex(one.index, fill_value=False)
    one["candidate_for_roa"] = one.candidate_for_size & values.net_income.reindex(one.index).notna()
    one["candidate_for_leverage"] = one.candidate_for_size & values[["current_debt", "long_debt"]].reindex(
        one.index).notna().all(axis=1)
    one["candidate_for_current_ratio"] = values.current_assets.reindex(one.index).notna() & (
        values.current_liabilities.reindex(one.index).gt(0))
    one["prior_period_and_clock"] = [
        bool(r.notice_period and r.period_end < r.selected_filed and r.selected_accepted_raw and r.notice_accepted_raw and
             ordered_stamps(r.selected_accepted_raw, r.notice_accepted_raw))
        for r in one.itertuples()]
    return one.reset_index(), pd.DataFrame(summaries)


def check_endpoint(r: object, cutoff: str, outcome: str, known: str) -> None:
    """Independently check regulatory and managerial labels against covered dates."""
    actual = day(r.actual_filing_date) if r.actual_filing_date else None
    end = day(r.observation_end) if r.observation_end else None
    date = day(cutoff) if cutoff else None
    expected = ""
    if date and r.competing_event != "1":
        if actual and actual <= date:
            expected = actual.isoformat()
        elif actual or (end and end > date):
            expected = (date+timedelta(days=1)).isoformat()
    label = str(int(actual is None or actual > date)) if expected else ""
    require((known, outcome) == (expected, label), "Unsubstantiated label or maturity day")


def response_clock(r: object) -> dict:
    """Public notice to official filing day. Preserve unknown, censoring and competing exits."""
    out = dict(public_to_filing_days="", public_origin_status="unknown_dissemination",
               resolution_15d="", resolution_30d="")
    if not r.public_at:
        return out
    origin = instant(r.public_at)
    start = origin.astimezone(NY).date()
    actual = day(r.actual_filing_date) if r.actual_filing_date else None
    end = day(r.observation_end) if r.observation_end else None
    competing = day(r.competing_date) if r.competing_date else None
    if actual and (instant(r.annual_accepted_utc) <= origin or actual < start):
        out["public_origin_status"] = "annual_already_accepted_or_date_conflict"
        return out
    if competing and competing <= start:
        out["public_origin_status"] = "preexisting_or_same_day_exit"
        return out
    if actual:
        out["public_to_filing_days"] = (actual-start).days
    cutoff = r.extended_deadline or r.effective_due
    out["public_origin_status"] = ("review_deadline" if not cutoff else "cutoff_on_or_before_origin_day"
                                   if day(cutoff) <= start else "review_risk_set")
    for horizon in (15, 30):
        boundary = start+timedelta(days=horizon)
        if actual and actual <= boundary:
            out[f"resolution_{horizon}d"] = "filed"
        elif competing and competing <= boundary:
            out[f"resolution_{horizon}d"] = "competing"
        elif end and end >= boundary:
            out[f"resolution_{horizon}d"] = "observed_open"
    return out


def accepted(panel: pd.DataFrame, reviews: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Independent endpoint checks on the existing evidence contract."""
    require(panel.FORM_FKEY.str.strip().str.upper().eq("NT 10-K").all(), "Reviewed population")
    verified = panel.confidence.isin(["verified_original", "verified_open"])
    require(verified.eq(panel.notice_accession.ne("")).all(), "Disputed notice status")
    v = panel.loc[verified].copy()
    rules = reviews["deadlines"][[KEY, "notice_accession", "filer", "eligible", "relief_due",
                                  "calendar_sha256", "eligibility_sha256", "status_sha256", "relief_sha256"]]
    v = attach(v, rules, [KEY, "notice_accession"])
    market = reviews["market_events"][[KEY, "notice_accession", "public_at", "proof_sha256"]].rename(
        columns={"proof_sha256": "public_time_proof_sha256"})
    v = attach(v, market, [KEY, "notice_accession"])
    targets = []
    for r in v.itertuples():
        actual = r.actual_filing_date
        require(bool(actual) == (r.confidence == "verified_original"), "Invalid filing status")
        require(bool(r.effective_due) == bool(r.filer), "Unreviewed deadline")
        check_endpoint(r, r.extended_deadline or r.effective_due, r.regulatory_breach, r.legal_available_date)
        check_endpoint(r, r.commitment_date, r.commitment_breach, r.commitment_available_date)
        if r.pit_status == "matched":
            require(instant(r.pit_public_utc) <= instant(r.pit_available_utc) < instant(r.notice_accepted_utc)
                    and day(r.pit_period_end) < day(r.report_period), "Post-origin financial evidence")
        if r.public_at:
            require(instant(r.public_at) >= instant(r.notice_accepted_utc), "Release precedes acceptance")
        result = dict(source_record_id=r.source_record_id,
                      observed_status="filed" if actual else ("competing" if r.competing_event == "1" else
                            ("right_censored" if r.right_censored == "1" else "unresolved")),
                      verified_filing_day_gap=(day(actual)-day(r.notice_date)).days if actual else "",
                      extension_miss=r.regulatory_breach if r.eligible == "1" else "",
                      signed_commitment_error=(day(actual)-day(r.commitment_date)).days
                          if actual and r.commitment_date else "")
        result.update(response_clock(r))
        targets.append(result)
    return attach(v, pd.DataFrame(targets, columns=[KEY, "observed_status", "verified_filing_day_gap",
                  "extension_miss", "signed_commitment_error", "public_to_filing_days", "public_origin_status",
                  "resolution_15d", "resolution_30d"]), [KEY])


def summarize_selection(source: pd.DataFrame, sec: pd.DataFrame) -> pd.DataFrame:
    """Selection differences. Issuer-clustered sandwich SE of a difference of proportions."""
    rows = []
    def add(scope: str, comparison: str, linked: pd.Series, cluster: pd.Series,
            fields: dict[str, pd.Series]) -> None:
        for name, flag in fields.items():
            n1, n0 = int(linked.sum()), int((~linked).sum())
            y1, y0 = int((flag & linked).sum()), int((flag & ~linked).sum())
            row = dict(scope=scope, grouping=comparison, indicator=name, included_n=n1, other_n=n0,
                       included_hits=y1, other_hits=y0, included_rate=y1/n1 if n1 else "",
                       other_rate=y0/n0 if n0 else "", difference="", issuer_clusters=cluster.nunique(),
                       cluster_se="", lower95="", upper95="")
            if n1 and n0 and row["issuer_clusters"] > 1:
                diff = y1/n1-y0/n0
                residual = (flag.astype(float)-y1/n1).where(linked, 0)/n1 - (
                    flag.astype(float)-y0/n0).where(~linked, 0)/n0
                totals = residual.groupby(cluster).sum()
                se = float(np.sqrt(totals.dot(totals)*len(totals)/(len(totals)-1)))
                row.update(difference=diff, cluster_se=se, lower95=diff-1.96*se, upper95=diff+1.96*se)
            rows.append(row)
    common = dict(before_2009=source.notice_date.str[:4].lt("2009"),
                  missing_text=source.missing_narrative.eq("True"),
                  historical_or_special_form=source.AC_FORM_FKEY.ne("10-K"),
                  negative_delay=source.negative_provided_delay.eq("True"),
                  over_year=source.provided_delay_over_365.eq("True"),
                  financial_period_after_nt=source.financial_period_after_notice.eq("True"))
    add("supplied", "retained", source.retained, source.gvkey, common)
    add("supplied", "source_lead", source.source_lead, source.gvkey, common)
    independent = dict(before_2009=sec.notice_year.lt("2009"), missing_period=sec.period.eq(""),
                       no_observed_original=sec.original_count.eq("0"),
                       notice_clock_missing=sec.accepted_utc.eq(""), duplicate_period=sec.duplicate_period.eq("True"),
                       incomplete_history=sec.history_complete.ne("True"), metadata_pair=sec.metadata_pair,
                       no_candidate_facts=~sec.candidate_financial,
                       repeated_indexed_notice=pd.to_numeric(sec.earlier_indexed_nt, errors="coerce").gt(0))
    add("SEC", "source_lead", sec.source_lead, sec.cik, independent)
    add("SEC", "candidate_financial", sec.candidate_financial, sec.cik,
        {k: v for k, v in independent.items() if k != "no_candidate_facts"})
    return pd.DataFrame(rows)


def notice_coverage(sec: pd.DataFrame, source: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Separate sequential attrition from overlapping evidence gates."""
    stages = []
    for name, frame, screens in [
        ("supplied historical", source, ["retained"]),
        ("supplied bridge", source, ["source_lead"]),
        ("SEC metadata to documented pair", sec, ["indexed", "metadata_notice", "metadata_pair",
                                                    "documents_aligned", "verified_original"]),
        ("SEC reviewed notice to primary outcome", sec, ["verified_notice", "reviewed_deadline",
                                                         "regulatory_observed", "strict_prediction"])]:
        current = pd.Series(True, index=frame.index)
        for stage in screens:
            previous = int(current.sum())
            current &= frame[stage]
            stages.append(dict(path=name, gate=stage, initial=len(frame), entering=previous, remaining=int(current.sum()),
                               screened_out=previous-int(current.sum())))
    fields = ["indexed", "metadata_notice", "metadata_pair", "notice_doc", "annual_doc",
              "documents_aligned", "source_lead", "candidate_financial", "prior_period_and_clock",
              "candidate_for_size", "candidate_for_roa", "candidate_for_leverage", "candidate_for_current_ratio",
              "verified_notice", "verified_original", "public_origin", "reviewed_deadline", "regulatory_observed",
              "extension_observed", "commitment_observed", "reviewed_followup", "reviewed_pit", "strict_prediction"]
    metrics = [dict(evidence=k, denominator=len(sec), observed=int(sec[k].sum()),
                    absent_or_ineligible=int((~sec[k]).sum()), share=sec[k].mean()) for k in fields]
    return pd.DataFrame(stages), pd.DataFrame(metrics)


def reconcile(sec: pd.DataFrame, source: pd.DataFrame, reviewed: pd.DataFrame,
              versions: pd.DataFrame, history: pd.DataFrame) -> pd.DataFrame:
    leads = source.loc[source.source_lead, ["candidate_cik", "nt", KEY, "status", "retained"]].rename(
        columns={"candidate_cik": "cik", "nt": "accession", KEY: "screened_source_id",
                 "status": "lead_strength", "retained": "lead_retained"})
    d = attach(sec, leads, PAIR)
    d["source_lead"] = d.screened_source_id.ne("")
    d = attach(d, history, PAIR)
    d = attach(d, versions, PAIR)
    d["candidate_financial"] = pd.to_numeric(d.fact_fields, errors="coerce").gt(0)
    for name in ["prior_period_and_clock", "candidate_for_size", "candidate_for_roa",
                 "candidate_for_leverage", "candidate_for_current_ratio"]:
        d[name] = d[name].eq(True)
    fields = ("verified_cik notice_accession annual_accession notice_date report_period notice_accepted_utc "
              "annual_accepted_utc notice_document_sha256 annual_document_sha256 confidence actual_filing_date "
              "filer eligible statutory_deadline effective_due relief_due extended_deadline public_at pit_status "
              "statutory_delay extension_miss regulatory_breach commitment_date commitment_breach observed_status "
              "verified_filing_day_gap signed_commitment_error right_censored observation_end competing_date "
              "competing_type duration_days outcome_available_date legal_available_date commitment_available_date "
              "public_to_filing_days public_origin_status resolution_15d resolution_30d "
              "eligible_strict_prediction").split()
    accepted_rows = reviewed[[KEY]+fields].rename(columns={"verified_cik": "cik", "notice_accession": "accession"})
    d = attach(d, accepted_rows, PAIR)
    d["verified_notice"] = d[KEY].ne("")
    d["verified_original"] = d.confidence.eq("verified_original")
    for mask, pairs in [(d.verified_notice, [("period", "report_period"), ("filed", "notice_date"),
                        ("accepted_utc", "notice_accepted_utc"), ("document_sha256", "notice_document_sha256")]),
                        (d.verified_original, [("original_filed", "actual_filing_date"),
                         ("original_accession", "annual_accession"), ("original_accepted_utc", "annual_accepted_utc"),
                         ("original_document_sha256", "annual_document_sha256")])]:
        for a, b in pairs:
            require((d.loc[mask, a].ne("") & d.loc[mask, a].eq(d.loc[mask, b])).all(),
                    f"Independent sources disagree with reviewed {b}")
    d["public_origin"] = d.public_at.ne("")
    d.loc[~d.public_origin, "public_origin_status"] = "unknown_dissemination"
    d["reviewed_deadline"] = d.effective_due.ne("")
    d["regulatory_observed"] = d.regulatory_breach.ne("")
    d["extension_observed"] = d.extension_miss.ne("")
    d["commitment_observed"] = d.commitment_breach.ne("")
    d["reviewed_followup"] = d.observation_end.ne("")
    d["reviewed_pit"] = d.pit_status.eq("matched")
    d["strict_prediction"] = d.eligible_strict_prediction.eq("1")
    require((~d.strict_prediction | (d.public_origin & d.reviewed_pit & d.regulatory_observed)).all(),
            "Unqualified forecast was released")
    d["review_status"] = d.confidence.where(d.verified_notice, "awaiting_independent_review")
    d["review_flags"] = d["flags"].copy()
    for field, label in [("verified_notice", "issuer_or_notice_unreviewed"), ("public_origin", "dissemination_unreviewed"),
                         ("reviewed_deadline", "deadline_unreviewed"), ("reviewed_followup", "followup_unreviewed"),
                         ("reviewed_pit", "financial_vintage_unreviewed")]:
        d.loc[~d[field], "review_flags"] += "|"+label
    d["review_flags"] = d.review_flags.str.strip("|")
    return d


def provenance(sec: pd.DataFrame, notices: pd.DataFrame, reports: pd.DataFrame,
               index: pd.DataFrame, documents: pd.DataFrame) -> pd.DataFrame:
    """Long-form event provenance including alternative reports and all original source rows."""
    columns = PAIR + ["role", "origin", "form", "filed", "source_accession", "source_sha256"]
    nt = notices.copy()
    nt["role"] = "notice"
    nt["source_accession"] = nt.accession
    a = reports.rename(columns={"accession": "source_accession", "notice_accession": "accession"})
    a["origin"] = "submissions"
    parts = [nt[columns], a[columns]]
    for kind, frame in [("index", index), ("document", documents)]:
        keys = ["cik", "source_accession"]
        right = frame.rename(columns={"accession": "source_accession"})
        linked = a[PAIR+["role", "source_accession"]].drop_duplicates().merge(
            right[keys+["form", "filed", "source_sha256"]], on=keys, how="inner")
        linked["origin"] = kind
        parts.append(linked[columns])
    out = pd.concat(parts, ignore_index=True)
    require(out.source_sha256.str.fullmatch(HEX).all(), "Source fingerprint missing")
    keys = lambda f: set(zip(f.cik, f.accession))
    require(keys(sec) == keys(out) == keys(nt), "Untraced notice or orphan original")
    return out


def run(root: Path = ROOT) -> dict:
    audit = root/"output/audit"
    out = audit/"verification"
    inputs = {}

    def load(name: str, columns: list[str] | None = None):
        path = root/name
        inputs[name] = digest(path)
        if path.suffix == ".json":
            return json.loads(path.read_text(encoding="utf-8-sig"))
        if columns is not None:
            return pd.read_csv(path, usecols=columns, dtype=str, keep_default_na=False, encoding="utf-8-sig")
        return strings(path)

    def table(name: str, columns: list[str] | None = None):
        return load(f"output/audit/{name}.csv", columns)

    universe = load("output/audit/universe/summary.json")
    checked = load("output/audit/10_validated.json")
    bridge = load("output/audit/bridge/summary.json")
    facts = load("output/audit/public_facts/summary.json")
    for name, expected in universe["source_tables"].items():
        require(expected == digest(audit/"sec"/name), f"Stale SEC stage {name}")
    frozen = load("data/processed/10_events.csv", (KEY+" FORM_FKEY gvkey notice_date report_period AC_FORM_FKEY "
                  "missing_narrative negative_provided_delay provided_delay_over_365 financial_period_after_notice").split())
    source = source_map(frozen, load("output/historical/historical_disposition.csv"), table("bridge/candidate_pairs"))
    panel = load("data/processed/10_validated.csv")
    require(checked["panel_sha256"] == inputs["data/processed/10_validated.csv"] and
            checked["source_sha256"] == inputs["data/processed/10_events.csv"] and
            panel[KEY].tolist() == source[KEY].tolist(), "Evidence freeze mismatch")
    reviewed = accepted(panel, bundle(root/"data/external/validated/records"))
    events = screen_events(table("universe/events"))
    earlier = indexed_history(events, table("universe/support_notices"))
    versions, finance_summary = finance(load("data/interim/05_public_facts.csv"))
    require(facts["detail_sha256"] == inputs["data/interim/05_public_facts.csv"], "Stale financial ledger")
    d = reconcile(events, source, reviewed, versions, earlier)
    require(len(d) == universe["notices"] and d.cik.nunique() == universe["issuers"] and
            int(d.source_lead.sum()) == bridge["unique_screen"] and
            int(d.candidate_financial.sum()) == facts["matched_notices"], "Universe or linkage discrepancy")
    documents = table("sec/documents")
    trace = provenance(d, table("universe/notice_sources"), table("universe/annual_candidates"),
                       table("universe/annual_index", PAIR+["form", "filed", "source_sha256"]), documents)
    plan_path = audit/"bridge/document_sample.csv"
    plan = read_plan(plan_path)
    inputs["output/audit/bridge/document_sample.csv"] = digest(plan_path)
    require(fingerprint(plan) == bridge["plan_sha256"], "Pilot list mismatch")
    cached = set(documents.cik+"/"+documents.accession)
    missing = [x for x in plan if x.key not in cached]
    plan_frame = pd.DataFrame([x.record() for x in missing], columns=["kind", "key", "url", "max_bytes"])
    receipts = table("sec/sources")
    stage = load("output/audit/sec/summary.json")
    bulk = []
    for key in ["submissions", "companyfacts"]:
        path = f"data/external/public/edgar/{key}.json"
        if (root/path).is_file():
            entry = load(path)
            expected = stage.get("bulk", {}).get("source") if key == "submissions" else facts.get("archive_sha256")
            bulk.append(dict(kind=key, url=entry["url"], bytes=entry["bytes"], sha256=entry["sha256"],
                             selected=entry["sha256"] == expected, method="bulk", status=entry["status"],
                             finished_utc=entry["end"], receipt_sha256=inputs[path]))
    catalog = pd.concat([receipts, pd.DataFrame(bulk)], ignore_index=True)
    stages, coverage = notice_coverage(d, source)
    annual = d.groupby("notice_year").agg(sec_candidates=("accession", "size"), issuers=("cik", "nunique"),
        metadata_pairs=("metadata_pair", "sum"), source_leads=("source_lead", "sum"),
        candidate_financial=("candidate_financial", "sum"), verified_notices=("verified_notice", "sum"),
        verified_originals=("verified_original", "sum"), regulatory_observed=("regulatory_observed", "sum"))
    supplied = source.groupby(source.notice_date.str[:4].rename("notice_year")).agg(
        supplied=(KEY,"size"), historical_retained=("retained", "sum"))
    annual = annual.join(supplied, how="outer").fillna(0).astype(int).reset_index()
    selection = summarize_selection(source, d)
    flags = d.review_flags.str.split("|", regex=False).explode()
    counts = flags.loc[flags.ne("")].value_counts().rename_axis("reason").reset_index(name="n")
    counts["denominator"] = len(d)
    errors = d.loc[d.review_flags.ne(""), PAIR+["review_status", "review_flags", "original_count",
                       "notice_amendments", "annual_amendments", "duplicate_period", "transitions"]]
    outputs = {}
    for name, frame in [("sec_candidates", d), ("source_review", source), ("exceptions", errors),
                        ("verified_events", reviewed), ("provenance", trace), ("source_catalog", catalog),
                        ("pilot_outstanding", plan_frame), ("attrition", stages), ("coverage", coverage),
                        ("selection", selection), ("annual", annual), ("finance_coverage", finance_summary),
                        ("flag_counts", counts)]:
        path = out/(name+".csv")
        save(frame, path)
        outputs[path.name] = digest(path)
    summary = dict(status="REVIEWED_SUBSET" if len(reviewed) else "BLOCKED_DATA_REQUIRED",
                   source_candidates=len(source), historical_retained=int(source.retained.sum()),
                   sec_candidates=len(d), issuers=d.cik.nunique(), study_quarters=universe["study_quarters"],
                   supporting_quarters=universe["supporting_quarters"], source_leads=int(d.source_lead.sum()),
                   metadata_pairs=int(d.metadata_pair.sum()), matched_notice_documents=int(d.notice_doc.sum()),
                   matched_annual_documents=int(d.annual_doc.sum()), verified_notices=int(d.verified_notice.sum()),
                   verified_originals=int(d.verified_original.sum()), regulatory_observed=int(d.regulatory_observed.sum()),
                   extension_observed=int(d.extension_observed.sum()), commitment_observed=int(d.commitment_observed.sum()),
                   reviewed_pit=int(d.reviewed_pit.sum()), candidate_financial=int(d.candidate_financial.sum()),
                   public_origins=int(d.public_origin.sum()), strict_prediction=int(d.strict_prediction.sum()),
                   review_flags=dict(zip(counts.reason, counts.n)), review_queue=len(errors), pilot_targets=len(plan),
                   pilot_outstanding=len(missing), pilot_outstanding_sha256=fingerprint(missing),
                   failed_attempts=int(receipts.status.eq("failed").sum()), inputs_sha256=inputs,
                   outputs_sha256=outputs, network_requests=0, scope="Evidence audit only. No forecast authorization.")
    save(summary, out/"summary.json")
    return summary
