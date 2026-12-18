"""Nested chronological benchmarks on previously examined proxy cohorts."""
import hashlib
import json
import warnings

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix, hstack
from scipy.special import expit, logit
from scipy.stats import rankdata
from sklearn.exceptions import ConvergenceWarning
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss
from sklearn.preprocessing import SplineTransformer, StandardScaler

from src.ml.design import HISTORY, MATURE, NARRATIVE, STRUCTURED, WHEN, Y, partition, read_eligible
from src.ml.scoring import bootstrap_scores, cluster_weights, evaluate, intervals
from src.utils.core import CONFIG, KEY, require

SEED = CONFIG["seed"]
CANDIDATES = {"Elastic": (.05, .5), "GAM": (.1, 1.), "Ridge": (.1, 1.)}
TEXT = dict(ngram_range=(1, 2), min_df=3, max_features=2500, sublinear_tf=True, lowercase=True)
CUTS = np.arange(2, 9) / 10.
FULL = HISTORY + ["text_unavailable"] + STRUCTURED + NARRATIVE
SPECS = {
    "H": HISTORY,
    "HS": FULL[:-len(NARRATIVE)],
    "HSN": FULL,
    "HSN_text": FULL,
    "text": [],
    "no_history": [c for c in FULL if c not in HISTORY],
    "no_reasons": [c for c in FULL if not c.startswith("reason_")],
    "no_filing": [c for c in FULL if not c.startswith("filing_")],
}
PLANS = [(name, spec) for name in CANDIDATES for spec in SPECS
         if name == "Ridge" or spec in ("H", "HS", "HSN")]


def data(path):
    frame = read_eligible(path)
    extra = pd.read_csv(path, dtype=str, keep_default_na=False,
                        usecols=[KEY, "narrative_clean", "narrative_status", "provisional_cutoff"])
    extra = extra.set_index(KEY, verify_integrity=True).loc[frame[KEY]].reset_index()
    require(frame[KEY].equals(extra[KEY]), "Text alignment failed")
    frame["text"] = extra.narrative_clean.where(extra.narrative_status.eq("ok"), "")
    frame["at_boundary"] = pd.to_datetime(extra.provisional_cutoff, format="%Y-%m-%d").eq(frame[WHEN])
    require(frame.loc[frame.at_boundary, Y].eq(1).all(), "Unexpected resolution at cutoff")
    require(frame[WHEN].dt.year.between(2000, 2024).all(), "Do not expose a new cohort")
    return frame


def text_matrix(train, evaluate_on):
    encoder = TfidfVectorizer(**TEXT)
    return encoder.fit_transform(train), encoder.transform(evaluate_on), encoder


def numeric_matrix(train, evaluate_on, features, additive):
    """Separate one-dimensional spline blocks, with binary indicators kept linear."""
    transformer = SimpleImputer(strategy="median", keep_empty_features=True)
    a = transformer.fit_transform(train[features])
    b = transformer.transform(evaluate_on[features])
    require((a >= 0).all() and (b >= 0).all(), "Unexpected negative log1p input")
    fixed = set(STRUCTURED + ["repeat_filer", "text_unavailable"])
    smooth = [i for i, k in enumerate(features) if k not in fixed and np.ptp(a[:, i]) > 0]
    linear = [i for i in range(len(features)) if i not in smooth]
    if not smooth:
        return a, b
    trans = (SplineTransformer(degree=3, n_knots=4, knots="uniform", extrapolation="constant",
                               include_bias=False) if additive else StandardScaler())
    x = trans.fit_transform(np.log1p(a[:, smooth]))
    z = trans.transform(np.log1p(b[:, smooth]))
    return np.column_stack((x, a[:, linear])), np.column_stack((z, b[:, linear]))


def designs(train, evaluation):
    x, z, encoder = text_matrix(train.text, evaluation.text)
    vocab = hashlib.sha256("\n".join(encoder.get_feature_names_out()).encode()).hexdigest()
    matrices = {}
    for family, spec in PLANS:
        if spec == "text":
            matrices[family, spec] = x, z
        elif spec == "HSN_text":
            a, b = matrices["Ridge", "HSN"]
            matrices[family, spec] = hstack([csr_matrix(a), x], format="csr"), hstack([csr_matrix(b), z], format="csr")
        else:
            matrices[family, spec] = numeric_matrix(train, evaluation, SPECS[spec], family == "GAM")
    return matrices, vocab


