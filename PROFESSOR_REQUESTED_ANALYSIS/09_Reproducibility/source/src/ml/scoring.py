"""Point estimates and paired firm bootstrap uncertainty for binary event predictions."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn import metrics


def evaluate(y, probability):
    y, p = np.asarray(y), np.asarray(probability, dtype=float)
    if p.shape != y.shape or not np.isfinite(p).all() or ((p < 0) | (p > 1)).any():
        raise ValueError("Invalid probability vector")
    if set(np.unique(y)) != {0, 1}:
        raise ValueError("Both outcome classes are required")
    d = p >= 0.5
    tn, fp, fn, tp = metrics.confusion_matrix(y, d, labels=[0, 1]).ravel()
    precision, recall, _ = metrics.precision_recall_curve(y, p)
    return dict(n=y.size, prevalence=y.mean(), roc_auc=metrics.roc_auc_score(y, p),
                pr_auc=metrics.auc(recall, precision),
                average_precision=metrics.average_precision_score(y, p),
                accuracy=metrics.accuracy_score(y, d),
                balanced_accuracy=metrics.balanced_accuracy_score(y, d),
                precision=metrics.precision_score(y, d, zero_division=0),
                recall=metrics.recall_score(y, d), specificity=tn / (tn + fp),
                f1=metrics.f1_score(y, d), brier=metrics.brier_score_loss(y, p),
                log_loss=metrics.log_loss(y, p), tn=tn, fp=fp, fn=fn, tp=tp)


def cluster_weights(firms, draws, seed):
    """Multiplicities preserve entire firms. The same matrix indexes all predictions."""
    firms = np.asarray(firms)
    if pd.isna(firms).any() or (firms == "").any():
        raise ValueError("Missing firm in bootstrap")
    clusters, ids = np.unique(firms, return_inverse=True)
    n = len(clusters)
    if n < 2:
        raise ValueError("Bootstrap requires multiple firms")
    counts = np.random.default_rng(seed).multinomial(n, np.full(n, 1 / n), size=draws)
    return counts[:, ids]


def bootstrap_scores(y, probability, weights):
    """Vectorized weighted rankings with ties grouped. Discard only single-class draws."""
    y, p = np.asarray(y, float), np.asarray(probability, float)
    order = np.argsort(-p)
    starts = np.r_[0, 1 + np.flatnonzero(np.diff(p[order]))]
    w = np.asarray(weights[:, order], float)
    pos = np.add.reduceat(w * y[order], starts, axis=1)
    neg = np.add.reduceat(w * (1 - y[order]), starts, axis=1)
    tp, fp = pos.cumsum(axis=1), neg.cumsum(axis=1)
    n1, n0 = tp[:, -1], fp[:, -1]
    valid = (n1 > 0) & (n0 > 0)
    total = n1 + n0
    # Only occupied thresholds enter the trapezoidal PR integral.
    with np.errstate(divide="ignore", invalid="ignore"):
        precision = np.divide(tp, tp + fp, out=np.ones_like(tp), where=(tp + fp > 0))
        previous = np.column_stack([np.ones(len(w)), precision[:, :-1]])
        drecall = pos / n1[:, None]
        roc = ((tp - pos / 2) * neg).sum(axis=1) / (n1 * n0)
        pr = (drecall * (precision + previous) / 2).sum(axis=1)
        ap = (drecall * precision).sum(axis=1)
        tp5, fp5 = weights @ (y * (p >= .5)), weights @ ((1 - y) * (p >= .5))
        clipped = p.clip(np.finfo(float).eps, 1 - np.finfo(float).eps)
        values = dict(
            prevalence=n1 / total, roc_auc=roc, pr_auc=pr, average_precision=ap,
            accuracy=(tp5 + n0 - fp5) / total,
            balanced_accuracy=(tp5 / n1 + 1 - fp5 / n0) / 2,
            precision=np.divide(tp5, tp5 + fp5, out=np.zeros_like(tp5), where=tp5 + fp5 > 0),
            recall=tp5 / n1, specificity=1 - fp5 / n0, f1=2 * tp5 / (tp5 + fp5 + n1),
            brier=(weights @ ((p - y) ** 2)) / total,
            log_loss=-(weights @ (y * np.log(clipped) + (1 - y) * np.log1p(-clipped))) / total,
        )
    if not valid.any():
        raise ValueError("No bootstrap draws with both classes")
    return pd.DataFrame(values).loc[valid]


def intervals(scores, estimates, comparisons):
    """Pointwise percentile intervals, returning both absolute and paired differences."""
    def rows(model, base=None):
        draws = scores[model]
        if base is not None:
            if not draws.index.equals(scores[base].index):
                raise ValueError("Unpaired bootstrap indices")
            draws = draws - scores[base]
        q = draws.quantile([.025, .975])
        for key in draws:
            if base is not None and key == "prevalence":
                continue
            delta = estimates[model][key] - (estimates[base][key] if base else 0.)
            yield dict(model=model, reference=base or "", metric=key, estimate=delta,
                       low=q.at[.025, key], high=q.at[.975, key], valid_draws=len(draws))

    levels = [r for name in scores for r in rows(name)]
    changes = [r for model, base in comparisons for r in rows(model, base)]
    return pd.DataFrame(levels), pd.DataFrame(changes)
