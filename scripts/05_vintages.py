"""Audit archived financial controls and join independently reviewed snapshots if present."""
from pathlib import Path
import sys
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.data.diagnostics import FIN
from src.data.vintages import AMOUNTS, FEATURES, FIELDS, LINK, RATIOS, attach, load_panel
from src.utils.core import AUDIT, DOCS, EVENTS, INTERIM, ROOT, digest, require, save, strings

INPUT = ROOT / "data/external/validated/financial"
OUT = AUDIT / "financial"
PUBLIC = "SEC as-filed statements and notes, subject to coverage and context"
PIT = "Compustat Point in Time via authorized access or equivalent"
MARKET = "CRSP security history and daily data plus dated CCM link or equivalent"
AA = "Audit Analytics engagements and changes plus historical mapping"
NONE = "No direct SEC equivalent"


def inventory(d, coverage):
    rows = []
    def add(field, kind, meaning, public, authorized, needed, candidate=""):
        raw = kind == "supplied"
        rows.append(dict(field=field, kind=kind, definition_or_request=meaning,
            supplied_nonblank=int(d[field].str.strip().ne("").sum()) if raw else None,
            strict_rows=coverage.get(candidate, 0) if not raw else 0, sec_route=public,
            authorized_route=authorized, evidence_required=needed, comparable_pit_field=candidate,
            status="quarantined" if raw else ("reviewed coverage" if coverage.get(candidate) else "missing")))
    def group(names, meaning, public, authorized, needed):
        for name in names.split():
            add(name, "supplied", meaning, public, authorized, needed)
    group("gvkey", "Vendor issuer key", NONE, PIT, "Dated GVKEY to CIK mapping with issuer continuity")
    group("FISCAL_YE PE_DATE_NUM datadate fyear cyear year", "Period or year metadata",
          "Filing cover and financial statement contexts", PIT, "Actual fiscal dates, period kind, calendar convention and release time")
    group("SIC_CODE_FKEY ff12", "Industry or assigned industry group", "Historical filing SIC, dated public classification map",
          PIT, "Map version, effective date and prior public filing")
    group("CURR_AUD_FKEY CURR_AUD_NAME PREV_AUD_FKEY PREV_AUD_NAME AUD_AT_FILE_DATE CUR_AUDITOR_PCAOB big4",
          "Auditor identity, registration or network indicator", "Prior signed audit opinions and 8-K changes, historical PCAOB records",
          AA, "Timestamped appointments, resignations and network history. Vendor keys need vendor dictionary")
    group("IS_ACCEL_FILER ACCEL_FILER_PE_NUM ACCEL_FILER_FORM_FKEY ACCEL_FILER_LARGE ACCEL_FILER_SMALL CO_IS_TERM_DEREG",
          "Regulatory or listing status", "Prior cover-page evidence, public float, status and deregistration filings",
          "Authorized historical filer status source", "Contemporaneous status, effective period and rule")
    group("CUSIP_NUMBER cusip8 cusip8_delay cusip cusip8_comp exchg", "Security identifier or exchange",
          "Historical filings offer incomplete security snapshots", MARKET, "Class-level effective dates and historical identifier rights")
    group("CURR_PRICE_CLOSE CURR_TSO CURR_TSO_MC PRIORQU_TSO_MARKCAP",
          "Price, shares or valuation snapshot", "Intermittent share counts only", MARKET,
          "Prior trading timestamp, units, classes and adjustments")
    specs = {
        "at": ("Total assets", "assets_usd"),
        "sale": ("Net sales", "sales_usd"),
        "rd2at": ("R&D / assets, check source zero coding", "rd_assets"),
        "ebitdp2at": ("Unverified operating earnings definition, reconcile depreciation and amortization", ""),
        "leverage2at": ("Total debt / assets", "debt_assets"),
        "leverage2at2": ("Unverified debt variant, obtain item list", ""),
        "Cash2at": ("Cash plus short-term investments / assets", "cash_assets"),
        "capx2at": ("Capital expenditure / assets", "capex_assets"),
        "ROA1": ("Net income / assets", "roa"),
        "ROA2": ("Alternative profit numerator unknown", ""),
        "ROE": ("Earnings / equity, check nonpositive equity and scope", "roe"),
        "LNTA": ("Source log1p(at), corrected comparator ln(USD assets)", "log_assets"),
        "LNSALES": ("Source log1p(sale)", ""),
        "LNMKCAP": ("Source log1p(MKCAP)", ""),
        "LntobQ": ("Source log1p(tobQ)", ""),
        "MKCAP": ("Market value across security classes", ""),
        "tobQ": ("(Assets + market equity - book equity) / assets per archived definition", ""),
        "M2B": ("Market / book equity, verify scope", ""),
        "altz": ("Distress score, verify variant, weights, applicability and market inputs", ""),
        "firm_age": ("Years since first Compustat appearance per archived definition", ""),
        "sprate": ("Rating code, confirm scale and entity", ""),
    }
    for field in FIN:
        if any(r["field"] == field for r in rows):
            continue
        base = field.removeprefix("lag_")
        base = {"tobq":"tobQ", "lnta":"LNTA"}.get(base, base)
        meaning, comparator = specs[base]
        public, vendor = PUBLIC, PIT
        if base in {"MKCAP","M2B","tobQ","altz","LNMKCAP","LntobQ"}:
            public, vendor = "Book items only, no complete market panel", PIT+" plus "+MARKET
        if base == "sprate":
            public, vendor = NONE, "Authorized S&P ratings history and codebook"
        if base == "firm_age":
            public, vendor = NONE, "Historical Compustat entry and coverage vintages"
        needs = "Versioned definition, units, numerator and denominator at actual release"
        if field.startswith("lag_"):
            meaning = "Reported lag of "+meaning
            needs += ". Verify underlying period and release separately, lag label insufficient"
        add(field, "supplied", meaning, public, vendor, needs, "pit_"+comparator if comparator else "")
    for col, (meaning, tag, code) in AMOUNTS.items():
        add(col, "requested statement fact", meaning, PUBLIC+" / "+tag, PIT+" / "+code,
            "USD ones, consolidated FY, verify scope, sign and accession-level original and revisions", f"pit_{col}_usd")
    for col, formula in RATIOS.items():
        add("pit_"+col, "derived", formula, PUBLIC, PIT,
            "Single vintage, positive denominators, same reporting scope", "pit_"+col)
    for col in FIELDS:
        if col not in AMOUNTS:
            add(col, "snapshot metadata", "Required header under annual-usd-v1", "Accession metadata and source evidence where applicable",
                "Authorized snapshot and provenance ledger", "See FINANCIAL_VINTAGES.md for conditional blanks, chronology and evidence")
    return pd.DataFrame(rows)


