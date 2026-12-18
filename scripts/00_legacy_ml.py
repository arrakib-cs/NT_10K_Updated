"""Forensic replication of 13_incremental_ml_comparison on archived features only.

The random split, TIMELINESS and row bootstrap are intentionally confined here.
These scores are invalid as ex-ante evidence. No archive code is executed.
"""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits
from xgboost import XGBClassifier

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.ml.scoring import bootstrap_scores, evaluate

BASE = ["ln_at", "ROA1", "leverage2at", "tobQ", "firm_age", "big4", "TIMELINESS"]
FULL = BASE + ["CREDIBILITY", "INTEGRITY"]
SEED = 42


def models():
    lr = dict(max_iter=3000, class_weight="balanced", random_state=SEED)
    return {
        "Logistic Regression": LogisticRegression(**lr),
        "LASSO": LogisticRegression(**lr, solver="liblinear", penalty="l1", C=.0379),
        "Random Forest": RandomForestClassifier(random_state=SEED, n_estimators=500,
            max_depth=10, min_samples_leaf=5, class_weight="balanced", n_jobs=4),
        "XGBoost": XGBClassifier(random_state=SEED, n_estimators=300, max_depth=3,
            learning_rate=.05, subsample=.8, colsample_bytree=.8, n_jobs=4,
            objective="binary:logistic", eval_metric="logloss"),
    }


def probability(name, model, x, y, train, test):
    lo, hi = np.percentile(x[train], [1, 99], axis=0)
    a, b = np.clip(x[train], lo, hi), np.clip(x[test], lo, hi)
    if name in {"Logistic Regression", "LASSO"}:
        scaler = StandardScaler().fit(a)
        a, b = scaler.transform(a), scaler.transform(b)
    return model.fit(a, y[train]).predict_proba(b)[:, 1]


def run():
    dest = ROOT / "output/historical/ml"
    dest.mkdir(parents=True, exist_ok=True)
    from src.utils.archives import locations
    config = locations(ROOT)
    source = Path(config["canonical"])
    file = source / "data/processed/data_for_professor.csv"
    archive = source / "output/incremental_ml"
    if not file.is_file():
        print("SKIPPED historical ML: archived data_for_professor.csv unavailable")
        return
    ids = ["gvkey", "year", "long_delay"]
    data = pd.read_csv(file, usecols=["FORM_FKEY", "at", *ids, *FULL[1:]])
    if not data.FORM_FKEY.str.strip().str.upper().eq("NT 10-K").all():
        raise ValueError("Unexpected forms in historical ML input")
    data["ln_at"] = np.log(data["at"].where(data["at"] > 0))
    clean = data[ids + FULL].apply(pd.to_numeric, errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
    if clean.duplicated(ids[:2]).any() or set(clean.long_delay) != {0, 1}:
        raise ValueError("Archived script's sample requirements failed")
    y = clean.long_delay.astype(int).to_numpy()
    train, test = train_test_split(np.arange(len(clean)), test_size=.2, stratify=y, random_state=SEED)
    memberships = pd.DataFrame({"archive_record": data.index + 1, "role": "missing"})
    memberships.loc[clean.index[train], "role"] = "train"
    memberships.loc[clean.index[test], "role"] = "test"
    memberships.to_csv(dest / "membership.csv", index=False)
    preds = clean.iloc[test][ids].reset_index(drop=True)
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    # Historical row draws intentionally reproduce the archived design.
    random = np.random.default_rng(SEED)
    weights = np.array([np.bincount(random.choice(len(test), len(test)), minlength=len(test))
                        for _ in range(1000)])
    results, differences, parameters = [], [], {}
    for name, model in models().items():
        parameters[name] = {k: v for k, v in model.get_params().items()
                            if v is not None and not (isinstance(v, float) and np.isnan(v))}
        estimates, draws = [], []
        for label, columns in (("Baseline", BASE), ("Augmented", FULL)):
            x = clean[columns].to_numpy(float)
            scores = [evaluate(y[train[b]], probability(name, model, x, y, train[a], train[b]))["roc_auc"]
                      for a, b in cv.split(x[train], y[train])]
            prob = probability(name, model, x, y, train, test)
            preds[f"{name}_{label}_probability"] = prob
            outcome = evaluate(y[test], prob)
            estimates.append(outcome["roc_auc"])
            draws.append(bootstrap_scores(y[test], prob, weights)["roc_auc"])
            results.append(dict(algorithm=name, specification=label, n_train=len(train),
                n_test=len(test), cv_auc=np.mean(scores), test_auc=outcome["roc_auc"],
                npv=outcome["tn"] / (outcome["tn"] + outcome["fn"]), **outcome))
            print("Archived feature replication", name, label, round(estimates[-1], 6), flush=True)
        low, high = (draws[1] - draws[0]).quantile([.025, .975])
        differences.append(dict(algorithm=name, baseline_auc=estimates[0], augmented_auc=estimates[1],
                        delta_auc=estimates[1] - estimates[0], delta_auc_ci_2_5=low, delta_auc_ci_97_5=high))
    comparison = []
    for filename, keys, frame in [
        ("all_model_metrics.csv", ["algorithm", "specification"], pd.DataFrame(results)),
        ("auc_comparison.csv", ["algorithm"], pd.DataFrame(differences)),
        ("heldout_predictions.csv", ids, preds),
    ]:
        frame.to_csv(dest / filename, index=False)
        if (archive / filename).is_file():
            previous = pd.read_csv(archive / filename).set_index(keys).sort_index()
            current = frame.set_index(keys).sort_index()
            if not previous.index.equals(current.index):
                comparison.append(dict(file=filename, status="row keys differ"))
                continue
            for col in previous.select_dtypes("number"):
                diff = (current[col] - previous[col]).abs()
                comparison.append(dict(file=filename, field=col, max_abs_diff=diff.max(),
                    status="within 1e-8" if diff.le(1e-8).all() else "differs"))
        else:
            comparison.append(dict(file=filename, status="missing reference"))
    pd.DataFrame(comparison).to_csv(dest / "differences_from_archive.csv", index=False)
    settings = dict(source_sha256=hashlib.sha256(file.read_bytes()).hexdigest(), seed=SEED,
        algorithms=parameters, baseline=BASE, augmented=FULL, n_source=len(data), n_used=len(clean),
        outcome="archived long_delay", warning="Historical random split, unresolved feature timing and row bootstrap. No ex-ante interpretation.")
    (dest / "settings.json").write_text(json.dumps(settings, indent=2, allow_nan=False), encoding="utf-8")


if __name__ == "__main__":
    with threadpool_limits(limits=1, user_api="blas"):
        run()
