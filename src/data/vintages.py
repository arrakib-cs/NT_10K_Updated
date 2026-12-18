"""Offline intake of independently reviewed annual statement snapshots."""
from collections import defaultdict
from datetime import date
import json
import math
import re
import pandas as pd
from src.utils.core import KEY, checked_join, digest, require, strings

AMOUNTS = {
    "assets": ("Total assets", "Assets", "AT"),
    "sales": ("Annual net sales", "RevenueFromContractWithCustomerExcludingAssessedTax or Revenues", "SALE"),
    "net_income": ("Annual earnings attributable to parent", "NetIncomeLoss", "NI"),
    "equity": ("Closing parent equity", "StockholdersEquity", "SEQ"),
    "current_debt": ("Short debt including current maturities", "DebtCurrent or disjoint components", "DLC"),
    "long_debt": ("Noncurrent interest-bearing debt", "LongTermDebtNoncurrent", "DLTT"),
    "cash_sti": ("Cash, equivalents and short-term investments", "CashCashEquivalentsAndShortTermInvestments or disjoint components", "CHE"),
    "current_assets": ("Current assets", "AssetsCurrent", "ACT"),
    "current_liabilities": ("Current liabilities", "LiabilitiesCurrent", "LCT"),
    "rd": ("Annual research and development expense", "ResearchAndDevelopmentExpense", "XRD"),
    "capex": ("Gross annual cash outflow for PP&E", "PaymentsToAcquirePropertyPlantAndEquipment", "CAPX"),
    "operating_income": ("Annual operating income after depreciation", "OperatingIncomeLoss", "OIADP"),
}
RATIOS = dict(log_assets="ln(assets in USD)", roa="net_income/assets", roe="net_income/equity",
    debt_assets="(current_debt+long_debt)/assets", cash_assets="cash_sti/assets",
    current_ratio="current_assets/current_liabilities", rd_assets="rd/assets", capex_assets="capex/assets",
    operating_assets="operating_income/assets", working_capital_assets="(current_assets-current_liabilities)/assets")
FIELDS = ("vintage_id gvkey cik period_start period_end period_type source source_id release_type "
          "supersedes public_utc vendor_utc currency unit scope evidence_file evidence_sha256 locator").split()+list(AMOUNTS)
FEATURES = [f"pit_{x}_usd" for x in AMOUNTS] + [f"pit_{x}" for x in RATIOS]
META = ("status vintage_id source source_id period_start period_end release_type original_id "
        "original_public_utc public_utc available_utc quality_flags").split()
LINK = ["verified_cik", "notice_accession", "notice_accepted_utc"]
ACCESSION = r"[0-9]{10}-[0-9]{2}-[0-9]{6}"


def utc(value):
    require(re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,9})?(?:Z|[+-]\d\d:\d\d)", value),
            "Timestamp requires seconds and explicit offset")
    return pd.Timestamp(value).tz_convert("UTC")


def day(value):
    require(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value), "Invalid fiscal date format")
    return date.fromisoformat(value)


def issuer(gvkey, cik):
    for value, size in [(gvkey, 6), (cik, 10)]:
        require(re.fullmatch(rf"[0-9]{{1,{size}}}", value) and int(value) > 0, "Invalid issuer key")
    return gvkey.zfill(6), cik.zfill(10)


def amount(value):
    if value == "":
        return None
    require(re.fullmatch(r"-?\d+(?:\.\d+)?", value) and math.isfinite(float(value)), "Invalid USD value")
    return float(value)


