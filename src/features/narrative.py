"""Outcome-blind extraction from NT 10-K narratives. All semantic labels are candidates."""
from __future__ import annotations

import csv
import hashlib
import re
import unicodedata
from collections import Counter
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

# Tuple order is part of the model interface. Dictionary categories may overlap.
LM = ("Positive", "Negative", "Uncertainty", "Strong_Modal")
REASON_PATTERNS = {
    "accounting": r"restat(?:e|ing|ed|ement)s?|accounting (?:issues?|matters?|treatment|errors?|adjustments?|for|standards?)|"
                  r"revenue recognition|impairment|valuation of|stock[ -]based compensation|derivatives?|reconcil\w+|"
                  r"tax provision|misstatements?|purchase accounting",
    "audit": r"audit(?:s|or|ors|ing)?|independent (?:registered public )?account(?:ant|ants|ing firm)|PCAOB",
    "control": r"internal controls?|ICFR|material weakness(?:es)?|significant deficienc(?:y|ies)|"
               r"disclosure controls?|section 404",
    "operational": r"staff(?:ing)? (?:shortages?|turnover|changes?)|personnel|resign\w*|reorganiz\w*|"
                   r"systems? (?:conversion|migration|implementation|failure|upgrade)|ERP|cyber\w+|"
                   r"lack of resources|limited resources|relocation|key employees?",
    "external": r"pandemic|COVID(?:[ -]?19)?|coronavirus|hurricane\w*|flood(?:s|ing)?|earthquakes?|"
                r"natural disasters?|government shutdown|tornado\w*|wildfire\w*|power outage|severe weather",
    "legal": r"litigation|investigat\w+|subpoena\w*|regulatory (?:inquir\w+|review)|"
             r"SEC (?:comments?|inquir\w+|review)|lawsuits?|bankrupt\w*",
    "transaction": r"acquisitions?|mergers?|divestitures?|dispositions?|business combinations?|"
                   r"reverse split|recapitalization|restructuring|financing transaction|spin[ -]?off",
}
REASONS = {f"reason_{k}": re.compile(rf"\b(?:{p})\b", re.I) for k, p in REASON_PATTERNS.items()}
FILING = ["filing_expectation", "filing_negation", "filing_conditional", "filing_dated", "filing_relative"]
SHARES = {f"lm_{k.lower()}_share": k for k in LM}
FEATURES = {
    "structured": [*FILING, *REASONS],
    "narrative": ["word_count", "words_per_sentence", "long_word_share", *SHARES,
                  "detail_count", "date_count", "organization_count", "milestone_count", "boilerplate_count"],
    "reasons": list(REASONS),
}
METRICS = [*FEATURES["structured"], *FEATURES["narrative"], "sentence_count", "lexicon_coverage"]
WORD = re.compile(r"[^\W\d_]+")  # Unicode alphabetic sequences, hyphens delimit
BOUNDARY = re.compile(r"[.!?]+(?=\s|$)")
ABBREV = re.compile(r"\b(?:Inc|Corp|Co|Ltd|LLC|Mr|Mrs|Ms|Dr|U\.S|No|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept?|Oct|Nov|Dec)\.$", re.I)
MONTHS = "January February March April May June July August September October November December".split()
MONTH_ID = {name[:3].lower(): n for n, name in enumerate(MONTHS, 1)}
DATE = re.compile(
    r"\b(?:(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|"
    r"Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?\s+\d{1,2}(?:st|nd|rd|th)?"
    r"(?:\s*,?\s+\d{4})?|\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/]\d{1,2}[-/](?:\d{4}|\d{2}))\b", re.I)