def fit_score(family, strength, x, y, z):
    settings = (dict(solver="saga", penalty="elasticnet", l1_ratio=.5) if family == "Elastic"
                else dict(solver="lbfgs", penalty="l2"))
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        model = LogisticRegression(C=strength, max_iter=4000, random_state=SEED, **settings).fit(x, y)
    return model.decision_function(z)


def periods(df, origin, stop):
    """Reserve the last pre-origin block for calibration, separate from tuning."""
    schedule = [2007, 2010, 2013, 2016, 2020]
    calibration = schedule[schedule.index(origin)-1]
    membership = df[[KEY]].copy()
    folds = {}
    for start, end in zip(schedule, schedule[1:]):
        if start >= calibration:
            break
        a, b, role = partition(df, start, end, calibration)
        membership[f"tune_{start}"] = role
        folds[start] = a, b
    a, b, membership["calibration"] = partition(df, calibration, origin, origin)
    train, test, membership["outer"] = partition(df, origin, stop, stop if origin < 2020 else None)
    require(a[MATURE].max() < b[WHEN].min() and b[MATURE].max() < test[WHEN].min(),
            "Leakage in calibration")
    return folds, (a,b), (train,test), membership


def estimate(df, origin, stop):
    folds, calibration, outer, members = periods(df, origin, stop)
    trials, registry, losses = [], [], {}
    for start, (a, b) in folds.items():
        design, vocab = designs(a, b)
        for pair, (x, z) in design.items():
            family, spec = pair
            for strength in CANDIDATES[family]:
                loss = log_loss(b[Y], expit(fit_score(family, strength, x, a[Y], z)))
                losses.setdefault((pair, strength), []).append(loss)
                trials.append(dict(model="_".join(pair), C=strength, validation=start, train=len(a),
                    evaluate=len(b), last_train_outcome=a[MATURE].max(), last_valid_outcome=b[MATURE].max(),
                    log_loss=loss, vocabulary_sha256=vocab if spec.endswith("text") else ""))
    selected = {p:min(CANDIDATES[p[0]], key=lambda c: np.mean(losses[p, c])) for p in PLANS}
    a, b = calibration
    cal_design, cal_vocab = designs(a,b)
    train, test = outer
    outer_design, vocab = designs(train,test)
    predictions = test[[KEY,"gvkey",WHEN,MATURE,Y]].copy()
    predictions["Prior_Constant"] = train[Y].mean()
    for pair, strength in selected.items():
        key = "_".join(pair)
        family, spec = pair
        x, z = cal_design[pair]
        scores = fit_score(family, strength, x, a[Y], z)
        mapping = LogisticRegression(C=1., solver="lbfgs", max_iter=2000).fit(scores[:,None], b[Y])
        x, z = outer_design[pair]
        margin = fit_score(family, strength, x, train[Y], z)
        predictions[key] = expit(margin)
        predictions[key + "_cal"] = mapping.predict_proba(margin[:,None])[:,1]
        registry.append(dict(model=key, seed=SEED, features="|".join(SPECS[spec]), C=strength,
            train=len(train), test=len(test), calibration=len(b), n_columns=x.shape[1],
            calibration_intercept=mapping.intercept_[0], calibration_slope=mapping.coef_[0,0],
            calibration_vocab=cal_vocab if spec.endswith("text") else "",
            final_vocab=vocab if spec.endswith("text") else "",
            last_train_outcome=train[MATURE].max(), first_evaluation=test[WHEN].min()))
    members["unseen_firm"] = members.outer.eq("evaluate") & ~df.gvkey.isin(train.gvkey)
    members["novel_text"] = members.outer.eq("evaluate") & df.text.ne("") & ~df.text.isin(train.text)
    return predictions, pd.DataFrame(registry), pd.DataFrame(trials), members


def aligned_forecasts(frame, previous):
    """Join only previously calculated probabilities, preserving common event order."""
    ids = [KEY, "gvkey", WHEN, MATURE, Y]
    require(frame[KEY].is_unique and set(frame[KEY]) == set(previous[KEY]), "Mismatched forecast IDs")
    old = previous.set_index(KEY, verify_integrity=True).loc[frame[KEY]].reset_index()
    for key in ids[1:]:
        require(np.array_equal(old[key], frame[key]), f"Misaligned {key}")
    require(np.allclose(frame.Prior_Constant, old.Prior_Constant, atol=1e-12, rtol=0), "Prior drift")
    return pd.concat([frame.reset_index(drop=True), old.drop(columns=ids+["Prior_Constant"])], axis=1,
                     verify_integrity=True)


