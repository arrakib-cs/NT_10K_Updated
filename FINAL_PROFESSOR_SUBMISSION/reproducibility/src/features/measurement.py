"""Measurement audit for NT 10-K disclosures. Diagnostic outputs never enter the forecast freeze."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date
from html import unescape
from html.parser import HTMLParser
from itertools import groupby
import json
import re

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

from src.data.validated import VERIFIED
from src.features.disclosure import RULES
from src.features.measurement_validation import design, evaluation, planning
from src.features.narrative import CUES, PREDICATE, REASONS, VisibleText, sentences
from src.utils.core import AUDIT, CONFIG, EVENTS, KEY, ROOT, checked_join, digest, require, save, strings

OUT = AUDIT / "measurement"
# Four transparent, non-substitutable cue families. No reward or penalty for tone.
ITEMS = ["causal_topic", "detail_anchor", "progress", "reference"]
SHINGLE = re.compile(r"[^\W\d_]+|\d+")
WINDOWS = (365, 1095, 1825)
EXTRA = {
    "hedged_plan": r"\b(?:may|might|possibly|hope[sd]?|aims?|estimates?|believes?|anticipates?|expects?)\b",
    "categorical_plan": r"\b(?:will|shall|undertakes? to|commits? to)\s+(?:file|submit)\b",
    "no_assurance": r"\b(?:cannot|unable to|no assurance|uncertain|unlikely|cannot predict)\b",
    "remediation_action": r"\b(?:remediat(?:ed|ing|e)|engag(?:ed|ing)|hir(?:ed|ing)|reconcil(?:ed|ing)|implement(?:ed|ing))\b",
    "outstanding_work": r"\b(?:unfinished|pending|outstanding|awaiting|unresolved|still reviewing|incomplete)\b",
    "accountability": r"\b(?:our|the|its)\s+(?:management|audit committee|finance team|board|controller|chief financial officer)\b",
}
EXTRA = {k: re.compile(v, re.I) for k, v in EXTRA.items()}


class _OffsetReader(HTMLParser):
    """Retain raw character boundaries through ordinary HTML/entities. Reject uncertain mappings."""

    def __init__(self, raw: str):
        super().__init__(convert_charrefs=False)
        self.raw = raw
        self.starts = [0] + [m.end() for m in re.finditer("\n", raw)]
        self.chars = []
        self.hidden = 0

    def append(self, text: str, length: int | None = None) -> None:
        if self.hidden:
            return
        line, col = self.getpos()
        p = self.starts[line - 1] + col
        for i, ch in enumerate(text):
            if ch in "\u00ad\u200b\ufeff":
                continue
            span = (p, p + length) if length else (p + i, p + i + 1)
            if ch.isspace() or ord(ch) < 32 or 127 <= ord(ch) <= 159:
                if self.chars and self.chars[-1][0] != " ":
                    self.chars.append((" ", span))
            else:
                self.chars.append((ch, span))

    def handle_data(self, data):
        self.append(data)

    def entity(self, tag):
        line, col = self.getpos()
        pos = self.starts[line - 1] + col
        val = tag + (";" if self.raw.startswith(tag + ";", pos) else "")
        self.append(unescape(val), len(val))

    def handle_entityref(self, name):
        self.entity("&" + name)

    def handle_charref(self, name):
        self.entity("&#" + name)

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.hidden += 1
        elif tag in VisibleText.blocks:
            self.append(" ", len(self.get_starttag_text()))

    def handle_endtag(self, tag):
        if tag in {"script", "style"}:
            self.hidden = max(0, self.hidden - 1)
        elif tag in VisibleText.blocks:
            self.append(" ", len(tag) + 3)


def raw_map(raw: str, cleaned: str) -> list[tuple[int, int]] | None:
    """Map an exact reconstruction only. NFC composition and unsupported HTML go to review."""
    reader = _OffsetReader(raw)
    reader.feed(raw)
    reader.close()
    if reader.chars and reader.chars[-1][0] == " ":
        reader.chars.pop()
    if reader.hidden or "".join(pair[0] for pair in reader.chars) != cleaned:
        return None
    return [pair[1] for pair in reader.chars]


def extra_spans(text: str):
    """Distinguish vocabulary scope and record spans without inferring a promise or causal reason."""
    for offset, line in sentences(text):
        plan = PREDICATE.search(line)
        for label, pattern in EXTRA.items():
            if (label.endswith("_plan") or label == "no_assurance") and not plan:
                continue
            for match in pattern.finditer(line):
                a, b = offset + match.start(), offset + match.end()
                yield label, a, b, match.group()
                if plan and RULES["extension"].search(line) and label.endswith("_plan"):
                    yield "plan_with_rule_language", a, b, match.group()


def map_evidence(source: pd.DataFrame, nlp: pd.DataFrame, review: pd.DataFrame):
    """Keep both offset conventions. Original text and quotations remain only in private files."""
    spans = defaultdict(list)
    for stage, frame in (("nlp", nlp), ("disclosure", review.rename(columns={"measure": "variable"}))):
        for rid, label, a, b, quote in frame[[KEY, "variable", "start", "end", "quote"]].itertuples(index=False, name=None):
            spans[rid].append((stage, label, int(a), int(b), quote))
    require(set(spans) <= set(source[KEY]), "Unknown evidence record")
    ledger, cues = [], []
    for row in source.itertuples():
        rid = row.source_record_id
        ok = row.narrative_status == "ok"
        text = row.narrative_clean
        raw = row.NARRATIVE_TEXT
        hits = set()
        mapping = raw_map(raw, text) if ok and raw != text else None
        if ok:
            spans[rid].extend(("context", *s) for s in extra_spans(text))
        for stage, label, a, b, quote in spans[rid]:
            require(ok and 0 <= a < b <= len(text) and text[a:b] == quote, "Invalid clean evidence offsets")
            lo, hi = (a, b) if raw == text else (None, None)
            if mapping:
                lo, hi = mapping[a][0], mapping[b - 1][1]
                require(0 <= lo < hi <= len(raw), "Invalid raw evidence offsets")
            ledger.append((rid, stage, label, a, b, lo, hi, "mapped" if lo is not None else "review"))
            if stage == "context":
                hits.add(label)
        cues.append({KEY: rid, **{k: int(k in hits) if ok else None for k in [*EXTRA, "plan_with_rule_language"]}})
    cols = [KEY, "stage", "measure", "start", "end", "raw_start", "raw_end", "status"]
    table = pd.DataFrame(ledger, columns=cols)
    for name in ["raw_start", "raw_end"]:
        table[name] = table[name].astype("Int64")
    return table, pd.DataFrame(cues)


def shingles(text: str) -> set[tuple[str, ...]]:
    """Lowercase five-token shingles. Mask digit runs and exclude fixed stock phrases."""
    tokens = ["#" if s.isdecimal() else s.lower() for s in SHINGLE.findall(CUES["boilerplate_count"].sub(" ", text))]
    return set(zip(*(tokens[i:] for i in range(5))))


def history(data: pd.DataFrame) -> pd.DataFrame:
    """Day-batched past text comparison and distinct prior-period clocks. Current outcomes excluded."""
    seen, postings, text_firms = defaultdict(list), {}, set()
    records = []
    ordered = data.sort_values(["notice_date", KEY]).itertuples(index=False)
    for when, group in groupby(ordered, key=lambda r: r.notice_date):
        now = date.fromisoformat(when)
        batch = []
        for r in group:
            firm = r.gvkey
            ok = r.narrative_status == "ok"
            own = shingles(r.narrative_clean) if ok else set()
            topics = {k for k in REASONS if getattr(r, k) == "1"} if ok else None
            old = [v for v in seen[firm] if firm and r.report_period and v[0].report_period
                   and v[0].report_period != r.report_period]
            counts = Counter(item[0].report_period for item in old)
            unique = [v for v in old if counts[v[0].report_period] == 1]
            rec = {KEY: r.source_record_id, "shingles": len(own) if ok else None,
                   "prior_periods": len(counts), "ambiguous_periods": len(counts) - len(unique),
                   "since_last_days": (now - old[-1][1]).days if old else None,
                   "cross_firm_share": None, "previous_jaccard": None, "new_shingle_share": None,
                   "changed_topics": None, "new_topics": None}
            if own and firm and len(text_firms) > int(firm in text_firms):
                rec["cross_firm_share"] = sum(s in postings and postings[s] != firm for s in own) / len(own)
            if old and ok:
                prev, _, other, before = old[-1]
                if (len([v for v in old if v[0].notice_date == prev.notice_date]) == 1
                        and counts[prev.report_period] == 1 and before is not None):
                    if own and other:
                        rec["previous_jaccard"] = len(own & other) / len(own | other)
                        rec["new_shingle_share"] = len(own - other) / len(own)
                    rec["changed_topics"] = int(topics != before)
                    rec["new_topics"] = len(topics - before)
            ages = [(v[0], (now - v[1]).days) for v in unique]
            for days in WINDOWS:
                rec[f"prior_periods_{days}"] = sum((now - v[1]).days <= days for v in old
                                                    if counts[v[0].report_period] == 1)
            verified = [(v, age) for v, age in ages if r.verified_cik and r.notice_accession
                        and v.verified_cik == r.verified_cik and v.notice_accession
                        and r.notice_accession != v.notice_accession]
            # Weighted outcomes on reviewed events only. No unobservable nonfilers counted as successes.
            for kind, field, stamp in [("delay", "statutory_delay", "outcome_available_date"),
                                       ("legal", "regulatory_breach", "legal_available_date"),
                                       ("commitment", "commitment_breach", "commitment_available_date")]:
                mature = [(float(getattr(v, field)), age) for v, age in verified
                          if getattr(v, field) != "" and v.notice_date <= getattr(v, stamp) < when]
                for days in (*WINDOWS, None):
                    values = [y for y, t in mature if days is None or t <= days]
                    suffix = str(days or "all")
                    rec[f"{kind}_n_{suffix}"] = len(values)
                    rec[f"{kind}_mean_{suffix}"] = sum(values) / len(values) if values else None
                for half in (365, 1095):
                    weights = np.array([2**(-age / half) for _, age in mature])
                    rec[f"{kind}_decay_{half}"] = (float(np.average([y for y, _ in mature], weights=weights))
                                                  if mature else None)
                rec[f"{kind}_last_change"] = (mature[-1][0] - mature[-2][0] if len(mature) > 1
                                              and mature[-1][1] != mature[-2][1] and
                                              (len(mature) == 2 or mature[-2][1] != mature[-3][1]) else None)
            records.append(rec)
            batch.append((r, now, own, topics))
        for item in batch:
            firm = item[0].gvkey
            if firm:
                seen[firm].append(item)
                if item[2]:
                    text_firms.add(firm)
                for s in item[2]:
                    postings[s] = firm if postings.get(s, firm) == firm else None
    return pd.DataFrame(records)


def compare_weights(data: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Compare alternative descriptions of observed cues without generating a trust score."""
    observed = data.narrative_status.eq("ok")
    facets = data[ITEMS].astype(float)
    require(facets.notna().all(axis=1).equals(observed) and
            facets.loc[observed].isin([0, 1]).all().all(), "Invalid facet values")
    profiles = pd.DataFrame({KEY: data[KEY], "cue_fraction": facets.mean(axis=1, skipna=False),
                             "domain_fraction": (facets.causal_topic + facets.progress +
                                                 (facets.detail_anchor + facets.reference) / 2) / 3})
    for item in ITEMS:
        profiles["omit_" + item] = facets.drop(columns=item).mean(axis=1, skipna=False)
    training = observed & data.partition.eq("pilot") & data.notice_date.lt("2020-01-01")
    test = observed & data.partition.eq("validation") & data.notice_date.ge("2020-01-01")
    require(set(data.loc[training, "group"]).isdisjoint(data.loc[test, "group"]), "Cross-component PCA")
    fit = facets.loc[training]
    info = {"training_n": int(training.sum()), "comparison_n": int(test.sum()), "items": ITEMS}
    profiles["pc1"] = np.nan
    if (fit.nunique() > 1).all() and len(fit) > len(ITEMS) and test.any():
        scale = StandardScaler().fit(fit)
        model = PCA(n_components=1, svd_solver="full").fit(scale.transform(fit))
        sign = 1 if model.components_[0].sum() >= 0 else -1
        profiles.loc[test, "pc1"] = sign * model.transform(scale.transform(facets.loc[test]))[:, 0]
        info.update(loadings=(sign * model.components_[0]).tolist(), variance=float(model.explained_variance_ratio_[0]),
                    mean=scale.mean_.tolist(), scale=scale.scale_.tolist())
    comparisons = []
    for k in profiles.columns[2:]:
        paired = profiles.loc[test, ["cue_fraction", k]].dropna()
        rho = paired.rank().corr().iloc[0, 1]
        comparisons.append(dict(method=k, n=len(paired), spearman=rho,
                                changed_fraction=((paired[k] - paired.cue_fraction).abs() > 1e-10).mean()
                                if k != "pc1" else None))
    return profiles, pd.DataFrame(comparisons), info