CUES = {
    "date_count": DATE,
    "detail_count": re.compile(
        r"(?:[$€£]\s*\d[\d,]*(?:\.\d+)?(?:\s+(?:million|billion|thousand)\b)?|"
        r"\b\d[\d,]*(?:\.\d+)?\s*(?:%|(?:percent|million|billion|thousand|dollars?|shares?)\b))", re.I),
    "organization_count": re.compile(
        r"\b(?:(?:[A-Z][A-Za-z.'’&-]*\s+){1,5}(?:Inc|Corp|Corporation|LLC|Ltd|LLP|PLC|Incorporated)|"
        r"SEC|PCAOB|KPMG|Deloitte|PwC|Ernst (?:&|and) Young|Grant Thornton|BDO)\b"),
    "milestone_count": re.compile(
        r"\b(?:has completed|have completed|substantially complete(?:d)?|final stages?|"
        r"in the process of (?:finalizing|completing)|completed (?:its|the|our) (?:review|audit|investigation)|"
        r"pending (?:review|approval)|awaiting (?:receipt|completion|approval)|remaining work)\b", re.I),
    "boilerplate_count": re.compile(
        r"\b(?:unreasonable (?:effort or expense|efforts? (?:and|or) expenses?|expenses?|efforts?)|"
        r"undue (?:effort or expense|expense)|additional time|more time|as soon as (?:reasonably )?"
        r"(?:practicable|possible)|prescribed (?:time|period)|without undue hardship)\b", re.I),
}
# Only local, bounded filing predicates. Keep denials and caveats visible.
PREDICATE = re.compile(
    r"\b(?:(?:expects?|expected|anticipates?|anticipated|plans?|intends?|believes?|undertakes?|commits?|"
    r"will|shall|hopes?|aims?|projects?)\b[^;!?]{0,105}?\b(?:file|filed|filing|submit|submission)|"
    r"(?:file|filing|submission)\b[^;!?]{0,60}?\b(?:is|are) (?:expected|anticipated|planned))\b", re.I)
NEGATION = re.compile(r"\b(?:not|cannot|unable|unlikely|no longer|no assurance|no expectation|won['’]t|"
                      r"can['’]t|doesn['’]t|don['’]t|isn['’]t)\b", re.I)
CONDITION = re.compile(r"\b(?:if|unless|provided (?:that|the)|subject to|assuming|contingent (?:on|upon)|"
                       r"depending on|conditional (?:on|upon)|upon completion|no assurance)\b", re.I)
RELATIVE = re.compile(
    r"\b(?:within (?:the )?(?:next )?(?:\d{1,3}|fifteen(?:th)?|extended|extension|prescribed|grace)"
    r"(?:\s*\(\d+\))?(?:[ -](?:calendar|business))?(?:[ -]days?)?(?: (?:extension|period))?|"
    r"(?:15|fifteen)[ -](?:calendar[ -])?day (?:extension|period)|by the end of (?:the )?(?:week|month))\b", re.I)
BY = re.compile(r"\b(?:by|on|before|on or before|no later than|not later than|on or prior to)\s*$", re.I)
OTHER_REPORT = re.compile(r"\b(?:10[ -]?Q|8[ -]?K|quarterly report|proxy statement|NT 10-K)\b", re.I)