def validate_panel(df, through):
    require(set(df.columns) == set(FIELDS) and len(df) > 0, "Invalid annual vintage schema or empty file")
    require(df.vintage_id.is_unique, "Ambiguous vintage ID")
    chains = defaultdict(list)
    for row in df.to_dict("records"):
        for key in ["vintage_id", "source_id", "locator", "evidence_file", "evidence_sha256"]:
            require(row[key].strip(), f"Missing vintage provenance: {key}")
        require(row["period_type"] == "FY" and row["currency"] == "USD"
                and row["unit"] == "ones" and row["scope"] == "consolidated",
                "Only consolidated annual statements in USD ones supported")
        start, end = [day(row[k]) for k in ("period_start", "period_end")]
        require(335 <= (end-start).days+1 <= 395, "Review transition or nonannual period")
        row["public"] = utc(row["public_utc"])
        require(end < row["public"].date() and row["public"] <= through, "Statement chronology or coverage error")
        if row["source"] == "sec":
            require(re.fullmatch(ACCESSION, row["source_id"]) and not row["vendor_utc"],
                    "Public snapshot needs an accession and no vendor date")
            row["available"] = row["public"]
        else:
            require(row["source"] in {"compustat_pit", "authorized_pit"}, "Unknown source class")
            row["available"] = utc(row["vendor_utc"])
            require(row["public"] <= row["available"] <= through, "Invalid vendor timestamp")
        row["amounts"] = {col: amount(row[col]) for col in AMOUNTS}
        has_facts = any(x is not None for x in row["amounts"].values())
        require(row["release_type"] in {"original", "revision", "restatement", "withdrawal"}
                and has_facts == (row["release_type"] != "withdrawal"), "Invalid release type or missing facts")
        chains[issuer(row["gvkey"], row["cik"]), end].append(row)
    firms = defaultdict(list)
    for (firm, end), records in chains.items():
        records.sort(key=lambda r: r["public"])
        require(records[0]["release_type"] == "original" and not records[0]["supersedes"], "Missing original")
        for prev, nxt in zip(records, records[1:]):
            require(nxt["period_start"] == prev["period_start"] and nxt["public"] > prev["public"]
                    and nxt["release_type"] != "original" and nxt["supersedes"] == prev["vintage_id"],
                    "Ambiguous or incomplete revision chain")
        firms[firm].append((end, records))
    return {firm: sorted(values, reverse=True) for firm, values in firms.items()}


def load_panel(folder):
    manifest, csv = folder / "manifest.json", folder / "vintages.csv"
    if not manifest.exists() and not csv.exists():
        return {}, None, {}
    require(csv.is_file() and manifest.is_file(), "Incomplete financial evidence packet")
    check = json.loads(manifest.read_text(encoding="utf-8-sig"))
    require(check["schema"] == "annual-usd-v1" and check["vintages_sha256"] == digest(csv),
            "Unsupported vintage schema or altered input")
    producer, reviewer = [check[x].strip().casefold() for x in ("prepared_by", "reviewed_by")]
    require(producer and reviewer and producer != reviewer, "Independent review required")
    for key in ["authorized", "identities_verified", "public_times_verified", "statements_reconciled",
                "revision_history_complete", "full_fiscal_coverage", "original_values_preserved"]:
        require(check[key] is True, f"Missing review attestation: {key}")
    cutoff = utc(check["complete_through_utc"])
    require(cutoff <= utc(check["reviewed_utc"]) <= pd.Timestamp.now(tz="UTC"), "Future review or coverage beyond review")
    df = strings(csv)
    firms = validate_panel(df, cutoff)
    for name, fingerprint in df[["evidence_file", "evidence_sha256"]].drop_duplicates().itertuples(index=False):
        require(re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]*", name), "Invalid evidence name")
        path = folder / "evidence" / name
        require(path.is_file() and path.resolve().parent == folder.resolve() / "evidence"
                and path.stat().st_size > 0 and digest(path) == fingerprint, "Evidence missing or changed")
    return firms, cutoff, {"vintages": digest(csv), "manifest": digest(manifest)}


