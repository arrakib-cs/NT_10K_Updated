"""Read-only comparisons with original artifacts. Never an input to the corrected models."""
from __future__ import annotations

import ast
import csv
import hashlib
import json
import os
from pathlib import Path
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from src.data.historical_models import reproduce_tables

ID = ["gvkey", "year"]
FINANCIAL = ["rd2at", "tobQ", "leverage2at", "Cash2at", "capx2at", "ROA1"]
MANUSCRIPT = FINANCIAL + ["LNTA", "big4", "firm_age", "delay_days"]
SCORE = ["CREDIBILITY", "TIMELINESS", "INTEGRITY"]
KEYS = ["FILE_DATE", "PE_DATE_NUM", "NARRATIVE_TEXT", "AC_FILE_DATE", "AC_FORM_FKEY", "DelayDays"]
REPORTS = {
    "audit": "NT_10K_Research_Audit.pptx",
    "review": "NT_10K_Comprehensive_Literature_Review_and_Research_Gaps.docx",
    "manuscript": "When Firms Fail to File on Time.docx",
    "gaps": "NT_10K_Five_Research_Gaps.pptx",
}


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def archive_files(root):
    """Exclude virtualenvs, Git metadata, caches and compiled dependencies."""
    for base, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d != "__pycache__")
        for name in sorted(files):
            if not name.startswith("."):
                yield Path(base) / name


