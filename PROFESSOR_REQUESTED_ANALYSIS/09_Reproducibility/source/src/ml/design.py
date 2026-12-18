"""Fixed-origin proxy experiments. No archived ML variables enter this module."""
from __future__ import annotations

import json
import warnings
import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from src.utils.core import KEY, require

Y = "provisional_over_15"
WHEN = "notice_date"
MATURE = "outcome_available_date"
HISTORY = ["prior_nt_count", "prior_observed_count", "prior_mean_delay", "prior_last_delay",
           "history_days", "repeat_filer"]
STRUCTURED = ["filing_expectation", "filing_negation", "filing_conditional",
              "filing_dated", "filing_relative", "reason_accounting", "reason_audit",
              "reason_control", "reason_operational", "reason_external", "reason_legal",
              "reason_transaction"]
NARRATIVE = ["word_count", "words_per_sentence", "long_word_share", "detail_count",
             "date_count", "organization_count", "milestone_count", "boilerplate_count"]


def feature_sets(nlp, config):
    # Fail closed if this contract changes. Exclude lexicon scores without a historical vintage.
    require(set(nlp["structured"]) == set(STRUCTURED), "Unreviewed structured feature set")
    require({x for x in nlp["narrative"] if not x.startswith("lm_")} == set(NARRATIVE),
            "Unreviewed narrative feature set")
    filing = [x for x in STRUCTURED if x.startswith("filing_")]
    style = config["matched_style"]
    require(set(style) <= set(NARRATIVE) and len(style) == len(set(style)) == len(filing),
            "Mismatch in equal-size diagnostic")
    text = HISTORY + ["text_unavailable"]
    return dict(H=HISTORY, HS=text + STRUCTURED, HSN=text + STRUCTURED + NARRATIVE,
                HF=text + filing, HT=text + style)


def read_eligible(path):
    cols = [KEY, WHEN, MATURE, Y, "FORM_FKEY", "gvkey", "eligible_prediction",
            *HISTORY, *STRUCTURED, *NARRATIVE]
    data = pd.read_csv(path, usecols=cols, dtype=str, keep_default_na=False)
    require(data.FORM_FKEY.str.strip().str.upper().eq("NT 10-K").all(), "Unexpected notice type")
    require(data[KEY].is_unique and data[KEY].ne("").all(), "Invalid record key")
    allowed = {"1": 1, "0": 0, "True": 1, "False": 0, "0.0": 0, "1.0": 1}
    keep = data.eligible_prediction.map(allowed)
    require(keep.notna().all(), "Ambiguous prediction eligibility")
    df = data.loc[keep.eq(1)].copy()
    df.gvkey = df.gvkey.str.strip()
    require(df.gvkey.ne("").all(), "Missing firm in prediction sample")
    for col in [WHEN, MATURE]:
        df[col] = pd.to_datetime(df[col], format="%Y-%m-%d", errors="raise")
    require(df[WHEN].lt(df[MATURE]).all(), "Outcome must be strictly later than the notice")
    for col in [*HISTORY, *STRUCTURED, *NARRATIVE, Y]:
        values = df[col].replace({"True": "1", "False": "0", "": np.nan})
        df[col] = pd.to_numeric(values, errors="raise").astype(float)
        require(not np.isinf(df[col]).any(), f"Infinite value in {col}")
    require(df[Y].isin([0, 1]).all(), "Invalid prediction outcome")
    df[Y] = df[Y].astype(int)
    df["text_unavailable"] = df[STRUCTURED + NARRATIVE].isna().all(axis=1).astype(int)
    return df.sort_values([WHEN, KEY]).reset_index(drop=True)


def partition(df, start_year, stop_year=None, mature_before=None):
    """Training uses outcomes known before origin. Validation labels must predate tuning."""
    start = pd.Timestamp(year=start_year, month=1, day=1)
    role = pd.Series("outside_window", index=df.index)
    previous = df[WHEN].lt(start)
    role[previous] = "pending_at_origin"
    role[previous & df[MATURE].lt(start)] = "train"
    future = ~previous
    if stop_year is not None:
        future &= df[WHEN].lt(pd.Timestamp(stop_year, 1, 1))
    if mature_before is not None:
        role[future] = "pending_at_selection"
        future &= df[MATURE].lt(pd.Timestamp(mature_before, 1, 1))
    role[future] = "evaluate"
    train, test = df[role.eq("train")], df[role.eq("evaluate")]
    require(train[Y].nunique() == test[Y].nunique() == 2, f"Single-class window at {start_year}")
    require(train[MATURE].max() < test[WHEN].min(), "Outcome leakage across split")
    return train, test, role


def estimator(name, params, seed):
    if name == "Prior":
        model = DummyClassifier(strategy="prior")
    elif name in {"Logit", "L1"}:
        model = LogisticRegression(penalty="l1" if name == "L1" else "l2",
            solver="liblinear", max_iter=3000, random_state=seed, **params)
    elif name == "Forest":
        model = RandomForestClassifier(n_estimators=120, min_samples_leaf=8,
            criterion="gini", random_state=seed, n_jobs=1, **params)
    elif name == "XGB":
        model = XGBClassifier(n_estimators=100, learning_rate=.05, objective="binary:logistic",
            eval_metric="logloss", tree_method="hist", n_jobs=1, random_state=seed, **params)
    else:
        raise ValueError(f"Unknown estimator {name}")
    steps = [("impute", SimpleImputer(strategy="median", keep_empty_features=True))]
    if name in {"Logit", "L1"}:
        steps.append(("scale", StandardScaler()))
    return Pipeline([*steps, ("model", model)])


def fit(train, name, params, features, seed):
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        return estimator(name, params, seed).fit(train[features], train[Y])


def select(name, grid, features, folds, seed):
    """Equal weight per validation window, first parameter on exact ties."""
    trials, losses = [], []
    for i, params in enumerate(grid):
        fold_losses = []
        for year, (train, valid) in folds.items():
            model = fit(train, name, params, features, seed)
            p = model.predict_proba(valid[features])[:, 1].astype(float)
            loss = log_loss(valid[Y], p)
            fold_losses.append(loss)
            trials.append(dict(candidate=i, params=json.dumps(params), start=year,
                n_train=len(train), n_validation=len(valid), log_loss=loss,
                roc_auc=roc_auc_score(valid[Y], p)))
        losses.append(np.mean(fold_losses))
    pick = int(np.argmin(losses))
    for trial in trials:
        trial.update(selected=trial["candidate"] == pick,
                     mean_validation_loss=losses[trial["candidate"]])
    return grid[pick], trials
