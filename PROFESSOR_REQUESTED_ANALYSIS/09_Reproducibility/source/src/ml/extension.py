"""Chronological exploratory models. No access to reviewed labels or reserved cohorts."""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
import re
import warnings

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix, hstack
from scipy.special import logit
from sklearn.decomposition import TruncatedSVD
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss
from sklearn.preprocessing import StandardScaler

from src.ml.benchmarks import FULL, SEED
from src.ml.design import HISTORY, MATURE, STRUCTURED, WHEN, Y
from src.utils.core import KEY, ROOT, require

PLAN = ROOT / "config/extension.json"
SPEC = json.loads(PLAN.read_text(encoding="utf8"))
CFG = SPEC["exploratory"]
GRID = {name: CFG["ridge_C"] for name in (
    "Ridge_history", "Ridge_structured", "Ridge_clean", "Ridge_words",
    "Ridge_chars", "Ridge_topics", "Ridge_rolling", "Chars_only")}
GRID.update(ExtraTrees=CFG["tree_depth"], Histogram=CFG["leaves"], Unpenalized=[None])
META = ["Prior", "Stack", "Average"]
COMPARISONS = [(m, "Ridge_clean") for m in [
    "Ridge_words", "Ridge_chars", "Ridge_topics", "Ridge_rolling",
    "ExtraTrees", "Histogram", "Unpenalized", "Stack", "Average"]]
COMPARISONS += [
    ("Ridge_history", "Prior"), ("Ridge_structured", "Ridge_history"),
    ("Ridge_clean", "Ridge_structured"), ("Ridge_chars", "Chars_only"), ("Stack", "Average")]


def template(text: str) -> frozenset:
    """Unique, normalized three-word shingles. Preserve short snippets as single units."""
    tokens = re.findall(r"\w+", re.sub(r"\d+", "0", text.casefold()))
    if not tokens:
        return frozenset()
    if len(tokens) < 3:
        return frozenset([tuple(tokens)])
    return frozenset(zip(tokens, tokens[1:], tokens[2:]))


def max_similarity(past: list[frozenset], current: list[frozenset]) -> np.ndarray:
    """Exact maximum set Jaccard. Unknown shingles still count in the denominator."""
    vocab = {}
    def matrix(rows, fit):
        ptr, indices = [0], []
        for shingles in rows:
            if fit:
                indices.extend(vocab.setdefault(k, len(vocab)) for k in shingles)
            else:
                indices.extend(vocab[k] for k in shingles if k in vocab)
            ptr.append(len(indices))
        return csr_matrix((np.ones(len(indices), dtype=np.int32), indices, ptr),
                          shape=(len(rows), len(vocab)))

    a = matrix(past, True)
    b = matrix(current, False)
    size = np.array([len(v) for v in past])
    maxima = np.zeros(len(current))
    for start in range(0, len(current), 128):
        counts = (b[start:start+128] @ a.T).tocoo()
        row = start + counts.row
        total = np.array([len(v) for v in current])[row] + size[counts.col] - counts.data
        np.maximum.at(maxima, row, counts.data / total)
    return maxima


def deadline(year: int) -> pd.Timestamp:
    return pd.Timestamp(year, 1, 1) - pd.Timedelta(days=CFG["embargo_days"])


def window(frame: pd.DataFrame, start: int, end: int) -> tuple:
    """Fit on embargoed histories. Compare each evaluation narrative to all earlier eligible texts."""
    require(start < end <= 2025 and frame[WHEN].dt.year.between(2000, 2024).all(),
            "Reserved cohort access prohibited")
    require(frame[KEY].is_unique and (frame[MATURE] > frame[WHEN]).all(), "Identity or date conflict")
    past = frame[WHEN] < pd.Timestamp(start, 1, 1)
    future = ~past & (frame[WHEN] < pd.Timestamp(end, 1, 1))
    fit = past & (frame[MATURE] < deadline(start)) & ~frame.at_boundary
    train, test = frame.loc[fit], frame.loc[future & ~frame.at_boundary].copy()
    require(train[MATURE].max() < deadline(start) < test[WHEN].min(), "Outcome embargo failed")
    test["similarity"] = max_similarity(frame.loc[past, "shingles"].tolist(), test.shingles.tolist())
    test["novel"] = test.shingles.map(bool) & (test.similarity < CFG["near_jaccard"])
    test["unseen"] = ~test.gvkey.isin(frame.loc[past, "gvkey"])
    roles = frame[[KEY, WHEN, MATURE]].copy()
    roles["origin"] = start
    roles["role"] = np.select(
        [(past | future) & frame.at_boundary, fit, past, future],
        ["boundary", "train", "pending_or_embargo", "evaluate"], default="later")
    roles["rolling_train"] = fit & (frame[WHEN] >= pd.Timestamp(start-CFG["rolling_years"], 1, 1))
    roles = roles.join(test[["novel", "similarity", "unseen"]])
    return train, test, roles