def paragraphs(path):
    """Extract paragraph text from OOXML without executing any macros or links."""
    with ZipFile(path) as z:
        if path.suffix.lower() == ".pptx":
            parts = sorted((k for k in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+.xml", k)),
                           key=lambda k: int(re.search(r"(\d+)\.xml$", k)[1]))
        else:
            parts = ["word/document.xml"]
        for number, part in enumerate(parts, 1):
            if "slides/" in part:
                yield f"[Slide {number}]"
            for para in ET.fromstring(z.read(part)).iter():
                if para.tag.endswith("}p"):
                    yield "".join(node.text or "" for node in para.iter() if node.tag.endswith("}t"))


def describe(path):
    suffix = path.suffix.lower()
    if suffix == ".py":
        code = path.read_text(encoding="utf-8-sig")
        tree = ast.parse(code)
        names = [n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
        deps = sorted({n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)
                       and isinstance(n.value, str) and re.fullmatch(r"[A-Za-z_0-9. ()-]+\.(csv|xlsx|png|json|py|txt)", n.value)})
        return dict(lines=len(code.splitlines()), functions=" | ".join(names),
                    file_literals=" | ".join(deps), description=(ast.get_docstring(tree) or "")[:200])
    if suffix == ".csv":
        with path.open(encoding="utf-8-sig", newline="", errors="replace") as f:
            rows = csv.reader(f)
            header = next(rows, [])
            return dict(records=sum(1 for row in rows if row), fields=len(header), header=" | ".join(header))
    if suffix == ".ipynb":
        return dict(cells=len(json.loads(path.read_text(encoding="utf8")).get("cells", [])))
    if suffix == ".xlsx":
        from openpyxl import load_workbook
        book = load_workbook(path, read_only=True, data_only=True, keep_links=False)
        try:
            return dict(description=" | ".join(f"{s.title} {s.max_row}x{s.max_column}" for s in book))
        finally:
            book.close()
    if suffix == ".png":
        from PIL import Image
        with Image.open(path) as img:
            size = img.size
            img.verify()
        return dict(description=f"PNG verified {size[0]}x{size[1]}")
    if suffix in {".txt", ".md", ".json"}:
        doc = path.read_text(encoding="utf8", errors="replace")
        return dict(lines=len(doc.splitlines()), description=doc[:190])
    return {}


def index_archive(settings, out):
    canonical, mirror, reference = (Path(settings[k]) for k in ("canonical", "mirror", "reference"))
    records, versions, exhibits = [], {}, []
    for label, source in [("canonical", canonical), ("mirror", mirror)]:
        for path in archive_files(source):
            name, sha = path.relative_to(source).as_posix(), digest(path)
            versions.setdefault(name, {})[label] = sha
            records.append(dict(source=label, path=name, bytes=path.stat().st_size, sha256=sha,
                                **(describe(path) if label == "canonical" else {})))
    for i, extra in enumerate(settings.get("alternate_scripts", []), 1):
        for path in sorted(Path(extra).glob("03*components.py")):
            records.append(dict(source=f"alternate_{i}", path=path.name, bytes=path.stat().st_size,
                                sha256=digest(path), **describe(path)))
    docs = {k: reference / name for k, name in REPORTS.items()}
    docs["table_compilation"] = canonical / "Table Doc/NT_Trust_ALL_TABLES_FINAL_v6.docx"
    for role, path in docs.items():
        if not path.is_file():
            records.append(dict(source="references", path=path.name, description="missing"))
            continue
        lines = list(paragraphs(path))
        (out / f"{role}.txt").write_text("\n".join(lines) + "\n", encoding="utf8")
        records.append(dict(source="references", path=path.name, sha256=digest(path),
                            bytes=path.stat().st_size, lines=len(lines)))
        for n, line in enumerate(lines):
            if re.match(r"^(Table|Figure) \d+\. ", line.strip()):
                exhibits.append(dict(source=role, line=n+1, title=line.strip(),
                                     note=lines[n+1] if n+1 < len(lines) else ""))
    pd.DataFrame(exhibits).to_csv(out / "document_exhibits.csv", index=False)
    pd.DataFrame(records).to_csv(out / "archive_inventory.csv", index=False)
    diff = [dict(path=k, **hs, comparison="identical" if len(hs) == 2 and len(set(hs.values())) == 1
                 else "different" if len(hs) == 2 else next(iter(hs)) + "_only")
            for k, hs in versions.items()]
    pd.DataFrame(diff).to_csv(out / "archive_comparison.csv", index=False)
    return pd.Series([r["comparison"] for r in diff], dtype=str).value_counts().to_dict()


def old_selection(raw):
    """Script 01's obsolete ranking, for forensic comparison only. Preserve raw row IDs."""
    yearly = raw.loc[raw["FORM_FKEY"].str.strip().str.upper().eq("NT 10-K")].copy()
    yearly["source_record_id"] = yearly.index + 1
    yearly["historical_status"] = "retained"
    filters = [
        (~yearly.nt_filed.eq(1) | ~yearly.nt_10k.eq(1), "inconsistent_flag"),
        (yearly["NARRATIVE_TEXT"].isna(), "missing_text"),
        (~yearly.year.between(2000, 2024), "outside_year_range"),
    ]
    for mask, label in filters:
        yearly.loc[mask & yearly.historical_status.eq("retained"), "historical_status"] = label
    ordered = yearly.loc[yearly.historical_status.eq("retained")].copy()
    ordered["_notice"] = pd.to_datetime(ordered.FILE_DATE, format="%m/%d/%Y", errors="coerce")
    ordered.sort_values(ID + ["_notice", "source_record_id"], inplace=True)
    duplicates = ordered.duplicated(ID)
    yearly.loc[ordered.index[duplicates], "historical_status"] = "collapsed_firm_year"
    keep = ordered.loc[~duplicates].drop(columns="_notice")
    log = yearly[["source_record_id", *ID, "FILE_DATE", "PE_DATE_NUM", "historical_status"]].merge(
        keep[[*ID, "source_record_id", "PE_DATE_NUM"]].rename(columns={
            "source_record_id": "kept_id", "PE_DATE_NUM": "kept_period"}), on=ID, how="left", validate="m:1")
    log["same_period_as_kept"] = log.PE_DATE_NUM.eq(log.kept_period).where(
        log.kept_period.notna() & log.PE_DATE_NUM.notna())
    return keep, log


def minmax(s):
    span = s.max() - s.min()
    return (s - s.min()) / span if span else pd.Series(0.5, index=s.index)


def legacy_score(c, columns=SCORE):
    # 04 normalizes twice, with a row mean over available components.
    return minmax(c[columns].apply(minmax).mean(axis=1))


def compare_formulas(c, d, clean, dictionary):
    """Match counts audit formulas without importing them into the corrected feature set."""
    rows = []

    def check(source, field, expected, origin):
        y = source[field]
        match = np.isclose(y, expected, rtol=0, atol=1e-9, equal_nan=True)
        rows.append(dict(field=field, formula=origin, rows=len(y), matching=int(match.sum()),
                         missing_both=int((y.isna() & expected.isna()).sum()),
                         max_abs_error=(y - expected).abs().max(), tolerance=1e-9))

    days = clean.DelayDays
    for name, expected, formula in [
        ("delay_days", days, "raw DelayDays"),
        ("long_delay_30d", days.gt(30).astype(int), "DelayDays > 30"),
        ("long_delay", days.gt(days.median()).astype(int), "DelayDays > historical median"),
        ("exceed_ext", days.gt(days.quantile(.75)).astype(int), "DelayDays > historical p75"),
        ("exceed_ext", days.gt(15).astype(int), "DelayDays > 15 (diagnostic, not legal breach)"),
        ("ln_delay", np.log1p(days.clip(lower=0)), "log1p(max(0, DelayDays))"),
        ("delay_days_w", days.clip(*days.quantile([.01, .99])), "clip to full historical p01 and p99"),
    ]:
        check(d, name, expected, formula)
    prior = (clean.nt_count - 1).clip(0, 3)
    check(c, "prior_nt", prior, "clip(nt_count - 1, 0, 3)")
    check(c, "TIMELINESS", 1 - prior / 3, "1 - clip(nt_count - 1, 0, 3) / 3")
    check(c, "first_nt_filer", prior.eq(0).astype(int), "nt_count == 1")
    check(c, "TRANSPARENCY", c.TRANSP_DATE, "archived TRANSP_DATE")
    check(c, "TRANSPARENCY", c[["TRANSP_REASON", "TRANSP_PARTY", "TRANSP_DATE", "TRANSP_HISTORY"]].mean(axis=1),
          "03b mean of four stored indicators")
    check(c, "INTEGRITY_PART2B", clean.PART2_B_CHECK.rank(pct=True), "average percentile rank PART2_B_CHECK")
    for col in ["INTEGRITY_NC", "NARRATIVE_COMPLEXITY"]:
        check(c, col, 1 - c.word_count.rank(pct=True), "one minus average word count percentile rank")
    integrity = .55*c.INTEGRITY_PART2B + .25*c.INTEGRITY_NC + .10*c.INTEGRITY_LM + .10*c.INTEGRITY_ACC
    check(c, "INTEGRITY", integrity, "55/25/10/10 on stored subcomponents")
    check(c, "INTEGRITY", integrity.rank(pct=True), "average percentile rank of 55/25/10/10 on stored subcomponents")
    if dictionary.is_file():
        lm = pd.read_csv(dictionary, encoding="latin1", low_memory=False)
        vocab = set(lm.loc[lm.Uncertainty.gt(0), "Word"].str.upper())
        words = clean.NARRATIVE_TEXT.str.upper().str.findall(r"[A-Z]+")
        certainty = 1 - words.map(lambda x: sum(w in vocab for w in x)) / words.str.len().replace(0, np.nan)
        check(c, "CREDIBILITY", certainty, "candidate 1 minus positive LM uncertainty entries per ASCII token")
        check(c, "CREDIBILITY", certainty.rank(pct=True), "candidate LM certainty percentile rank")
    reconstructed = legacy_score(c)
    check(d, "Trust_Score_EW", reconstructed, "04 minmax(mean(minmax(component))), three components")
    check(d, "Trust_Score", reconstructed, "04 alias of equal-weighted score")
    check(d, "Trust_Score_EW", c[SCORE].mean(axis=1), "unscaled mean of three stored components")
    alt = c.assign(CONSISTENCY=c.CONSISTENCY_TFIDF)
    check(d, "Trust_Score_4comp", legacy_score(alt, SCORE + ["CONSISTENCY"]), "04 adds CONSISTENCY_TFIDF")
    pc_inputs = c[SCORE].apply(minmax).dropna()
    pc = pd.Series(PCA(1, svd_solver="full").fit_transform(StandardScaler().fit_transform(pc_inputs)).ravel(),
                   index=pc_inputs.index)
    if pc.corr(days) > 0:
        pc = -pc
    check(d, "Trust_Score_PCA", minmax(pc).reindex(c.index), "04 standardized PC1, sign selected using delay")
    base = minmax(days.clip(0, 365))
    check(d, "Severity_Index", .4*base + .4*(1-reconstructed) + .2*(1-c.CREDIBILITY),
          "05 circular severity, diagnostic only")
    return pd.DataFrame(rows)


def linked_frames(path, keep):
    frames = {}
    order = keep[ID + ["source_record_id"]]
    for stem in ["clean_data", "data_03_components", "data_for_professor", "data_with_trust_score"]:
        archived = pd.read_csv(path / f"{stem}.csv", low_memory=False)
        if not (archived.nt_10k.eq(1) & archived.nt_10q.eq(0)).all():
            raise ValueError(f"Unexpected nonannual rows in {stem}")
        joined = order.merge(archived, on=ID, how="outer", validate="1:1", indicator=True, sort=False)
        if not joined._merge.eq("both").all():
            raise ValueError(f"{stem} does not belong to the reconstructed firm-year sample")
        frames[stem] = joined.drop(columns="_merge").sort_values(ID).reset_index(drop=True)
    return tuple(frames.values())


def run(root):
    out = root / "output/historical"
    out.mkdir(parents=True, exist_ok=True)
    from src.utils.archives import locations
    config = locations(root)
    archive = Path(config["canonical"])
    processed = archive / "data/processed"
    status_file = out / "summary.json"
    results = {"status": "running", "scope": "Historical audit only, never a validated model input"}
    status_file.write_text(json.dumps(results), encoding="utf8")
    results["comparison"] = index_archive(config, out)
    source = root / "data/raw/merged_in_.csv"
    results["source_sha256"] = digest(source)
    raw = pd.read_csv(source, low_memory=False)
    keep, exclusions = old_selection(raw)
    keep = keep.reset_index(drop=True)
    exclusions.to_csv(out / "historical_disposition.csv", index=False)
    omitted = exclusions.loc[exclusions.historical_status.eq("collapsed_firm_year")]
    results["disposition"] = exclusions.historical_status.value_counts().to_dict()
    results["collapsed_distinct_period"] = int(omitted.same_period_as_kept.eq(False).sum())
    results["collapsed_same_period"] = int(omitted.same_period_as_kept.eq(True).sum())
    if not (processed / "data_03_components.csv").is_file():
        results["status"] = "blocked: original components unavailable, only historical selection replayed"
    elif (archive / "data/raw/merged_in_.csv").is_file() and digest(archive / "data/raw/merged_in_.csv") != results["source_sha256"]:
        results["status"] = "blocked: different original source version"
    else:
        try:
            clean, comp, prof, score = linked_frames(processed, keep)
            for stem, frame in [("clean_data", clean), ("data_for_professor", prof)]:
                matched = frame[KEYS].fillna("").eq(keep[KEYS].fillna("")).all(axis=1)
                results[f"{stem}_matched_rows"] = int(matched.sum())
                if not matched.all():
                    raise ValueError(f"Historical source-field mismatch for {stem}")
            values = ["FILE_DATE", "PE_DATE_NUM", "AC_FILE_DATE", "datadate", "StatDeadline", "NARRATIVE_TEXT"]
            pd.DataFrame({k: x[values].count() for k, x in [
                ("clean", clean), ("components", comp), ("scored", score), ("professor", prof)]
                }).to_csv(out / "non_missing_by_version.csv")
            member = score[ID + ["source_record_id"]].copy()
            member["nine_controls"] = score[MANUSCRIPT].notna().all(axis=1)
            member["six_controls"] = score[["at", "ROA1", "leverage2at", "tobQ", "firm_age", "big4"]].notna().all(axis=1) & score["at"].gt(0)
            member["six_plus_sic_industry"] = member.six_controls & score.ff12.notna()
            member.to_csv(out / "historical_samples.csv", index=False)
            for field in member.columns[3:]:
                results[field] = {"n": int(member[field].sum()), "firms": int(member.loc[member[field], "gvkey"].nunique())}
            results["different_regression_and_manuscript_members"] = int(member.nine_controls.ne(member.six_plus_sic_industry).sum())
            m = score.loc[member.nine_controls]
            results["p75_historical_days"] = float(score.delay_days.quantile(.75))
            results["mismatches_gt15_nine_controls"] = int(m.delay_days.gt(15).ne(m.exceed_ext).sum())
            results["mismatches_gt15_all"] = int(score.delay_days.gt(15).ne(score.exceed_ext).sum())
            results["historical_datadate_after_notice"] = int(pd.to_datetime(
                clean.datadate, format="%d-%b-%y", errors="coerce").gt(
                    pd.to_datetime(clean.FILE_DATE, format="%m/%d/%Y", errors="coerce")).sum())
            results["known_financial_sic"] = int(clean.SIC_CODE_FKEY.between(6000, 6999).sum())
            verify_review(raw, clean, archive, out)
            with threadpool_limits(limits=1):
                formula = compare_formulas(comp, score, clean, root / "data/dictionaries/LM_MasterDictionary.csv")
                formula.to_csv(out / "formula_checks.csv", index=False)
                results["trust_matches"] = int(formula.loc[formula.formula.str.startswith("04 minmax"), "matching"].item())
                results["numeric_checks"] = reproduce_tables(
                    score, clean, archive, out, Path(config["reference"]) / REPORTS["manuscript"])
            results["status"] = "historical comparisons executed, component provenance unresolved"
        except (FileNotFoundError, pd.errors.MergeError, ValueError) as exc:
            # External copies can differ. Refuse cross-version linkage and record the exact blocker.
            if not isinstance(exc, (FileNotFoundError, pd.errors.MergeError)) and not str(exc).startswith(
                    ("Unexpected nonannual", "Historical source-field", "data_", "clean_data")):
                raise
            results["status"] = f"blocked: {exc}"
    status_file.write_text(json.dumps(results, indent=2) + "\n", encoding="utf8")
    print(json.dumps(results, indent=2))



def verify_review(raw, clean, archive, out):
    """Reconstruct the separate script 14 restricted to ordinary 10-K underlying reports."""
    p = archive / "output/correction_review/timeliness_3y_review.csv"
    if not p.is_file():
        return
    annual = raw[raw.FORM_FKEY.str.strip().str.upper().eq("NT 10-K")].copy()
    annual["notice"] = pd.to_datetime(annual.FILE_DATE, format="%m/%d/%Y", errors="coerce")
    annual["period"] = pd.to_datetime(annual.PE_DATE_NUM, format="%d-%b-%y", errors="coerce")
    use = annual.AC_FORM_FKEY.str.strip().str.upper().eq("10-K") & annual.period.le(annual.notice)
    events = annual.loc[use].groupby(["gvkey","period"]).notice.min().reset_index()
    starts = {k:list(zip(x.period.dt.year,x.notice)) for k,x in events.groupby("gvkey")}
    linked = clean[["gvkey","FILE_DATE","PE_DATE_NUM","source_record_id"]].merge(
        pd.read_csv(p), on=["gvkey","FILE_DATE"], how="left", validate="1:1", indicator=True)
    observed = []
    periods = pd.to_datetime(linked.PE_DATE_NUM, format="%d-%b-%y", errors="coerce")
    notices = pd.to_datetime(linked.FILE_DATE, format="%m/%d/%Y", errors="coerce")
    for firm, period, notice in zip(linked.gvkey, periods, notices, strict=True):
        observed.append(sum(period.year-3 <= y < period.year and dt < notice
                            for y,dt in starts.get(firm, [])) if period <= notice else np.nan)
    linked["replayed_count"] = observed
    linked["replayed_value"] = (1-linked.replayed_count/3).clip(lower=0)
    linked["agrees"] = (linked._merge.eq("both") & np.isclose(linked.replayed_count,linked.PRIOR_NT10K_3Y_OBSERVED,
                                                           equal_nan=True) & np.isclose(linked.replayed_value,
                                                           linked.TIMELINESS_3Y_PROVISIONAL,equal_nan=True))
    linked[["source_record_id","TIMELINESS_OLD","TIMELINESS_3Y_PROVISIONAL","replayed_count",
            "replayed_value","agrees"]].to_csv(out/"historical_review14.csv", index=False)
