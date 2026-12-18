"""Paired cluster inference and diagnostics for the retrospective extension."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import t as student
from sklearn.metrics import precision_recall_curve, roc_curve
from statsmodels.stats.multitest import multipletests

from src.ml.benchmarks import CUTS, SEED, calibration_diagnostics, utility, verify
from src.ml.design import WHEN, Y
from src.ml.extension import CFG, COMPARISONS, GRID, META
from src.ml.scoring import bootstrap_scores, cluster_weights, evaluate, intervals
from src.utils.core import KEY, require

NAMES = [*GRID, *META]


def losses(y: np.ndarray, p: np.ndarray) -> np.ndarray:
    eps = np.finfo(float).eps
    bounded = np.clip(p, eps, 1-eps)
    return -np.where(y == 1, np.log(bounded), np.log1p(-bounded))


def cluster_test(change: np.ndarray, firms: np.ndarray) -> dict:
    """Intercept-only cluster sandwich, row-weighted estimand, G-1 reference degrees of freedom."""
    require(len(change) == len(firms) and np.isfinite(change).all(), "Unpaired losses")
    estimate = change.mean()
    scores = pd.Series(change - estimate).groupby(firms).sum().to_numpy()
    g = len(scores)
    require(g > 1 and not pd.isna(firms).any(), "Insufficient cluster support")
    se = np.linalg.norm(scores) * np.sqrt(g / (g-1)) / len(change)
    p = 2 * student.sf(abs(estimate) / se, g-1) if se > 1e-14 else np.nan
    return dict(estimate=estimate, se=se, df=g-1, p=p, n=len(change))


def evaluate_period(frame: pd.DataFrame, draws: int = CFG["bootstrap_draws"]) -> dict:
    """All models share a single ID order and bootstrap weight matrix."""
    require(frame[KEY].is_unique and frame[NAMES].notna().all().all(), "Incomplete paired evaluation")
    y, firms = frame[Y].to_numpy(), frame.gvkey.to_numpy()
    weights = cluster_weights(firms, draws, SEED)
    summary, resamples, ll = {}, {}, {}
    calibration, scenarios, curves, comparisons, delete_year = [], [], [], [], []
    for name in NAMES:
        p = frame[name].to_numpy()
        metrics = evaluate(y, p)
        verify(y, p, metrics)
        diagnostics, bins = calibration_diagnostics(y, p)
        calibration.append(bins.assign(model=name))
        ll[name] = losses(y, p)
        require(abs(metrics["log_loss"] - ll[name].mean()) < 1e-10, "Failed log loss check")
        summary[name] = dict(**metrics, **diagnostics, firms=frame.gvkey.nunique())
        resamples[name] = bootstrap_scores(y, p, weights)
        scenarios.extend(dict(model=name, **utility(y, p, cut, weights)) for cut in CUTS)
        x, z, _ = roc_curve(y, p, drop_intermediate=False)
        prec, rec, _ = precision_recall_curve(y, p)
        for label, left, top in [("roc", x, z), ("pr", rec, prec)]:
            curves.append(pd.DataFrame(dict(model=name, curve=label, x=left, y=top)))
    levels, paired = intervals(resamples, summary, COMPARISONS)
    for name, base in COMPARISONS:
        difference = ll[name] - ll[base]
        comparisons.append(dict(model=name, reference=base, **cluster_test(difference, firms)))
        years = frame[WHEN].dt.year.to_numpy()
        for year in np.unique(years):
            retain = years != year
            if retain.any():
                delete_year.append(dict(model=name, reference=base, omitted_year=year,
                    n=int(retain.sum()), delta_loss=difference[retain].mean()))
    return dict(metrics=pd.DataFrame(summary).T.rename_axis("model").reset_index(),
                calibration=pd.concat(calibration), utility=pd.DataFrame(scenarios), curves=pd.concat(curves),
                intervals=levels, paired=paired, tests=pd.DataFrame(comparisons),
                calendar=pd.DataFrame(delete_year))


def correct(table: pd.DataFrame) -> pd.DataFrame:
    """Holm across all extension cohorts and paired log-loss contrasts."""
    out = table.copy()
    adjusted = multipletests(out.p.fillna(1.), method="holm")[1]
    out["p_holm"] = np.where(out.p.isna(), np.nan, adjusted)
    out["family_size"] = len(out)
    return out


def stratified(frame: pd.DataFrame, descriptive: pd.DataFrame, training: pd.Index) -> pd.DataFrame:
    """Retrospective descriptors are provided after predictions and never enter the model fits."""
    extra = descriptive.loc[frame[KEY]].reset_index()
    require(np.array_equal(extra[KEY], frame[KEY]), "Unaligned error diagnostics")
    old = pd.to_numeric(descriptive.loc[training, "at"], errors="coerce")
    threshold = old.where(old > 0).median()
    size = pd.to_numeric(extra["at"], errors="coerce")
    delay = pd.to_numeric(extra["provided_delay"], errors="raise")
    years = frame[WHEN].dt.year
    groups = dict(year=years, stress=years.isin([2020, 2021]), unseen=frame.unseen,
        novel=frame.novel, industry=extra.ff12.replace("", "missing"),
        repeat=extra.repeat_filer, above_30=delay > 30, above_90=delay > 90,
        size_proxy=np.select([size > threshold, size > 0], ["upper", "lower"], default="missing"))
    rows = []
    for kind, categories in groups.items():
        for label, offsets in pd.Series(np.asarray(categories)).groupby(np.asarray(categories)).indices.items():
            cases = frame.iloc[offsets]
            y = cases[Y].to_numpy()
            for model in NAMES:
                p = cases[model].to_numpy()
                positive = p >= .5
                rows.append(dict(group=kind, level=label, model=model, n=len(p), firms=cases.gvkey.nunique(),
                    prevalence=y.mean(), mean_probability=p.mean(), brier=np.square(y-p).mean(),
                    log_loss=losses(y, p).mean(), fp=int((positive & (y == 0)).sum()),
                    fn=int((~positive & (y == 1)).sum()), tp=int((positive & (y == 1)).sum()),
                    tn=int((~positive & (y == 0)).sum()),
                    roc_auc=roc_auc_score_safe(y, p)))
    return pd.DataFrame(rows)


def roc_auc_score_safe(y: np.ndarray, p: np.ndarray) -> float:
    """Do not report a rank statistic for single-class or very small slices."""
    from sklearn.metrics import roc_auc_score
    return roc_auc_score(y, p) if len(y) >= 20 and np.unique(y).size == 2 else np.nan
