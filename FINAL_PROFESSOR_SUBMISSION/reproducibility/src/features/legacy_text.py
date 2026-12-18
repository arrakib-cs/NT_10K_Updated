"""Isolated original 02 / 03b arithmetic. Read old score inputs only for replication."""
from __future__ import annotations

import ast
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd


def legacy_basic(raw):
    """Deliberately retain original cleaning, punctuation and zero-denominator conventions."""
    text = re.sub(r"<[^>]+>", " ", raw)
    text = re.sub(r"http\S+|www\.\S+", " ", text)
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"""[^\w\s\.,;:'"-]""", " ", text).lower().strip()
    words, sentences = len(text.split()), len(re.findall(r"[.!?]+", text))
    numbers = len(re.findall(r"\b\d+[\d,\.]*%?\b", text))
    dates = sum(len(re.findall(pattern, text)) for pattern in [
        r"\b(january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{1,2}\b",
        r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b", r"\b\d{4}[-/]\d{1,2}[-/]\d{1,2}\b"])
    return {"narrative_cleaned": text, "word_count": words, "sentence_count": sentences,
            "avg_words_per_sentence": words / sentences if sentences else 0,
            "number_count": numbers, "date_count": dates, "char_count": len(text),
            "numerical_density": numbers / words * 100 if words else 0,
            "ln_word_count": np.log1p(words), "ln_sentence_count": np.log1p(sentences)}


def literal_patterns(path):
    # Never import or execute the archive. Read only the five lists of literal patterns.
    wanted = {"SPECIFIC_REASONS", "VAGUE_BOILERPLATE", "PARTY_PATTERNS", "DATE_PROMISE_PATTERNS", "HISTORY_PATTERNS"}
    patterns = {}
    for node in ast.parse(path.read_text(encoding="utf-8-sig")).body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            key = node.targets[0].id
            if key in wanted:
                patterns[key] = [re.compile(p, re.I if key == "DATE_PROMISE_PATTERNS" else 0)
                                 for p in ast.literal_eval(node.value)]
    if set(patterns) != wanted:
        raise ValueError("Archive 03b no longer has all literal lists")
    return patterns


def legacy_transparency(text, patterns):
    def hits(name):
        return sum(p.search(text) is not None for p in patterns[name])

    score = (hits("SPECIFIC_REASONS") - hits("VAGUE_BOILERPLATE") * .5) / 5 if len(text) >= 20 else 0
    values = [min(max(score, 0), 1), min(hits("PARTY_PATTERNS") / 2, 1),
              float(bool(hits("DATE_PROMISE_PATTERNS"))), min(hits("HISTORY_PATTERNS"), 1)]
    return dict(zip(["TRANSP_REASON", "TRANSP_PARTY", "TRANSP_DATE", "TRANSP_HISTORY", "TRANSPARENCY"],
                    [*values, sum(values) / 4], strict=True))


def compare_archive(root: Path):
    config = root / "config/archive.json"
    dest = root / "output/historical/text"
    dest.mkdir(parents=True, exist_ok=True)
    status = {}
    from src.utils.archives import locations
    archive = Path(locations(root)["canonical"]) if config.exists() else None
    comparisons = []
    for stage, filename in [("02", "data_with_text_features.csv"), ("03b", "data_03_components.csv")]:
        try:
            if not archive:
                raise FileNotFoundError("no archive config")
            def read_legacy(name, cols):
                df = pd.read_csv(archive / "data/processed" / name, dtype=str, keep_default_na=False,
                                 usecols=["gvkey", "year", "FORM_FKEY", *cols])
                if not df.FORM_FKEY.str.strip().str.upper().eq("NT 10-K").all():
                    raise ValueError("nonannual notices found")
                # This key is ONLY used to check archived artifacts with the same unique key.
                return df.set_index(["gvkey", "year"], verify_integrity=True)

            old = read_legacy("clean_data.csv", ["narrative_clean"])
            if stage == "02":
                features = pd.DataFrame([legacy_basic(t) for t in old.narrative_clean], index=old.index)
                features["text_length_bin"] = pd.cut(
                    features.word_count, [0, 50, 100, 200, 500, 1000, 10000],
                    labels=["0-50", "51-100", "101-200", "201-500", "501-1000", "1000+"]
                ).astype("string").fillna("")
            else:
                patterns = literal_patterns(archive / "scripts/03b_transparency_rebuild.py")
                historical = read_legacy("data_with_text_features.csv", ["narrative_cleaned"])
                features = pd.DataFrame([legacy_transparency(t.lower(), patterns) for t in historical.narrative_cleaned],
                                        index=historical.index)
            expected = read_legacy(filename, list(features.columns))
            common = features.index.intersection(expected.index)
            if len(common) == 0:
                raise ValueError("no matched archived keys")
            status[stage] = {"matched": len(common), "only_input": len(features) - len(common),
                             "only_output": len(expected) - len(common)}
            for field in features:
                a, b = features.loc[common, field], expected.loc[common, field]
                if field in {"narrative_cleaned", "text_length_bin"}:
                    matched, delta = int((a == b).sum()), None
                else:
                    b = pd.to_numeric(b, errors="coerce")
                    matched = int(np.isclose(a, b, rtol=0, atol=1e-10).sum())
                    delta = (a-b).abs().max()
                comparisons.append((stage, filename, field, len(common), matched, len(common)-matched, delta))
        except (OSError, ValueError, KeyError, SyntaxError, re.error) as exc:
            status[stage] = {"blocked": str(exc)}
    pd.DataFrame(comparisons, columns=["stage","archive","field","compared","match","different","max_abs_error"]
                 ).to_csv(dest / "comparison.csv", index=False)
    (dest / "coverage.json").write_text(json.dumps(status, indent=2), encoding="utf-8")
    return status
