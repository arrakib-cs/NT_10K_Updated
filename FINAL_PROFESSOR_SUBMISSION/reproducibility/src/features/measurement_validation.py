"""Independent validation planning and design-weighted audit of attested labels."""
from __future__ import annotations

from collections import defaultdict
import math

import numpy as np
import pandas as pd
from scipy.stats import binom, norm

from src.features.annotations import LABELS
from src.features.narrative import FEATURES, REASONS
from src.features.pilot import read_sheet
from src.utils.core import ROOT, digest, require


def planning(sample: int, components: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Assumption grid for relevant independent denominators, never estimated label prevalence."""
    sizes, power = [], []
    for half in [.10, .05]:
        n = math.ceil(norm.ppf(.975)**2 * .25 / half**2)
        for rate in [.05, .10, .25, .50, 1.]:
            for design_effect in [1., 1.5]:
                total = math.ceil(n * design_effect / (.9 * rate))
                sizes.append(dict(half_width=half, independent_denominator=n, denominator_share=rate,
                                  usable_fraction=.90, design_effect=design_effect, target=total,
                                  within_proposal=total <= sample, within_components=total <= components))
    n = np.arange(1, 3001)
    for p0, p1 in [(.7, .8), (.8, .9), (.8, .85), (.9, .95)]:
        for alpha in [.05, .05 / len(LABELS)]:
            cutoff = binom.isf(alpha, n, p0).astype(int) + 1
            achieved = binom.sf(cutoff - 1, n, p1)
            i = int(np.flatnonzero(achieved >= .8)[0])
            power.append(dict(p0=p0, p1=p1, alpha=alpha, independent_denominator=int(n[i]),
                              critical_successes=int(cutoff[i]), attained_size=float(binom.sf(cutoff[i]-1,n[i],p0)),
                              attained_power=float(achieved[i])))
    return pd.DataFrame(sizes), pd.DataFrame(power)


def design(d: pd.DataFrame, calibration: pd.DataFrame, seed: int, target: int = 385):
    """Propose a probability draw independently of observed outcomes. Never release a packet here."""
    require(d.blind_id.is_unique and set(d.partition) == {"pilot", "validation"} and
            d.groupby("group").partition.nunique().max() == 1, "Invalid calibration split")
    f = d.copy()
    f["era"] = (f.notice_date.str[:4].astype(int) // 5 * 5).astype(str)
    f["screen"] = np.select([f.narrative_status.ne("ok"), f.filing_negation.eq("1") | f.filing_conditional.eq("1"),
                             f.filing_dated.eq("1"), f.filing_relative.eq("1"), f.filing_expectation.eq("1")],
                            ["unusable", "qualification", "date", "interval", "expectation"], default="no_predicate")
    f["priority"] = f.screen.map({k:i for i,k in enumerate(
        ["unusable", "qualification", "date", "interval", "expectation", "no_predicate"])})
    f["length"] = pd.cut(pd.to_numeric(f.word_count), [0, 36, 96, np.inf],
                         labels=["short", "medium", "long"]).astype("string").fillna("missing")
    f["size"] = pd.cut(pd.to_numeric(f.pit_log_assets), [-np.inf, np.log(1e8), np.log(1e9), np.inf],
                       labels=["to_100m", "to_1bn", "above_1bn"]).astype("string").fillna("unverified")
    f["generic"] = f.boilerplate_count.ne("0").where(f.narrative_status.eq("ok")).astype("string").fillna("unknown")
    f["cue_fraction"] = f[["causal_topic", "detail_anchor", "progress", "reference"]].mean(axis=1, skipna=False)
    pool = f.loc[f.partition.eq("validation")].sort_values("blind_id").copy()
    require(set(calibration.blind_id) <= set(f.loc[f.partition.eq("pilot"), "blind_id"]), "Calibration contamination")
    # Assign component strata deterministically using the highest priority screen and its earliest era.
    leader = pool.sort_values(["priority","era","blind_id"]).drop_duplicates("group").set_index("group")
    leader["stratum"] = leader.era + "_" + leader.screen
    counts = leader.stratum.value_counts().sort_index()
    target = min(target, len(leader))
    allocations = counts.clip(upper=2)
    require(allocations.sum() <= target, "Insufficient budget for strata")
    # Square-root allocation for rare strata, exact total, deterministic tie resolution.
    while allocations.sum() < target:
        k = (np.sqrt(counts) / (allocations + 1)).where(allocations < counts).idxmax()
        allocations[k] += 1
    rng = np.random.default_rng(seed)
    leader["draw"] = rng.random(len(leader))
    picked = leader.sort_values("draw").groupby("stratum").cumcount()
    groups = leader.loc[picked.reindex(leader.index).lt(leader.stratum.map(allocations))].index
    pool["draw"] = rng.random(len(pool))
    selected = pool.loc[pool.group.isin(groups)].sort_values("draw").drop_duplicates("group")
    selected = selected[["blind_id", "group"]].copy()
    selected["stratum"] = selected.group.map(leader.stratum)
    selected["component_size"] = selected.group.map(pool.group.value_counts())
    selected["pi"] = selected.stratum.map(allocations / counts) / selected.component_size
    selected["weight"] = 1 / selected.pi
    require(len(selected) == target and selected.group.is_unique and selected.pi.between(0, 1, inclusive="right").all(),
            "Invalid probability draw")
    overview = pd.DataFrame(dict(components=counts, proposed=allocations, component_pi=allocations/counts))
    overview = overview.rename_axis("stratum").reset_index()
    f["proposed"] = f.blind_id.isin(selected.blind_id)
    f["calibration"] = f.blind_id.isin(calibration.blind_id)
    f["reserved"] = f.partition.eq("validation")
    tables = []
    for dimension in ["era", "ff12", "size", "length", "screen", "repeat_filer", "generic", *REASONS]:
        for key, rows in f.groupby(dimension, dropna=False):
            tables.append(dict(dimension=dimension, stratum=key or "unknown", source=len(rows),
                               pilot=int(rows.calibration.sum()), reserved=int(rows.reserved.sum()),
                               proposal=int(rows.proposed.sum()), usable=int(rows.cue_fraction.count()),
                               mean_cue_fraction=rows.cue_fraction.mean()))
    return selected, overview, pd.DataFrame(tables)


def metrics(x: np.ndarray, y: np.ndarray, weights: np.ndarray) -> dict:
    """Weighted binary agreement. Row zero is the point fit and subsequent rows are paired replicates."""
    require(x.shape == y.shape == (weights.shape[1],) and np.isfinite(weights).all() and
            (weights >= 0).all() and np.isin(x, ["0","1","U"]).all() and np.isin(y, ["0","1","U"]).all(),
            "Invalid weighted label array")
    def divide(a, b):
        return np.divide(a, b, out=np.full(a.shape, np.nan), where=b > 0)
    results = {}
    t, p, m, f = [weights @ ((x == i) & (y == j)).astype(float)
                  for i, j in [("1","1"),("1","0"),("0","1"),("0","0")]]
    n = t + p + m + f
    obs = divide(t + f, n)
    chance = divide((t+p)*(t+m)+(m+f)*(p+f), n*n)
    scores = dict(agreement=obs, kappa=divide(obs-chance, 1-chance), precision=divide(t,t+p),
                  recall=divide(t,t+m), f1=divide(2*t,2*t+p+m), assessable=divide(n,weights.sum(axis=1)))
    for name, vals in scores.items():
        draws = vals[1:][np.isfinite(vals[1:])]
        results[name] = vals[0]
        results[name + "_valid_draws"] = len(draws)
        if len(draws) >= .95 * (len(vals) - 1) and len(draws) and len(np.unique(draws)) > 1:
            results[name + "_lo"], results[name + "_hi"] = np.quantile(draws, [.025,.975])
    return results


def evaluation(data: pd.DataFrame, proposed: pd.DataFrame, pilot: dict, spans: pd.DataFrame, seed: int):
    """Stratified WR uncertainty only for the matching probability draw and released labels."""
    empty = (pd.DataFrame(columns=["comparison","label","n","status"]), pd.DataFrame(columns=["blind_id","label","error"]))
    if not pilot["validated_n"]:
        return empty
    folder = ROOT / "data/external/validated/annotations/validation"
    ref = data.loc[data.blind_id.isin(proposed.blind_id)].set_index("blind_id").loc[proposed.blind_id]
    import json
    plan = json.loads((folder / "plan.json").read_text(encoding="utf-8-sig"))
    if set(plan["blind_ids"]) != set(proposed.blind_id):
        return empty
    sheets = []
    for name in ["coder_a", "coder_b", "adjudicated"]:
        path = folder / f"{name}.csv"
        require(digest(path) == pilot["input_hashes"][path.relative_to(ROOT).as_posix()], "Changed human inputs")
        sheets.append(read_sheet(path, ref.reset_index()))
    n = len(proposed)
    # Resample one selected notice per independent component, preserving the stratum sample counts.
    rng = np.random.default_rng(seed)
    weights = np.ones((1000, n))
    for indices in proposed.groupby("stratum").indices.values():
        k = len(indices)
        weights[1:, indices] = rng.multinomial(k, np.full(k,1 / k), size=999)
    weights *= proposed.weight.to_numpy()
    output, errors = [], []
    for label in LABELS:
        a, b, gold = [s.xs(label,level="label").loc[ref.index] for s in sheets]
        both = a.value.eq("1") & b.value.eq("1")
        row = dict(comparison="readers",label=label,n=n, joint_positives=int(both.sum()),
                   **metrics(a.value.to_numpy(), b.value.to_numpy(), weights))
        row["exact_spans"] = int((both & a.start.eq(b.start) & a.end.eq(b.end)).sum())
        if label=="unconditional_target":
            row["exact_dates"] = int((both & a.target_date.eq(b.target_date)).sum())
        output.append(row)
        if label not in [*FEATURES["structured"], "unconditional_target"]:
            continue
        pred = (ref.candidate_filing_date.ne("").astype(int).astype(str) if label=="unconditional_target"
                else ref[label]).where(ref.narrative_status.eq("ok"), "U")
        name = label if label != "unconditional_target" else "filing_target_literal"
        options = defaultdict(list)
        for r in spans[spans.variable.eq(name)].itertuples():
            options[r.source_record_id].append((int(r.start), int(r.end)))
        iou, exact = [], 0
        for bid in ref.index:
            decision, truth = pred[bid], gold.at[bid, "value"]
            if "U" in (truth, decision) or decision != truth:
                errors.append(dict(blind_id=bid, label=label,
                                   error="abstention" if "U" in (truth,decision) else
                                   "false_positive" if decision=="1" else "false_negative"))
            elif truth=="1":
                lo,hi = int(gold.at[bid,"start"]), int(gold.at[bid,"end"])
                candidates = options[ref.at[bid,"source_record_id"]]
                iou.append(max([max(0,min(hi,j)-max(lo,i))/(max(hi,j)-min(lo,i)) for i,j in candidates] or [0]))
                if label=="unconditional_target":
                    if ref.at[bid, "candidate_filing_date"] == gold.at[bid, "target_date"]:
                        exact += 1
                    else:
                        errors.append(dict(blind_id=bid,label=label,error="wrong_date"))
        output.append(dict(comparison="rule_vs_adjudicated",label=label,n=n,joint_positives=len(iou),
                           mean_best_iou=np.mean(iou) if iou else None, exact_spans=sum(v==1 for v in iou),
                           exact_dates=exact if label=="unconditional_target" else None,
                           **metrics(pred.to_numpy(),gold.value.to_numpy(),weights)))
    return pd.DataFrame(output), pd.DataFrame(errors,columns=["blind_id","label","error"])