def contrasts(keys):
    for family in ["Elastic", "GAM", "Ridge", "Logit", "L1", "Forest", "XGB"]:
        if family + "_H" in keys:
            yield family+"_H", "Prior_Constant"
            yield family+"_HS", family+"_H"
            yield family+"_HSN", family+"_HS"
            yield family+"_HSN", family+"_H"
    for removed in ["no_history", "no_reasons", "no_filing"]:
        yield "Ridge_HSN", "Ridge_"+removed
    yield "Ridge_HSN_text", "Ridge_HSN"
    yield "Ridge_HSN_text", "Ridge_text"
    yield "Ridge_text", "Prior_Constant"
    for key in keys:
        if key.endswith("_cal"):
            yield key, key[:-4]


def utility(y, probability, threshold, weights):
    """Hypothetical normalized gain, and matched bootstrap gains over review-all."""
    require(0 < threshold < 1, "Threshold must lie in (0,1)")
    gains = np.where(y == 1, 1., -threshold/(1-threshold))
    value = gains * (probability >= threshold)
    draws = weights @ value / weights.sum(axis=1)
    diffs = weights @ (value - gains) / weights.sum(axis=1)
    return dict(threshold=threshold, review_rate=(probability>=threshold).mean(), net_benefit=value.mean(),
                review_all=gains.mean(), review_none=0., vs_all=(value-gains).mean(),
                low=np.quantile(draws,.025), high=np.quantile(draws,.975),
                vs_all_low=np.quantile(diffs,.025), vs_all_high=np.quantile(diffs,.975))


def calibration_diagnostics(y, p):
    bins = pd.DataFrame(dict(y=y, p=p)).groupby(np.minimum((p*10).astype(int),9))
    tab = bins.agg(forecast=("p","mean"), observed=("y","mean"), n=("y","size")).rename_axis("bin").reset_index()
    extra = dict(mean_probability=p.mean(), bias=p.mean()-y.mean(),
                 ece=np.average(abs(tab.forecast-tab.observed),weights=tab.n),
                 calibration_intercept=np.nan, calibration_slope=np.nan)
    if np.ptp(p) > 1e-8:
        # Evaluation diagnostic only. These coefficients never adjust predictions.
        scores = logit(p.clip(1e-10, 1-1e-10))
        fit = LogisticRegression(penalty=None, max_iter=2000, tol=1e-8).fit(scores[:,None], y)
        extra.update(calibration_intercept=fit.intercept_[0], calibration_slope=fit.coef_[0,0])
    return extra, tab


def verify(y, p, scores):
    """Independent rank-sum AUC, squared loss and threshold count checks."""
    cases = y == 1
    n = cases.sum()
    auc = (rankdata(p)[cases].sum() - n*(n+1)/2)/(n*(len(y)-n))
    require(abs(auc-scores["roc_auc"])<1e-10, "Rank-sum AUC discrepancy")
    require(abs(np.mean(np.square(y-p))-scores["brier"])<1e-10, "Brier discrepancy")
    require(((p>=.5) & cases).sum() == scores["tp"], "Classification discrepancy")


def evaluate_panel(frame, repetitions):
    y = frame[Y].to_numpy()
    keys = [k for k in frame if k not in {KEY,"gvkey",WHEN,MATURE,Y}]
    weights = cluster_weights(frame.gvkey.to_numpy(), repetitions, SEED)
    metrics, samples, utility_rows, calibration_rows = {}, {}, [], []
    for key in keys:
        p = frame[key].to_numpy()
        scores = evaluate(y, p)
        verify(y,p,scores)
        cal, bins = calibration_diagnostics(y,p)
        calibration_rows.append(bins.assign(model=key))
        metrics[key] = dict(**scores, firms=frame.gvkey.nunique(), **cal)
        samples[key] = bootstrap_scores(y,p,weights)
        utility_rows.extend(dict(model=key, **utility(y,p,t,weights)) for t in CUTS)
    levels, paired = intervals(samples, metrics, contrasts(keys))
    return dict(metrics=pd.DataFrame.from_dict(metrics, orient="index").rename_axis("model").reset_index(),
                intervals=levels, paired=paired, utility=pd.DataFrame(utility_rows),
                calibration=pd.concat(calibration_rows, ignore_index=True))