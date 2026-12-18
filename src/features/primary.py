"""Candidate primary three-part index. Never used to define outcomes or infer honesty."""
from __future__ import annotations

from collections import Counter
from datetime import date
import json
from itertools import groupby
from pathlib import Path

import numpy as np
import pandas as pd

from src.utils.core import AUDIT, EVENTS, KEY, ROOT, checked_join, digest, require, save, strings

RAW = ["C_raw", "T_raw", "I_raw"]
PARTS = ["C", "T", "I"]
SETS = {"M0": "", "M1": "CTI", "M2": "CI", "M3": "TI", "M4": "CT", "M5": "C", "M6": "T", "M7": "I"}
WINDOWS = ["1", "3", "5", "all", "decay"]
TEXT = ["causal_topic", "accountability", "outstanding_work", "remediation_action", "progress",
        "hedged_plan", "categorical_plan", "no_assurance", "plan_with_rule_language",
        "withdrawal", "qualification", "revision", "severe_issue", "reference", "detail_anchor",
        "date_undertaking_screen", "previous_jaccard", "cross_firm_share"]


def anniversary(now, years):
    try:
        return now.replace(year=now.year-years)
    except ValueError:  # Leap day in the forecast year
        return date(now.year-years, 2, 28)


def history(frame: pd.DataFrame) -> pd.DataFrame:
    """Within-notice histories. Duplicate and outcome visibility are evaluated as of each origin."""
    fields = [KEY, "FORM_FKEY", "gvkey", "notice_date", "report_period", "provided_actual_date",
              "outcome_available_date", "provisional_over_15", "provided_delay"]
    require(frame[KEY].is_unique and frame.FORM_FKEY.str.strip().str.upper().eq("NT 10-K").all(),
            "Annual notice keys required")
    ordered = frame[fields].sort_values(["gvkey", "notice_date", KEY])
    out = []
    for firm, rows in groupby(ordered.itertuples(index=False), key=lambda r: r.gvkey):
        past = []
        for stamp, batch in groupby(rows, key=lambda r: r.notice_date):
            batch = list(batch)
            now = date.fromisoformat(stamp) if stamp else None
            for row in batch:
                valid = bool(firm and firm.strip() and stamp and row.report_period and row.report_period <= stamp)
                visible = [r for r in past if valid and r.report_period < row.report_period]
                counts = Counter(r.report_period for r in visible)
                dates = Counter(r.provided_actual_date for r in visible if r.provided_actual_date
                                and r.provided_actual_date < stamp)
                known = []
                for r in visible:
                    if (counts[r.report_period] != 1 or not r.outcome_available_date
                            or not r.notice_date <= r.outcome_available_date < stamp
                            or r.provided_actual_date != r.outcome_available_date
                            or dates[r.provided_actual_date] != 1):
                        continue
                    if r.provisional_over_15 not in ("0", "1"):
                        continue
                    delay = float(r.provided_delay)
                    require(delay >= 0 and int(delay > 15) == int(r.provisional_over_15),
                            "Contradictory supplied prior delay")
                    known.append((date.fromisoformat(r.notice_date), 1-int(r.provisional_over_15),
                                  delay, date.fromisoformat(r.outcome_available_date)))
                rec = {KEY: row.source_record_id, "T_prior_periods": len(counts),
                       "T_ambiguous": sum(n > 1 for n in counts.values()), "T_missing": int(not known),
                       "T_invalid_origin": int(not valid), "T_no_prior": int(valid and not counts),
                       "T_unresolved_history": int(bool(counts) and not known),
                       "T_incomplete_history": int(len(known) < len(counts)),
                       "T_mean_delay": np.mean([r[2] for r in known]) if known else np.nan,
                       "T_latest_maturity": max((r[3].isoformat() for r in known), default=""),
                       "T_last_miss_days": min(((now-r[3]).days for r in known if not r[1]), default=np.nan)}
                for years in (1, 3, 5, None):
                    label = str(years or "all")
                    within = [r[1] for r in known if not years or r[0] >= anniversary(now, years)]
                    rec["T_n_"+label] = len(within)
                    rec["T_"+label] = np.mean(within) if within else np.nan
                rec["T_decay"] = np.average([r[1] for r in known],
                    weights=[2 ** (-(now-r[0]).days/1095) for r in known]) if known else np.nan
                rec["T_raw"] = rec["T_all"]
                out.append(rec)
            past.extend(r for r in batch if stamp and r.report_period and r.report_period <= stamp)
    return pd.DataFrame(out)


