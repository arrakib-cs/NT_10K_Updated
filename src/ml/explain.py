"""Diagnostics for one prespecified model from each tree family."""
from collections import defaultdict
import numpy as np
import pandas as pd
from scipy.special import expit
from sklearn.metrics import roc_auc_score
from xgboost import DMatrix

from src.ml.design import WHEN, Y
from src.utils.core import KEY, require, save


def trajectory_permutations(events, repeats, seed):
    """Exchange whole firm histories only between identical notice-year profiles."""
    rng = np.random.default_rng(seed)
    years = events[WHEN].dt.year.to_numpy()
    blocks = defaultdict(list)
    for idx in events.groupby("gvkey").indices.values():
        blocks[tuple(years[idx])].append(idx)
    groups = [np.stack(idx) for idx in blocks.values() if len(idx) > 1]
    indices = np.tile(np.arange(len(events)), (repeats, 1))
    for row in indices:
        for group in groups:
            row[group] = rng.permutation(group, axis=0)
    return indices, sum(group.size for group in groups)


def explain(models, test, features, repeats, seed, dest):
    predictors = test[features]
    forest = models["Forest_HSN"]
    gini = forest[-1].feature_importances_
    require(np.isfinite(gini).all() and (gini >= 0).all(), "Invalid forest impurity importance")
    original = forest[:-1].transform(predictors)
    y = test[Y].to_numpy()
    base_auc = roc_auc_score(y, forest[-1].predict_proba(original)[:, 1])
    indices, exchangeable = trajectory_permutations(test, repeats, seed)
    require(exchangeable > 0, "No exchangeable trajectories")
    array = np.tile(original, (repeats, 1))
    permutation = {}
    for j, feature in enumerate(features):
        array[:, j] = original[indices.ravel(), j]
        prob = forest[-1].predict_proba(array)[:, 1].reshape(repeats, -1)
        permutation[feature] = [base_auc - roc_auc_score(y, p) for p in prob]
        array[:, j] = np.tile(original[:, j], repeats)
    deltas = pd.DataFrame(permutation)
    save(deltas, dest / "forest_permutations.csv")
    save(pd.DataFrame(dict(feature=features, gini=gini, permutation_auc_drop=deltas.mean().values,
                           permutation_sd=deltas.std().values, exchangeable_rows=exchangeable)),
         dest / "forest_importance.csv")

    xgb = models["XGB_HSN"]
    matrix = DMatrix(xgb[:-1].transform(predictors), nthread=1)
    shap = xgb[-1].get_booster().predict(matrix, pred_contribs=True)
    error = abs(expit(shap.sum(axis=1)) - xgb.predict_proba(predictors)[:, 1]).max()
    require(error < 1e-5, "TreeSHAP additivity failed")
    local = pd.DataFrame(shap, columns=[*features, "base_margin"])
    local.insert(0, KEY, test[KEY].values)
    save(local, dest / "xgb_shap_local_log_odds.csv")
    save(pd.DataFrame(dict(feature=features, mean_abs_shap=np.abs(shap[:, :-1]).mean(axis=0),
                           mean_shap=shap[:, :-1].mean(axis=0))),
         dest / "xgb_shap_summary_log_odds.csv")
    return dict(max_shap_probability_error=float(error), exchangeable_rows=exchangeable)