def dense_design(train: pd.DataFrame, test: pd.DataFrame) -> tuple:
    """Training-only median, 1st/99th percentile clipping on nonbinary columns, then scaling."""
    imputer = SimpleImputer(strategy="median", keep_empty_features=True)
    a, b = imputer.fit_transform(train[FULL]), imputer.transform(test[FULL])
    j = [i for i, name in enumerate(FULL) if name not in STRUCTURED + ["text_unavailable", "repeat_filer"]]
    low, high = np.quantile(a[:, j], [.01, .99], axis=0)
    for x in (a, b):
        x[:, j] = np.log1p(np.clip(x[:, j], low, high))
    scaler = StandardScaler()
    return scaler.fit_transform(a), scaler.transform(b)


def latent_design(train: pd.Series, test: pd.Series) -> tuple:
    """Training documents alone determine term counts, IDF, axes and projected scale."""
    def terms(kind):
        chars = kind == "char"
        enc = TfidfVectorizer(analyzer="char_wb" if chars else "word",
            ngram_range=(3, 4) if chars else (1, 2), min_df=CFG["min_df"], sublinear_tf=True,
            max_features=CFG[kind + "_terms"])
        x = enc.fit_transform(train)
        z = enc.transform(test)
        fingerprint = sha256("\n".join(enc.get_feature_names_out()).encode() + enc.idf_.tobytes())
        return x, z, fingerprint.hexdigest()

    x, z, w = terms("word")
    c, d, h = terms("char")
    svd = TruncatedSVD(n_components=min(CFG["svd_components"], x.shape[1]-1, x.shape[0]-1),
                       n_iter=5, random_state=SEED)
    u, v = svd.fit_transform(x), svd.transform(z)
    scale = StandardScaler()
    return (x, z), (c, d), (scale.fit_transform(u), scale.transform(v)), dict(
        words_sha256=w, chars_sha256=h, axes_sha256=sha256(svd.components_.tobytes()).hexdigest())


def learner(name: str, value):
    if name == "ExtraTrees":
        return ExtraTreesClassifier(n_estimators=100, min_samples_leaf=8, max_depth=value,
                                    random_state=SEED, n_jobs=1)
    if name == "Histogram":
        return HistGradientBoostingClassifier(max_leaf_nodes=value, learning_rate=.06, max_iter=80,
            min_samples_leaf=25, l2_regularization=1., early_stopping=False, random_state=SEED)
    if name == "Unpenalized":
        return LogisticRegression(penalty=None, max_iter=2000, random_state=SEED)
    require(name in GRID or name == "Stack", "Unexpected learner")
    return LogisticRegression(C=value, max_iter=2000, random_state=SEED)


@dataclass
class Fold:
    year: int
    test: pd.DataFrame
    preds: dict
    members: pd.DataFrame
    fits: list
    importance: list


