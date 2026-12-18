"""Prepare outcome-blind packets and score independently supplied human labels."""
from __future__ import annotations

import hashlib
import json
from datetime import date

import pandas as pd

from src.features.narrative import FEATURES

# Binary cues map to machine indicators. Additional codes are only for humans.
LABELS = [*FEATURES["structured"], "reason_other", "specific_detail", "milestone", "named_actor",
          "verifiable_claim", "severe_problem", "explicit_commitment", "unconditional_target"]
FIELDS = ["blind_id", "coder_id", "label", "value", "start", "end", "evidence", "target_date", "notes"]


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def group_ids(frame):
    """Connected components keep the same firm and exact usable texts together."""
    links = {}

    def component(item):
        links.setdefault(item, item)
        while links[item] != item:
            links[item] = links[links[item]]
            item = links[item]
        return item

    for key, sha, status in zip(frame.gvkey, frame.narrative_sha256, frame.narrative_status, strict=True):
        if key and sha and status == "ok":
            left, right = sorted([component("g" + key), component("t" + sha)])
            links[right] = left
    return [component("g" + key) if key else component("t" + sha) if sha else "r" + rid
            for key, sha, rid in zip(frame.gvkey, frame.narrative_sha256, frame.source_record_id, strict=True)]


def prepare_packets(raw, features, audit, seed):
    merged = raw.merge(features, on="source_record_id", how="left", validate="one_to_one")
    merged["group"] = [digest(f"nt10k-{seed}:{g}") for g in group_ids(merged)]
    merged["blind_id"] = [digest(f"blind-{seed}:{rid}:{text}")[:20] for rid, text in
                          zip(merged.source_record_id, merged.NARRATIVE_TEXT, strict=True)]
    if not merged.blind_id.is_unique:
        raise ValueError("Blind identifier collision")
    merged["partition"] = merged.group.map(lambda x: "pilot" if int(x[:8],16) % 10 == 0 else "validation")
    merged = merged.sort_values("blind_id")
    merged[["blind_id", "source_record_id", "group", "partition"]].to_csv(
        audit / "nlp_private_key.csv", index=False)
    pd.DataFrame(columns=FIELDS).to_csv(audit / "nlp_annotation_template.csv", index=False)
    for partition, group in merged.groupby("partition"):
        with (audit / f"nlp_blind_{partition}.jsonl").open("w", encoding="utf-8") as out:
            for row in group.itertuples():
                # Raw remains available to verify formatting, but no labels or outcome fields appear here.
                out.write(json.dumps({"blind_id": row.blind_id, "notice": row.FILE_DATE,
                                      "raw": row.NARRATIVE_TEXT, "clean": row.narrative_clean},
                                     ensure_ascii=False) + "\n")
    return merged.partition.value_counts().to_dict()


def check_sheet(sheet, texts):
    if list(sheet.columns) != FIELDS or sheet.empty:
        raise ValueError("Use the unaltered annotation CSV schema and at least one complete case")
    if sheet.coder_id.nunique() != 1 or not sheet.coder_id.iloc[0].strip():
        raise ValueError("Exactly one nonempty coder ID is required per file")
    if sheet.duplicated(["blind_id", "label"]).any():
        raise ValueError("Duplicate coded item")
    for row in sheet.itertuples():
        if row.blind_id not in texts or row.label not in LABELS or row.value not in {"1", "0", "U"}:
            raise ValueError(f"Invalid case, label or value on line {row.Index+2}")
        if row.value == "U" and not row.notes.strip():
            raise ValueError("Explain unassessable labels")
        if row.value == "1" or row.evidence or row.start or row.end:
            start, end = int(row.start), int(row.end)
            text = texts[row.blind_id]
            if not (0 <= start < end <= len(text)) or text[start:end] != row.evidence:
                raise ValueError("Evidence offsets do not reproduce the quotation")
        if row.label == "unconditional_target" and row.value == "1":
            if date.fromisoformat(row.target_date).isoformat() != row.target_date:
                raise ValueError("Expected ISO date")
        elif row.target_date:
            raise ValueError("Only positive unconditional_target may carry a date")
    if not sheet.groupby("blind_id").size().eq(len(LABELS)).all():
        raise ValueError("Code every label for every included case, using U where necessary")
    return sheet.set_index(["blind_id", "label"]).sort_index()


def agreement(left, right):
    """Binary pairwise agreement with explicit abstention counts. Degenerate metrics stay missing."""
    usable = left.isin(["0", "1"]) & right.isin(["0", "1"])
    x, y = left[usable].eq("1"), right[usable].eq("1")
    tp, fp, fn, tn = (int(mask.sum()) for mask in (x & y, x & ~y, ~x & y, ~x & ~y))
    def ratio(num, denom):
        return num / denom if denom else None
    obs = ratio(tp+tn, len(x))
    chance = x.mean()*y.mean() + (1-x.mean())*(1-y.mean()) if len(x) else 1
    return dict(submitted=len(left), scored=len(x), left_unknown=int((~left.isin(["0","1"])).sum()),
                right_unknown=int((~right.isin(["0","1"])).sum()), tp=tp, fp=fp, fn=fn, tn=tn,
                agreement=obs, kappa=(obs-chance)/(1-chance) if chance < 1 else None,
                precision=ratio(tp, tp+fp), recall=ratio(tp, tp+fn), f1=ratio(2*tp, 2*tp+fp+fn))


def score_annotations(root):
    folder = root / "data/external/annotations"
    audit = root / "output/audit"
    def read(path):
        return pd.read_csv(path, dtype=str, keep_default_na=False)
    key = read(audit / "nlp_private_key.csv")
    coded = key.loc[key.partition.eq("validation")].merge(
        read(root / "data/interim/07_narrative.csv"), on="source_record_id", validate="one_to_one").set_index("blind_id")
    texts = coded.narrative_clean.to_dict()
    sheets = [check_sheet(read(folder / f"{name}.csv"), texts) for name in ("coder_a", "coder_b", "adjudicated")]
    if len({sheet.coder_id.iloc[0] for sheet in sheets}) != 3:
        raise ValueError("Three distinct coder identifiers required")
    a, b, gold = sheets
    if not a.index.equals(b.index) or not a.index.equals(gold.index):
        raise ValueError("All sheets must cover identical cases and labels")
    rows = []
    for label in LABELS:
        left, right, ref = [sheet.xs(label, level="label") for sheet in sheets]
        row = agreement(left.value, right.value)
        if label == "unconditional_target":
            both = left.value.eq("1") & right.value.eq("1")
            row.update(date_pairs=int(both.sum()), date_matches=int(left.target_date[both].eq(right.target_date[both]).sum()))
        rows.append(dict(comparison="a_vs_b", label=label, **row))
        if label in FEATURES["structured"] or label == "unconditional_target":
            case = coded.loc[ref.index]
            if label == "unconditional_target":
                pred = case.candidate_filing_date.ne("").astype(int).astype(str).where(case.narrative_status.eq("ok"), "U")
                both = pred.eq("1") & ref.value.eq("1")
                extra = dict(date_pairs=int(both.sum()), date_matches=int(case.candidate_filing_date[both].eq(
                    ref.target_date[both]).sum()))
            else:
                pred, extra = case[label], {}
            rows.append(dict(comparison="screen_vs_adjudicated", label=label, **agreement(pred, ref.value), **extra))
    results = pd.DataFrame(rows)
    results["validation_pool_size"] = len(coded)
    return results
