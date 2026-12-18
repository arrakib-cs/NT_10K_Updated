"""Phases 07-09. Preserve every annual notice, write evidence and isolate archive checks."""
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.features.legacy_text import compare_archive
from src.features.narrative import FEATURES, METRICS, REASONS, SHARES, extract, load_lm
from src.features.annotations import prepare_packets


def metadata():
    """One entry per newly exported variable."""
    rows = []
    def add(field, definition, formula, units="flag", kind="integer", availability="NT filing (date only)",
            status="provisional text cue, independent validation pending"):
        source = "NARRATIVE_TEXT"
        if field in [*SHARES, "lexicon_coverage"]:
            source += " + LM_MasterDictionary.csv"
            availability = "retrospective lexicon snapshot"
        if field.startswith("candidate_"):
            source += " + FILE_DATE"
        rows.append(dict(variable=field, source=source, definition=definition, type=kind, formula=formula,
                         units=units, availability=availability, validation=status))

    add("narrative_clean", "Readable text with original case and punctuation",
        "Visible HTML text, NFC, controls and spaces normalized", "text", "string", status="derived, cross-check raw")
    add("narrative_status", "Text extraction state", "missing / parse_failure / no_words / placeholder / ok",
        "category", "string", status="quality flag")
    add("narrative_sha256", "Exact cleaned-text fingerprint", "SHA256(UTF8(narrative_clean)) for nonempty text",
        "digest", "string", status="derived identifier only")
    add("repeated_text_retrospective", "Repeated cleaned text among usable notices",
        "same cleaned digest on two or more usable rows", availability="full sample", status="audit only")
    add("candidate_date_status", "Filing target screen or reason withheld",
        "filing_candidates rules, retain all conflict codes", "category", "string")
    add("candidate_filing_date", "Possible explicit calendar target for filing",
        "one linked full date >= notice, no conflicting cue; never used to score fulfillment", "ISO date", "date")
    for name, definition in {
        "filing_expectation":"filing predicate including negative statements",
        "filing_negation":"filing predicate near negative or inability cue",
        "filing_conditional":"filing predicate with a condition in the sentence",
        "filing_dated":"filing predicate followed by a target preposition and date literal",
        "filing_relative":"filing predicate followed by relative timing language",
        **{name: name.removeprefix("reason_") + " topic mention, causation unverified" for name in REASONS}
    }.items():
        add(name, definition, "1 if any matching evidence span, 0 if no hit, missing if unusable")
    for name, definition in {
        "word_count":"Unicode letter sequences", "sentence_count":"sentence segments containing letters",
        "detail_count":"amounts, percentages or specified quantities",
        "date_count":"date expressions including partial or invalid dates", "organization_count":"possible named organizations",
        "milestone_count":"phrases about completion or progress", "boilerplate_count":"fixed generic phrases"
    }.items():
        add(name, definition, "nonoverlapping matches of corresponding rule in src/features/narrative.py", "count")
    add("words_per_sentence","Sentence length proxy for readability", "word_count / sentence_count", "words", "float")
    add("long_word_share","Long word frequency", "tokens of 7+ letters / word_count", "fraction", "float")
    add("lexicon_coverage","Dictionary coverage", "tokens found in LM / word_count","fraction","float")
    for name, code in SHARES.items():
        add(name, f"{code} token frequency", f"tokens with LM {code} > 0 / word_count", "fraction", "float")
    return pd.DataFrame(rows)


def run(root):
    audit, docs = root / "output/audit", root / "docs"
    audit.mkdir(exist_ok=True, parents=True)
    docs.mkdir(exist_ok=True, parents=True)
    path = root / "data/interim/01_nt10k_inventory.csv"
    raw = pd.read_csv(path, usecols=["FORM_FKEY", "source_record_id", "NARRATIVE_TEXT", "FILE_DATE", "gvkey"],
                      dtype=str, keep_default_na=False)
    if (raw.empty or not raw.FORM_FKEY.str.strip().str.upper().eq("NT 10-K").all()
            or not raw.source_record_id.is_unique or raw.source_record_id.eq("").any()):
        raise ValueError("Expected unique nonempty source_record_id values for an NT 10-K only inventory")
    dictionary = root / "data/dictionaries/LM_MasterDictionary.csv"
    config = json.loads((root / "config/settings.json").read_text(encoding="utf-8-sig"))
    digest = hashlib.sha256(dictionary.read_bytes()).hexdigest()
    if digest != config["inputs"][dictionary.relative_to(root).as_posix()]:
        raise ValueError("LM snapshot has changed, review the new version before extraction")
    terms = load_lm(dictionary)
    notices = pd.to_datetime(raw.FILE_DATE, format="%m/%d/%Y", errors="coerce")
    rows, evidence_counts = [], Counter()
    with (audit / "nlp_evidence.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["source_record_id", "variable", "start", "end", "quote"])
        for rid, text, stamp in zip(raw.source_record_id, raw.NARRATIVE_TEXT, notices, strict=True):
            row, spans = extract(text, stamp.date() if pd.notna(stamp) else None, terms)
            for key, start, end, quote in spans:
                if not quote or row["narrative_clean"][start:end] != quote:
                    raise ValueError(f"Bad evidence offset at source {rid}")
                writer.writerow([rid, key, start, end, quote])
                evidence_counts[key] += 1
            rows.append({"source_record_id": rid, **row})
    features = pd.DataFrame(rows)
    ok = features.narrative_status.eq("ok")
    repeats = features.loc[ok, "narrative_sha256"].duplicated(keep=False)
    features["repeated_text_retrospective"] = repeats.astype("Int64")
    if features.loc[~ok, METRICS].notna().any().any() or features.loc[ok, METRICS].isna().any().any():
        raise ValueError("Extraction states disagree with missingness")
    meta = metadata()
    if set(meta.variable) != set(features.columns) - {"source_record_id"} or not meta.variable.is_unique:
        raise ValueError("Incomplete narrative metadata")
    for field in meta.loc[meta.type.eq("integer"), "variable"]:
        features[field] = features[field].astype("Int64")
    features.to_csv(root / "data/interim/07_narrative.csv", index=False)
    meta.to_csv(docs / "nlp_dictionary.csv", index=False)
    (docs / "nlp_features.json").write_text(json.dumps(FEATURES, indent=2), encoding="utf-8")
    candidates = ["source_record_id", "candidate_date_status", "candidate_filing_date", *FEATURES["structured"]]
    features[candidates].to_csv(audit / "nlp_candidates.csv", index=False)
    summary = {
        "candidate_rows": len(features), "terms": len(terms), "lm_sha256": digest,
        "extraction": features.narrative_status.value_counts().to_dict(),
        "usable_distinct_texts": features.loc[ok, "narrative_sha256"].nunique(),
        "usable_rows_in_repeated_text_groups": int(repeats.sum()),
        "date_status": features.candidate_date_status.value_counts().to_dict(),
        "evidence_spans": dict(evidence_counts), "structured_hits": features[FEATURES["structured"]].sum().to_dict(),
        "human_validation": "pending; no automated coding establishes a promise, honesty, or a cause",
        "annotation_packets": prepare_packets(raw, features, audit, config["seed"]),
    }
    (audit / "nlp_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("07-09", summary["extraction"], "evidence spans", sum(evidence_counts.values()))
    print("Historical text comparisons", compare_archive(root))


if __name__ == "__main__":
    run(ROOT)