def run_fold(df: pd.DataFrame, start: int, end: int, chosen: dict | None = None) -> Fold:
    """Refit each candidate only before evaluation. Retain the same forecast IDs across learners."""
    train, test, roles = window(df, start, end)
    rolling = train.loc[roles.loc[train.index, "rolling_train"]]
    x, z = dense_design(train, test)
    words, chars, topics, hashes = latent_design(train.text, test.text)
    both = lambda a, b: hstack([csr_matrix(a), b], format="csr")
    matrices = {
        "Ridge_history": (x[:, :len(HISTORY)], z[:, :len(HISTORY)]),
        "Ridge_structured": (x[:, :len(HISTORY)+1+len(STRUCTURED)], z[:, :len(HISTORY)+1+len(STRUCTURED)]),
        "Ridge_words": (both(x, words[0]), both(z, words[1])),
        "Ridge_chars": (both(x, chars[0]), both(z, chars[1])),
        "Ridge_topics": (np.column_stack((x, topics[0])), np.column_stack((z, topics[1]))),
        "Chars_only": chars, "Ridge_rolling": dense_design(rolling, test)}
    preds, fits, importance = {}, [], []
    for name, grid in GRID.items():
        a, b = matrices.get(name, (x, z))
        sample = rolling if name == "Ridge_rolling" else train
        for k in range(len(grid)) if chosen is None else [chosen[name]]:
            with warnings.catch_warnings():
                warnings.simplefilter("error", ConvergenceWarning)
                fitted = learner(name, grid[k]).fit(a, sample[Y])
            preds[name, k] = fitted.predict_proba(b)[:, 1]
            fits.append(dict(origin=start, model=name, candidate=k, train=len(sample),
                last_mature=sample[MATURE].max(), dimensions=a.shape[1], test=len(test),
                model_params=json.dumps(fitted.get_params(), sort_keys=True), **hashes))
            if name == "Ridge_clean":
                importance.extend(dict(origin=start, model=name, candidate=k, feature=feature,
                    standardized_coef=coef, abs_coef=abs(coef)) for feature, coef in zip(FULL, fitted.coef_[0]))
    preds["Prior", 0] = np.full(len(test), train[Y].mean())
    return Fold(start, test, preds, roles, fits, importance)


def comparison_mask(fold: Fold, next_origin: int) -> pd.Series:
    mask = fold.test.novel & (fold.test[MATURE] < deadline(next_origin))
    require(fold.test.loc[mask, Y].nunique() == 2, "Insufficient mature validation cases")
    return mask


def choose(folds: list[Fold], calibration: int) -> tuple:
    """Tune each base model on the same novel, mature events prior to the stacking block."""
    rows, selected = [], {}
    for name, grid in GRID.items():
        means = []
        for k in range(len(grid)):
            scores = []
            for fold in folds:
                mask = comparison_mask(fold, calibration)
                loss = log_loss(fold.test.loc[mask, Y], fold.preds[name, k][mask])
                scores.append(loss)
                rows.append(dict(model=name, candidate=k, start=fold.year, calibration=calibration,
                    evaluate=int(mask.sum()), last_mature=fold.test.loc[mask, MATURE].max(), log_loss=loss))
            means.append(np.mean(scores))
        selected[name] = int(np.argmin(means))
    for r in rows:
        r["selected"] = selected[r["model"]] == r["candidate"]
    return selected, rows


def combined(folds: list[Fold], outer: Fold, selected: dict) -> tuple:
    """Separate late development block for the meta-model. Never fit against outer labels."""
    calibration = folds[-1]
    require(calibration.year < outer.year, "Stacking must precede evaluation")
    valid = comparison_mask(calibration, outer.year)
    require(calibration.test.loc[valid, WHEN].max() < outer.test[WHEN].min(), "Overlapping notices")
    def scores(fold):
        return np.column_stack([fold.preds[name, selected[name]] for name in CFG["stack"]])
    def margins(x):
        return logit(x.clip(1e-7, 1-1e-7))
    meta = learner("Stack", 1.).fit(margins(scores(calibration)[valid]), calibration.test.loc[valid, Y])
    frame = outer.test[[KEY, "gvkey", WHEN, MATURE, Y, "novel", "unseen", "similarity"]].copy()
    frame["Prior"] = outer.preds["Prior", 0]
    for name, k in selected.items():
        frame[name] = outer.preds[name, k]
    x = scores(outer)
    frame["Stack"] = meta.predict_proba(margins(x))[:, 1]
    frame["Average"] = x.mean(axis=1)
    require(np.isfinite(frame[list(GRID)+META]).all().all(), "Invalid scores")
    return frame, dict(origin=outer.year, n=int(valid.sum()), intercept=meta.intercept_[0],
                       **dict(zip(CFG["stack"], meta.coef_[0])))