def derive(values):
    v = values.copy()
    flags = []
    for name in ["assets", "current_debt", "long_debt", "current_assets",
                 "current_liabilities", "cash_sti", "rd", "capex"]:
        if v[name] is not None and v[name] < 0:
            flags.append("negative_" + name)
            v[name] = None
    for name in ["assets", "equity", "current_liabilities"]:
        if v[name] is not None and v[name] <= 0:
            flags.append("nonpositive_" + name)
    for child, parent in [("current_assets", "assets"), ("cash_sti", "current_assets"),
                          ("cash_sti", "assets"), ("current_debt", "current_liabilities")]:
        if v[child] is not None and v[parent] is not None and v[child] > v[parent]:
            flags.append(f"{child}_exceeds_{parent}")
            v[child] = None
    def ratio(x, denom="assets"):
        if x is not None and v[denom] is not None and v[denom] > 0:
            return x / v[denom]
        return None
    def combine(a, b, sign):
        return None if v[a] is None or v[b] is None else v[a] + sign * v[b]
    ratios = dict(log_assets=math.log(v["assets"]) if v["assets"] else None,
        roa=ratio(v["net_income"]), roe=ratio(v["net_income"], "equity"),
        debt_assets=ratio(combine("current_debt", "long_debt", 1)),
        cash_assets=ratio(v["cash_sti"]), current_ratio=ratio(v["current_assets"], "current_liabilities"),
        rd_assets=ratio(v["rd"]), capex_assets=ratio(v["capex"]), operating_assets=ratio(v["operating_income"]),
        working_capital_assets=ratio(combine("current_assets", "current_liabilities", -1)))
    require(all(x is None or math.isfinite(x) for x in ratios.values()), "Nonfinite ratio")
    return {**{f"pit_{k}_usd": x for k, x in v.items()},
            **{f"pit_{k}": x for k, x in ratios.items()}, "pit_quality_flags": "|".join(flags)}


def select_event(row, panel, through):
    if not all(row[k] for k in LINK):
        return {"pit_status": "unverified_notice"}
    require(re.fullmatch(ACCESSION, row["notice_accession"]), "Invalid verified notice accession")
    key = issuer(row["gvkey"], row["verified_cik"])
    origin = utc(row["notice_accepted_utc"])
    if not row["report_period"] or not row["notice_date"]:
        return {"pit_status": "missing_notice_dates"}
    target = day(row["report_period"])
    if not target <= origin.tz_convert("America/New_York").date() <= day(row["notice_date"]):
        return {"pit_status": "notice_chronology_conflict"}
    if through is None:
        return {"pit_status": "no_reviewed_vintages"}
    if origin > through:
        return {"pit_status": "outside_reviewed_coverage"}
    if key not in panel:
        return {"pit_status": "no_verified_issuer_pair"}
    for end, history in panel[key]:
        # Corrections of older years never displace a newer public fiscal year.
        if end >= target or history[0]["public"] >= origin:
            continue
        chosen = next(r for r in reversed(history) if r["public"] < origin)
        if chosen["release_type"] == "withdrawal":
            return {"pit_status": "withdrawn_unresolved"}
        if chosen["available"] >= origin:
            return {"pit_status": "vendor_pending"}
        require(chosen["source_id"] != row["notice_accession"], "NT cannot supply prior statements")
        return dict(pit_status="matched", pit_vintage_id=chosen["vintage_id"], pit_source=chosen["source"],
            pit_source_id=chosen["source_id"], pit_period_start=chosen["period_start"],
            pit_period_end=chosen["period_end"], pit_release_type=chosen["release_type"],
            pit_original_id=history[0]["vintage_id"], pit_original_public_utc=history[0]["public"].isoformat(),
            pit_public_utc=chosen["public"].isoformat(), pit_available_utc=chosen["available"].isoformat(),
            **derive(chosen["amounts"]))
    return {"pit_status": "no_prior_public_annual"}


def attach(events, linkage, panel, through):
    require(events.FORM_FKEY.str.strip().str.upper().eq("NT 10-K").all(), "Unexpected event population")
    frame = checked_join(events[[KEY, "gvkey", "notice_date", "report_period"]], linkage[[KEY, *LINK]])
    out = [{KEY: r[KEY], **select_event(r, panel, through)} for r in frame.to_dict("records")]
    return pd.DataFrame(out, columns=[KEY, *("pit_" + x for x in META), *FEATURES])