def run() -> dict:
    """Audit raw offsets, variability, history support and blinded validation readiness."""
    save({"status": "INCOMPLETE"}, OUT / "summary.json")
    release = AUDIT / "pilot"
    prior = AUDIT / "disclosure"
    files = [EVENTS, VERIFIED, AUDIT / "10_validated.json", AUDIT / "nlp_private_key.csv",
             AUDIT / "nlp_evidence.csv", prior / "evidence.csv", prior / "review.csv", prior / "summary.json",
             release / "summary.json", release / "coordinator.csv", release / "human.csv",
             ROOT / "docs/MEASUREMENT_MANUAL.md", ROOT / "docs/TRUST_SCORE_METHODOLOGY.md"]
    def inputs():
        return {p.relative_to(ROOT).as_posix(): digest(p) for p in files}
    hashes = inputs()
    pilot = json.loads((release / "summary.json").read_text(encoding="utf8"))
    audit = json.loads((prior / "summary.json").read_text(encoding="utf8"))
    frozen = json.loads((AUDIT / "10_validated.json").read_text(encoding="utf8"))
    require(digest(EVENTS) == frozen["source_sha256"] and digest(VERIFIED) == frozen["panel_sha256"]
            and digest(release / "human.csv") == pilot["human_sha256"]
            and digest(release / "coordinator.csv") == pilot["assignment_sha256"]
            and pilot["validated_n"] == audit["human_validated"]
            and all(audit["input_sha256"][k] == hashes[k] for k in hashes.keys() & audit["input_sha256"].keys()),
            "Review evidence fingerprint mismatch")
    # Restrict fields explicitly. Adjudicated outcomes are used only for strictly prior histories.
    raw_names = [KEY, "FORM_FKEY", "gvkey", "notice_date", "report_period", "NARRATIVE_TEXT", "narrative_clean",
                 "narrative_status", "word_count", "ff12", "repeat_filer", "boilerplate_count", *REASONS,
                 "detail_count", "milestone_count", "organization_count", "candidate_filing_date",
                 "filing_expectation", "filing_relative", "filing_negation", "filing_conditional", "filing_dated"]
    evidence_names = [KEY, "verified_cik", "notice_accession", "statutory_delay", "outcome_available_date",
                      "regulatory_breach", "legal_available_date", "commitment_breach",
                      "commitment_available_date", "pit_log_assets"]
    d = pd.read_csv(EVENTS, dtype=str, keep_default_na=False, usecols=raw_names)
    reviewed = strings(VERIFIED)
    identity = [KEY, "FORM_FKEY", "gvkey", "notice_date", "report_period"]
    require(d[identity].equals(reviewed[identity]) and len(d) == frozen["rows"] and d[KEY].is_unique
            and d.FORM_FKEY.str.strip().str.upper().eq("NT 10-K").all(), "Invalid NT cohort")
    d = checked_join(d, reviewed[evidence_names])
    d = checked_join(d, strings(AUDIT / "nlp_private_key.csv"))
    fields = ["causal_topic", "progress_action", "record_reference", "undertaking", "qualification", "extension",
              "revision", "withdrawal", "direct_date_iso", "severe_issue"]
    d = checked_join(d, strings(prior / "review.csv")[[KEY, *fields]])
    ok = d.narrative_status.eq("ok")
    d["detail_anchor"] = (pd.to_numeric(d.detail_count).gt(0) | pd.to_numeric(d.organization_count).gt(0)).astype(float).where(ok)
    d["progress"] = (pd.to_numeric(d.progress_action).eq(1) | d.milestone_count.ne("0")).astype(float).where(ok)
    d["reference"] = pd.to_numeric(d.record_reference).eq(1).astype(float).where(ok)
    d["causal_topic"] = pd.to_numeric(d.causal_topic).where(ok)
    mapped, extra = map_evidence(d, strings(AUDIT / "nlp_evidence.csv"), strings(prior / "evidence.csv"))
    hist = history(d)
    profiles, sensitivity, pca = compare_weights(d)
    records = checked_join(checked_join(hist, extra), profiles)
    flags = ["filing_expectation", "filing_dated", "filing_relative", "filing_negation", "filing_conditional",
             "undertaking", "qualification", "extension", "revision", "withdrawal", "severe_issue"]
    records = checked_join(records, d[[KEY, *ITEMS, *flags]])
    records = records.set_index(KEY).loc[d[KEY]].reset_index()
    records["date_undertaking_screen"] = (d.direct_date_iso.ne("") & pd.to_numeric(d.undertaking).eq(1)
                                           & d.filing_negation.eq("0")).astype(float).where(ok)
    records["verified_compliance_fraction"] = 1 - pd.to_numeric(records.legal_mean_all)
    records["verified_fulfillment_fraction"] = 1 - pd.to_numeric(records.commitment_mean_all)
    records["cue_hits_per_100_words"] = 400 * records.cue_fraction / pd.to_numeric(d.word_count)
    require(records[KEY].tolist() == d[KEY].tolist() and records.loc[~ok, ITEMS].isna().all().all(),
            "Missing records or inappropriate zero filling")
    seed = CONFIG["seed"]
    proposed, overview, strata = design(d, strings(release / "coordinator.csv"), seed)
    precision, power = planning(len(proposed), d.loc[d.partition.eq("validation"), "group"].nunique())
    accuracy, quality = evaluation(d, proposed, pilot, strings(AUDIT / "nlp_evidence.csv"), seed)
    coverage = []
    for k in [*ITEMS, *flags, *EXTRA, "plan_with_rule_language", "date_undertaking_screen", "cue_fraction",
              "previous_jaccard", "cross_firm_share", "changed_topics", "verified_compliance_fraction",
              "verified_fulfillment_fraction"]:
        vals = pd.to_numeric(records[k]).dropna()
        coverage.append(dict(measure=k, observed=len(vals), missing=len(d) - len(vals),
                             nonzero=int(vals.ne(0).sum()), mean=vals.mean(), median=vals.median()))
    outputs = dict(profiles=records, offsets=mapped, sensitivity=sensitivity, coverage=pd.DataFrame(coverage),
                   strata=strata, proposal=proposed, design=overview, precision=precision, power=power,
                   accuracy=accuracy, annotation_errors=quality)
    for k, frame in outputs.items():
        save(frame, OUT / f"{k}.csv")
    require(hashes == inputs(), "Changed measurement evidence")
    summary = dict(status="BLOCKED_HUMAN_VALIDATION" if not pilot["validated_n"] else "REVIEW_REQUIRED",
                   candidates=len(d), usable=int(ok.sum()), pilot=pilot["pilot_n"], reserved=pilot["validation_reserved_n"],
                   human_validated=pilot["validated_n"], trust_scored=0,
                   prior_comparable=int(records.previous_jaccard.notna().sum()),
                   other_firm_text_n=int(records.cross_firm_share.notna().sum()),
                   prior_verified_delay=int(records.delay_n_all.gt(0).sum()),
                   prior_verified_legal=int(records.legal_n_all.gt(0).sum()),
                   prior_verified_commitment=int(records.commitment_n_all.gt(0).sum()),
                   raw_mapped=int(mapped.status.eq("mapped").sum()), raw_unresolved=int(mapped.status.ne("mapped").sum()),
                   validation_plan_n=len(proposed), assigned_validation=pilot["validation"]["assigned"],
                   date_plans=int(records.date_undertaking_screen.sum()),
                   overlap_flags=int(records.previous_jaccard.ge(.8).sum()),
                   component_metrics=len(accuracy), weight_comparisons=len(sensitivity), pca=pca,
                   pit_size_available=int(d.pit_log_assets.ne("").sum()), seed=seed,
                   table_sha256={k: digest(OUT / f"{k}.csv") for k in outputs}, input_sha256=hashes,
                   scope="Exploratory cue diagnostics. No Trust or strict prediction release.")
    save(summary, OUT / "summary.json")
    print(summary)
    return summary