def run():
    d = strings(EVENTS)
    links = strings(INTERIM/"03_linkage.csv")
    panel, through, hashes = load_panel(INPUT)
    result = attach(d, links, panel, through)
    coverage = {x:int(result[x].notna().sum()) for x in FEATURES}
    controls = [x for x,n in coverage.items() if n]
    linked = int(links[LINK].ne("").all(axis=1).sum())
    reasons = []
    if not linked:
        reasons.append("No confirmed issuer and notice acceptance timestamp")
    if not panel:
        reasons.append("No independently reviewed annual statement vintage packet")
    if not controls:
        reasons.append("No matched controls pass the point-in-time checks")
    periods = pd.to_datetime(d.financial_period)
    notice = pd.to_datetime(d.notice_date)
    target = pd.to_datetime(d.report_period)
    dates = pd.DataFrame(dict(notice_year=notice.dt.year, supplied_after_notice=periods>notice,
        supplied_before_notice=periods<notice, supplied_after_target=periods>target,
        supplied_same_target=periods==target, supplied_before_target=periods<target))
    counts = dates.groupby("notice_year").sum()
    counts["candidates"] = dates.groupby("notice_year").size()
    fields = inventory(d, coverage)
    require(set(FIN) <= set(fields.field), "Financial field missing from inventory")
    summary = dict(status="REVIEWED_CONTROLS_AVAILABLE" if controls else "BLOCKED_DATA_REQUIRED",
        candidates=len(d), verified_linkage_rows=linked, vintage_rows=sum(len(h) for f in panel.values() for _,h in f),
        matched_events=int(result.pit_status.eq("matched").sum()), usable_controls=controls, feature_coverage=coverage,
        raw_strict_usable=[], blocked_reasons=reasons, statuses=result.pit_status.value_counts().to_dict(),
        pre_2009=int((notice.dt.year<2009).sum()), supplied_period_in_notice_year=int(periods.dt.year.eq(notice.dt.year).sum()),
        period_counts=counts.sum().to_dict(), inventory_rows=len(fields), supplied_fields=int(fields.kind.eq("supplied").sum()),
        evidence_hashes=hashes, events_sha256=digest(EVENTS), linkage_sha256=digest(INTERIM/"03_linkage.csv"))
    save(fields, DOCS/"FINANCIAL_INVENTORY.csv")
    save(counts.reset_index(), OUT/"periods_by_notice_year.csv")
    save(pd.DataFrame(columns=FIELDS), OUT/"vintages_template.csv")
    save(result, INTERIM/"05_vintages.csv")
    save(summary, OUT/"summary.json")
    print(summary["status"], len(fields), "inventory rows,", summary["matched_events"], "matched events")


if __name__ == "__main__":
    run()