class VisibleText(HTMLParser):
    """Remove markup without adding spaces inside inline numbers or names."""
    blocks = {"br", "p", "tr", "td", "th", "div", "li", "hr", "h1", "h2", "table", "section"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.hidden += 1
        elif tag in self.blocks:
            self.parts.append(" ")

    def handle_endtag(self, tag):
        if tag in {"script", "style"}:
            self.hidden = max(0, self.hidden - 1)
        elif tag in self.blocks:
            self.parts.append(" ")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def clean(raw: str) -> str:
    parser = VisibleText()
    parser.feed(raw)
    parser.close()
    if parser.hidden:
        raise ValueError("unclosed hidden markup")
    text = unicodedata.normalize("NFC", "".join(parser.parts))
    text = re.sub(r"[\u00ad\u200b\ufeff]", "", text)
    text = re.sub(r"[\x00-\x1f\x7f-\x9f]", " ", text)
    return " ".join(text.split())


def load_lm(path: Path) -> dict[str, tuple]:
    """Presence in current snapshot only. Nonpositive codes are excluded."""
    terms = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            term = row["Word"].upper()
            if not term or term in terms:
                raise ValueError("Invalid or duplicate dictionary entry")
            terms[term] = tuple(share for share, field in SHARES.items() if int(row[field]) > 0)
    if not terms:
        raise ValueError("Empty LM dictionary")
    return terms


def date_candidate(text: str) -> date | None:
    """Require four-digit years. US numeric month/day order is provisional."""
    nums = [int(n) for n in re.findall(r"\d+", text)]
    try:
        if text[0].isalpha():
            if len(nums) == 2 and nums[-1] >= 1000:
                return date(nums[1], MONTH_ID[text[:3].lower()], nums[0])
        elif len(nums) == 3:
            if nums[0] >= 1000:
                return date(*nums)
            if nums[-1] >= 1000:
                return date(nums[-1], nums[0], nums[1])
    except (KeyError, ValueError):
        return None
    return None


def sentences(text: str):
    start = 0
    for boundary in BOUNDARY.finditer(text):
        stop = boundary.end()
        chunk = text[start:stop]
        if stop < len(text) and ABBREV.search(chunk):
            continue
        if WORD.search(chunk):
            yield start, chunk
        start = stop + 1
    if WORD.search(text[start:]):
        yield start, text[start:]


def filing_candidates(text: str, sentence_spans, notice: date | None, record):
    """A sentence is the context unit. Dates need a filing predicate AND target-date syntax."""
    target_dates, flags, conflicts = set(), set(), set()
    for start, sentence in sentence_spans:
        pred = PREDICATE.search(sentence)
        if not pred:
            continue
        add = {"filing_expectation"}
        scope = sentence[max(0, pred.start() - 32):]
        if NEGATION.search(re.sub(r"\bnot later than\b", "by", scope, flags=re.I)):
            add.add("filing_negation")
            conflicts.add("negated")
        if CONDITION.search(sentence):
            add.add("filing_conditional")
            conflicts.add("conditional")
        if RELATIVE.search(sentence[pred.start():]):
            add.add("filing_relative")
        if OTHER_REPORT.search(sentence):
            conflicts.add("other_report")
        for match in DATE.finditer(sentence, pred.end()):
            between = sentence[pred.end():match.start()]
            if len(between) > 240 or not BY.search(between):
                continue
            add.add("filing_dated")
            record("filing_target_literal", start + match.start(), start + match.end())
            candidate = date_candidate(match.group())
            if candidate is None:
                conflicts.add("incomplete_or_invalid")
            else:
                target_dates.add(candidate)
        a = start + len(sentence) - len(sentence.lstrip())
        for label in sorted(add):
            record(label, a, start + len(sentence))
        flags.update(add)
    if len(target_dates) > 1:
        conflicts.add("multiple_targets")
    if target_dates and notice is None:
        conflicts.add("unknown_notice")
    if notice and any(day < notice for day in target_dates):
        conflicts.add("past_date")
    result = {label: int(label in flags) for label in FILING}
    result["candidate_filing_date"] = None
    if conflicts:
        status = "|".join(sorted(conflicts))
    elif target_dates:
        status = "unverified_date"
        result["candidate_filing_date"] = min(target_dates).isoformat()
    elif "filing_relative" in flags:
        status = "relative_only"
    elif flags:
        status = "no_date_link"
    else:
        status = "no_predicate_match"
    result["candidate_date_status"] = status
    return result


def extract(raw: str, notice: date | None, terms: dict[str, tuple]):
    """Return a complete feature row plus cleaned-text evidence using half-open spans."""
    empty = dict.fromkeys(METRICS)
    empty.update(narrative_clean="", narrative_sha256=None, candidate_filing_date=None,
                 candidate_date_status="unknown")
    if not raw.strip():
        return dict(empty, narrative_status="missing"), []
    try:
        text = clean(raw)
    except (ValueError, AssertionError):
        return dict(empty, narrative_status="parse_failure"), []
    empty["narrative_clean"] = text
    if text:
        empty["narrative_sha256"] = hashlib.sha256(text.encode("utf8")).hexdigest()
    words = list(WORD.finditer(text))
    if not words:
        return dict(empty, narrative_status="no_words"), []
    if re.fullmatch(r"(?:N/?A|none|not applicable|not available|unknown|see (?:attached|exhibit|attachment).*)[. ]*", text, re.I):
        return dict(empty, narrative_status="placeholder"), []

    spans = []

    def record(label, start, end):
        spans.append((label, start, end, text[start:end]))

    row = dict(empty, narrative_status="ok")
    counts = Counter()
    for token in words:
        term = token.group().upper()
        if term in terms:
            counts["lexicon_coverage"] += 1
            for label in terms[term]:
                counts[label] += 1
                record(label, *token.span())
        if len(token.group()) >= 7:
            counts["long_word_share"] += 1
    n = len(words)
    for name in [*SHARES, "lexicon_coverage", "long_word_share"]:
        row[name] = counts[name] / n
    segments = list(sentences(text))
    row.update(word_count=n, sentence_count=len(segments), words_per_sentence=n / len(segments))
    for label, pattern in {**REASONS, **CUES}.items():
        hits = list(pattern.finditer(text))
        for match in hits:
            record(label, *match.span())
        row[label] = int(bool(hits)) if label in REASONS else len(hits)
    row.update(filing_candidates(text, segments, notice, record))
    return row, spans
