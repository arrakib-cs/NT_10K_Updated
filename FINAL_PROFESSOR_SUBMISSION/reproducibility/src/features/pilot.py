"""Outcome-blind manual calibration and independently reviewed validation intake."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csr_matrix

from src.features.annotations import FIELDS, LABELS, agreement, check_sheet, digest, group_ids
from src.features.narrative import FEATURES, REASONS
from src.utils.core import KEY, checked_join, digest as file_hash, require, save, strings

ROLES = ["coder_a", "coder_b", "adjudicated"]
HUMAN = [KEY, "commitment_date", "blind_id", "explicit_commitment", "unconditional_target",
         *["human_" + name for name in LABELS if name not in {"explicit_commitment", "unconditional_target"}]]
TEMPLATE = Path(__file__).with_name("coding.html")


def read_frame(root, seed):
    # No delay, filing outcomes, historical scores, security data or analyst labels.
    names = [KEY, "FORM_FKEY", "gvkey", "NARRATIVE_TEXT", "notice_date"]
    source = pd.read_csv(root / "data/interim/01_nt10k_inventory.csv", dtype=str, keep_default_na=False, usecols=names)
    require(source.FORM_FKEY.str.strip().str.upper().eq("NT 10-K").all(), "Nonannual notice")
    features = strings(root / "data/interim/07_narrative.csv")
    key = strings(root / "output/audit/nlp_private_key.csv")
    data = checked_join(checked_join(source, features), key)
    require(data.blind_id.is_unique, "Duplicate blinded ID")
    expected = [digest(f"blind-{seed}:{rid}:{raw}")[:20] for rid, raw in zip(data[KEY], data.NARRATIVE_TEXT)]
    require(data.blind_id.tolist() == expected, "Unmatched narrative fingerprint")
    groups = [digest(f"nt10k-{seed}:{g}") for g in group_ids(data)]
    require(data.group.tolist() == groups, "Inconsistent pilot components")
    split = ["pilot" if int(g[:8],16) % 10 == 0 else "validation" for g in groups]
    require(data.partition.tolist() == split, "Pilot/validation partition changed")
    data["year"] = pd.to_datetime(data.notice_date, format="%Y-%m-%d").dt.year
    return data


def calibration_sample(pool, seed):
    """Balanced quota selection with one notice per connected component."""
    require(pool.partition.eq("pilot").all(), "Only the calibration pool may be sampled")
    d = pool.sort_values("blind_id").reset_index(drop=True)
    marks, limits = {}, {}

    def quota(name, mask, minimum, maximum=np.inf):
        marks[name] = mask.to_numpy(dtype=int)
        limits[name] = (minimum, maximum)

    for start in range(2000, 2025, 5):
        quota(f"period_{start}_{start+4}", d.year.between(start, start+4), 12, 12)
    for year in range(2000, 2025):
        quota(f"year_{year}", d.year.eq(year), 1)
    require(d.year.between(2000, 2024).all(), "Update the pilot design before extending the date range")
    topics = d[list(REASONS)].apply(pd.to_numeric, errors="coerce")
    for label in REASONS:
        quota(label, topics[label].eq(1), 3)
    readable = d.narrative_status.eq("ok")
    n_topics = topics.sum(axis=1, min_count=1)
    length = pd.to_numeric(d.word_count, errors="coerce")
    boiler = pd.to_numeric(d.boilerplate_count, errors="coerce")
    quota("overlapping_topics", n_topics.ge(2), 8)
    quota("no_topic_hit", n_topics.eq(0), 8)
    quota("short_1_36", length.between(1,36), 10)
    quota("middle_37_96", length.between(37,96), 15)
    quota("long_97_plus", length.gt(96), 10)
    quota("missing_or_unusable", ~readable, 2, 2)
    quota("generic_no_topic", boiler.ge(1) & n_topics.eq(0), 6)
    quota("no_boilerplate_hit", boiler.eq(0), 6)
    quota("date_candidate", d.candidate_date_status.eq("unverified_date"), 10)
    quota("relative_only", d.candidate_date_status.eq("relative_only"), 5)
    quota("conditional", d.candidate_date_status.str.contains("conditional"), 3)
    quota("multiple_dates", d.candidate_date_status.str.contains("multiple_targets"), 2)
    quota("negation", d.candidate_date_status.str.contains("negated"), 5)
    quota("unlinked_expectation", d.candidate_date_status.eq("no_date_link"), 4)
    quota("no_predicate", d.candidate_date_status.eq("no_predicate_match"), 8)

    x = pd.DataFrame(marks)
    low, high = np.array(list(limits.values())).T
    components = pd.get_dummies(d.group, dtype=float)
    # Random priorities select feasible records, not a simple random probability sample.
    result = milp(c=np.random.default_rng(seed).random(len(d)), integrality=1,
                  bounds=Bounds(0,1), constraints=[
                      LinearConstraint(csr_matrix(x.to_numpy().T), low, high),
                      LinearConstraint(csr_matrix(components.to_numpy().T), 0, 1)],
                  options={"mip_rel_gap": 0.0})
    require(result.success, f"Calibration quotas infeasible. Review the source and quotas. {result.message}")
    selected = result.x > .5
    counts = x.loc[selected].sum()
    require((counts >= low).all() and (counts <= high).all(), "Unmet calibration quotas")
    out = d.loc[selected].copy()
    require(len(out) == 60 and out.group.is_unique, "Calibration size or group mismatch")
    tally = pd.DataFrame(dict(stratum=counts.index, minimum=low.astype(int),
                              maximum=np.where(np.isfinite(high), high, np.nan),
                              available=x.sum().values, selected=counts.values))
    return out, tally, x.loc[selected].assign(blind_id=out.blind_id)


def manual_labels(path):
    """Use the manual itself to keep displayed instructions synchronized."""
    definitions = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        fields = [s.strip() for s in line.strip("|").split("|")]
        if len(fields) == 2 and fields[0] in LABELS:
            definitions[fields[0]] = fields[1]
    require(set(definitions) == set(LABELS), "Coding manual and schema disagree")
    return {label: definitions[label] for label in LABELS}


def packet(frame, role, stage, definitions, review=None):
    """Embed only coder-facing data. Raw and cleaned strings always render as text nodes."""
    require(role in ROLES and (role == "adjudicated" or review is None), "Blinding violation")
    records = [dict(id=row.blind_id, notice=row.notice_date, raw=row.NARRATIVE_TEXT, clean=row.narrative_clean)
               for row in frame.itertuples()]
    records.sort(key=lambda r: digest(role + r["id"]))
    obj = dict(role=role, stage=stage, fields=FIELDS, cases=records, labels=definitions, review=review or {})
    packed = json.dumps(obj, ensure_ascii=True, separators=(",", ":"))
    obj["version"] = digest(packed)
    packed = json.dumps(obj, ensure_ascii=True, separators=(",", ":")).replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    return TEMPLATE.read_text(encoding="utf-8-sig").replace("__PAYLOAD__", packed)


def read_sheet(path, frame):
    sheet = strings(path)
    require(set(sheet.blind_id) == set(frame.blind_id), "Coding sheet must cover the assigned packet exactly")
    require(sheet.coder_id.str.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{1,39}").all(), "Invalid coder ID")
    cases = frame.set_index("blind_id")
    checked = check_sheet(sheet, cases.narrative_clean.to_dict())
    for bid, block in checked.groupby(level="blind_id"):
        section = block.droplevel(0)
        if not cases.at[bid, "narrative_clean"].strip():
            require(section.value.eq("U").all(), "Blank narratives require unknown labels")
        for item in section.itertuples():
            if item.value == "1":
                require(item.evidence.strip(), "Positive labels need a substantive quote")
        target = section.loc["unconditional_target"]
        if target.value == "1":
            require(target.target_date >= cases.at[bid, "notice_date"], "Target precedes notice")
            require(section.at["filing_dated","value"] == "1" and section.at["filing_expectation","value"] == "1",
                    "A dated unconditional target needs a dated filing expectation")
        if section.at["explicit_commitment","value"] == "1":
            require(section.at["filing_expectation","value"] == "1", "A commitment needs a filing expectation")
    return checked


def compare_pair(a, b):
    """Descriptive diagnostics and a third-reader review file, never machine truth."""
    require(a.index.equals(b.index), "Coding sheets differ in membership")
    rows, reviews = [], {}
    for label in LABELS:
        left, right = [sheet.xs(label, level="label") for sheet in (a,b)]
        stats = agreement(left.value, right.value)
        positive = left.value.eq("1") & right.value.eq("1")
        stats["positive_pairs"] = int(positive.sum())
        stats["identical_spans"] = int((positive & left.start.eq(right.start) & left.end.eq(right.end)).sum())
        if label == "unconditional_target":
            stats["identical_dates"] = int((positive & left.target_date.eq(right.target_date)).sum())
        rows.append(dict(label=label, **stats))
        for bid in left.index:
            fields = ["value","evidence","target_date","notes"]
            reviews.setdefault(bid, {})[label] = [side.loc[bid,fields].to_dict() for side in (left,right)]
    return pd.DataFrame(rows), reviews


def adjudicated_rows(frame, gold):
    """Project only adjudicated validation labels. No promise if a date is merely expected."""
    require(frame.partition.eq("validation").all(), "Never promote calibration labels")
    rows = []
    for row in frame.itertuples():
        block = gold.xs(row.blind_id, level="blind_id")
        date_row = block.loc["unconditional_target"]
        linked = block.at["explicit_commitment","value"] == "1" and date_row.value == "1"
        if linked:
            require(date_row.target_date >= row.notice_date and date_row.notes.strip(),
                    "Adjudicator must explain how this date is linked to a specific unconditional undertaking")
        result = {KEY: getattr(row, KEY), "blind_id":row.blind_id,
                  "commitment_date": date_row.target_date if linked else ""}
        for name in LABELS:
            result[name if name in HUMAN else "human_"+name] = block.at[name,"value"]
        rows.append(result)
    return pd.DataFrame(rows, columns=HUMAN)


def screen_diagnostics(frame, human):
    """Compare machine predictions to locked human decisions, never in the reverse direction."""
    data = frame.set_index("blind_id")
    coded = human.set_index("blind_id").reindex(data.index)
    require(data.index.is_unique and coded[KEY].eq(data[KEY]).all(), "Mismatched adjudication IDs")
    rows = []
    for label in FEATURES["structured"] + ["unconditional_target"]:
        if label == "unconditional_target":
            ref = coded[label]
            pred = data.candidate_filing_date.ne("").astype(int).astype(str).where(data.narrative_status.eq("ok"), "U")
        else:
            pred, ref = data[label], coded["human_"+label]
        rows.append(dict(label=label, **agreement(pred, ref)))
    return pd.DataFrame(rows)


def signed_date(stamp):
    return date.fromisoformat(stamp).isoformat() == stamp and date.fromisoformat(stamp) <= date.today()


def validate_plan(plan, reserved, manual_hash):
    require(plan.get("manual_sha256") == manual_hash, "Validation manual hash mismatch")
    require(signed_date(plan["locked_on"]), "Invalid plan lock day")
    for name in ["approved_by", "pilot_review", "design", "size_justification"]:
        require(isinstance(plan.get(name),str) and plan[name].strip(), f"Missing plan field {name}")
    ids = plan.get("blind_ids")
    require(isinstance(ids, list) and ids and len(ids) == len(set(ids)) and set(ids) <= set(reserved.blind_id),
            "Validation sample requires unique IDs from reserved components")
    require(reserved.partition.eq("validation").all(), "Pilot rows cannot enter validation")
    return reserved.loc[reserved.blind_id.isin(ids)].copy()


def process_stage(stage, frame, folder, dest, definitions, manual_hash):
    """Incomplete deliveries stay in staging. Malformed or contradictory evidence fails closed."""
    empty = pd.DataFrame(columns=HUMAN)
    state = dict(assigned=len(frame), completed_sheets=[], status="awaiting_two_coders")
    sheets = {}
    for role in ROLES:
        path = folder / f"{role}.csv"
        if path.is_file():
            sheets[role] = read_sheet(path, frame)
            state["completed_sheets"].append(role)
        if role != "adjudicated":
            (dest / f"{stage}_{role}.html").write_text(packet(frame, role, stage, definitions), encoding="utf8")
    sign = folder / "attestation.json"
    ids = {s.coder_id.iloc[0].casefold() for s in sheets.values()}
    require(len(ids) == len(sheets), "Coder identities must be distinct")
    if not {"coder_a", "coder_b"} <= sheets.keys():
        require("adjudicated" not in sheets and not sign.exists(), "Adjudication requires both original sheets")
        return state, empty
    metrics, review = compare_pair(sheets["coder_a"], sheets["coder_b"])
    save(metrics, dest / f"{stage}_agreement.csv")
    (dest / f"{stage}_adjudicated.html").write_text(
        packet(frame, "adjudicated", stage, definitions, review), encoding="utf8")
    if "adjudicated" not in sheets:
        require(not sign.exists(), "Sign-off requires an adjudicated sheet")
        state["status"] = "awaiting_adjudication"
        return state, empty
    gold = sheets["adjudicated"]
    a, b = sheets["coder_a"], sheets["coder_b"]
    disagreements = (a.value.ne(b.value) | a.target_date.ne(b.target_date) |
                     a.value.ne(gold.value) | a.target_date.ne(gold.target_date))
    require(gold.loc[disagreements, "notes"].str.strip().ne("").all(), "Adjudication decisions need reasons")
    state["adjudicated_n"] = len(frame)
    if stage == "pilot":
        state["status"] = "calibration_only"
        return state, empty

    evidence = {p.name: file_hash(p) for p in [folder / "plan.json", *(folder / f"{r}.csv" for r in ROLES)]}
    att = dict(manual_sha256=manual_hash, evidence_sha256=evidence, reviewer="", signed_on="",
               independent_coders=False, outcome_blinded=False, adjudication_reviewed=False,
               commitment_links_checked=False, release_for_research=False)
    save(att, dest / "attestation_template.json")
    if not sign.is_file():
        state["status"] = "awaiting_independent_signoff"
        return state, empty
    signed = json.loads(sign.read_text(encoding="utf-8-sig"))
    require(signed.get("evidence_sha256") == evidence and signed.get("manual_sha256") == manual_hash,
            "Signed evidence hashes disagree")
    require(all(signed.get(k) is True for k,v in att.items() if v is False), "Incomplete validation sign-off")
    require(isinstance(signed.get("reviewer"),str) and signed["reviewer"].strip(), "Missing reviewer")
    plan = json.loads((folder / "plan.json").read_text(encoding="utf-8-sig"))
    require(signed_date(signed["signed_on"]) and signed["signed_on"] >= plan["locked_on"], "Invalid signature date")
    state["status"] = "attested_adjudication"
    return state, adjudicated_rows(frame, gold)


def run(root):
    root = Path(root)
    dest = root / "output/audit/pilot"
    folder = root / "data/external/validated/annotations"
    dest.mkdir(parents=True, exist_ok=True)
    # A failed check must never leave an earlier release available to a downstream join.
    save(pd.DataFrame(columns=HUMAN), dest / "human.csv")
    save({"status":"INCOMPLETE"}, dest / "summary.json")
    seed = json.loads((root / "config/settings.json").read_text(encoding="utf-8-sig"))["seed"]
    manual = root / "docs/HUMAN_VALIDATION_PROTOCOL.md"
    manual_hash = file_hash(manual)
    definitions = manual_labels(manual)
    data = read_frame(root, seed)
    pool = data.loc[data.partition.eq("pilot")]
    reserved = data.loc[data.partition.eq("validation")]
    require(set(pool.group).isdisjoint(reserved.group), "Cross-partition leakage")
    selected, coverage, strata = calibration_sample(pool, seed)
    save(coverage, dest / "coverage.csv")
    save(selected[[KEY,"blind_id","group","year"]].merge(strata,on="blind_id",validate="one_to_one"),
         dest / "coordinator.csv")
    save(pd.DataFrame(columns=FIELDS), dest / "coding_template.csv")
    save(dict(approved_by="", locked_on="", pilot_review="", design="", size_justification="",
              manual_sha256=manual_hash, blind_ids=[]), dest / "validation_plan_template.json")
    paths = [folder / stage / name for stage in ("pilot", "validation")
             for name in ("coder_a.csv","coder_b.csv","adjudicated.csv","attestation.json","plan.json")]
    def input_hashes():
        return {p.relative_to(root).as_posix(): file_hash(p) for p in paths if p.is_file()}
    original = input_hashes()
    pilot, _ = process_stage("pilot", selected, folder/"pilot", dest, definitions, manual_hash)
    path = folder / "validation/plan.json"
    if path.is_file():
        plan = json.loads(path.read_text(encoding="utf-8-sig"))
        frame = validate_plan(plan, reserved, manual_hash)
        validation, human = process_stage("validation", frame, folder/"validation", dest, definitions, manual_hash)
    else:
        require(not any(p.parent.name == "validation" and p.exists() for p in paths),
                "Validation labels require a locked validation plan")
        validation, human = dict(status="awaiting_locked_plan", assigned=0), pd.DataFrame(columns=HUMAN)
    require(input_hashes() == original, "Annotation inputs changed during run")
    if not human.empty:
        save(screen_diagnostics(frame, human), dest / "validation_screen_comparison.csv")
    save(human, dest / "human.csv")
    summary = dict(status="ATTESTED_LABELS_AVAILABLE" if len(human) else "BLOCKED_HUMAN_VALIDATION",
                   pilot_n=len(selected), pilot_pool_n=len(pool), pilot_components=selected.group.nunique(),
                   validation_reserved_n=len(reserved), validated_n=len(human),
                   commitment_dates_n=int(human.commitment_date.ne("").sum()), seed=seed,
                   year_min=int(selected.year.min()), year_max=int(selected.year.max()),
                   years=selected.year.nunique(), manual_sha256=manual_hash,
                   assignment_sha256=file_hash(dest/"coordinator.csv"), input_hashes=original,
                   pilot=pilot, validation=validation, human_sha256=file_hash(dest/"human.csv"))
    save(summary, dest / "summary.json")
    print("Calibration cases",len(selected),"adjudicated validation rows",len(human),summary["status"])
    return summary