def language(frame):
    """Two testability checks and three disclosure coverage checks, irrespective of sentiment."""
    d = frame
    ok = d.narrative_status.eq("ok")
    def flag(name):
        v = pd.to_numeric(d[name])
        require(v.loc[ok].isin([0, 1]).all(), "Missing or invalid language cue " + name)
        return v.eq(1)
    claim = flag("filing_expectation") & ~flag("filing_negation") & ~flag("withdrawal")
    scoped = d.candidate_date_status.isin(["relative_only", "unverified_date", "no_date_link"])
    plan = claim & scoped
    horizon = plan & d.candidate_date_status.isin(["relative_only", "unverified_date"])
    status = flag("outstanding_work") | flag("remediation_action") | flag("progress")
    checks = dict(C_plan=plan, C_horizon=horizon, I_reason=flag("causal_topic"),
                  I_owner=flag("accountability"), I_status=status)
    result = pd.DataFrame({k: v.astype(float).where(ok) for k, v in checks.items()})
    result["C_raw"] = (result.C_plan + result.C_horizon) / 2
    result["I_raw"] = (result.I_reason + result.I_owner + result.I_status) / 3
    return result


def build_panel():
    source = AUDIT / "measurement/profiles.csv"
    meta = json.loads((AUDIT / "measurement/summary.json").read_text(encoding="utf8"))
    require(digest(source) == meta["table_sha256"]["profiles"]
            and digest(EVENTS) == meta["input_sha256"][EVENTS.relative_to(ROOT).as_posix()],
            "Stale measurement evidence")
    d = strings(EVENTS)
    profiles = strings(source)[[KEY, *TEXT]]
    profiles[TEXT] = profiles[TEXT].apply(pd.to_numeric)
    d = checked_join(d, profiles)
    d = checked_join(d, history(d))
    require(d.T_latest_maturity.eq("").where(d.T_missing.eq(1), d.T_latest_maturity.lt(d.notice_date)).all(),
            "History not prior")
    return pd.concat([d, language(d)], axis=1)


def fit_scores(train, test):
    """Return matching frames. Train references always use the same complete-case rows."""
    reference = train[RAW].astype(float).dropna().to_numpy()
    require(len(reference) >= 2 and np.isfinite(reference).all(), "Insufficient component support")

    def scale(values, ref):
        lo, hi = ref.min(axis=0), ref.max(axis=0)
        span = hi - lo
        return np.clip((values-lo)/np.where(span > 0, span, np.nan), 0., 1.)

    require((np.ptp(reference, axis=0) > 0).all(), "Constant training component")
    base = scale(reference, reference)
    require(np.ptp(base.mean(axis=1)) > 0, "Constant training primary score")
    mu, sd = reference.mean(axis=0), reference.std(axis=0)
    _, _, vectors = np.linalg.svd((reference-mu)/sd, full_matrices=False)
    direction = vectors[0] * (-1 if vectors[0].sum() < 0 else 1)
    rank_ref = np.sort(reference, axis=0)

    def variants(values):
        ranks = []
        for raw, ref in zip(values.T, rank_ref.T):
            mid = (np.searchsorted(ref, raw, side="left") + np.searchsorted(ref, raw, side="right")) / (2*len(ref))
            ranks.append(np.where(np.isfinite(raw), mid, np.nan))
        return {"M1_pca": ((values-mu)/sd) @ direction, "M1_rank": np.mean(ranks, axis=0),
                "M1_domain": scale(values, reference) @ np.array([.25, .5, .25])}

    sensitivity = variants(reference)
    def transform(frame):
        vals = frame[RAW].astype(float).to_numpy()
        require(not np.isinf(vals).any(), "Infinite component")
        units = scale(vals, reference)
        result = pd.DataFrame(units, columns=PARTS, index=frame.index)
        for label, subset in SETS.items():
            cols = [PARTS.index(c) for c in subset]
            if not cols:
                continue
            if len(cols) == 1:
                result[label] = units[:, cols[0]]
            else:
                result[label] = scale(units[:, cols].mean(axis=1), base[:, cols].mean(axis=1))
        result["TS_PRIMARY"] = result.M1
        for key, scores in variants(vals).items():
            result[key] = scale(scores, sensitivity[key])
        return result
    return transform(train), transform(test)

