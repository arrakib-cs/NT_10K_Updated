"""Run phases 14–16 on the provisional, label-matured sample only."""
from pathlib import Path
import sys
import json

import joblib
import pandas as pd
from threadpoolctl import threadpool_limits

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.utils.core import (ROOT, CONFIG, EVENTS, KEY, DOCS, TABLES, FIGURES, REPORTS,
                            digest, require, save)
from src.ml.design import feature_sets, fit, partition, read_eligible, select, Y, WHEN, MATURE
from src.ml.scoring import bootstrap_scores, cluster_weights, evaluate, intervals
from src.ml.explain import explain
from src.ml.figures import curves, write_report

SEED = CONFIG["seed"]
SETTINGS = json.loads((ROOT / "config/ml.json").read_text())
DEST = TABLES / "ml"
MODELS = ROOT / "output/models/ml"
PLOTS = FIGURES / "ml"
SUMMARY = REPORTS / "ml"
FAMILIES = ["Logit", "L1", "Forest", "XGB"]


def experiments():
    yield "Prior", "Constant"
    for name in FAMILIES:
        for spec in ["H", "HS", "HSN"]:
            yield name, spec
    for spec in ["HF", "HT"]:
        yield "Logit", spec


def comparisons():
    for name in FAMILIES:
        yield f"{name}_H", "Prior_Constant"
        for expanded, baseline in [("HS", "H"), ("HSN", "HS"), ("HSN", "H")]:
            yield f"{name}_{expanded}", f"{name}_{baseline}"
    yield "Logit_HF", "Logit_HT"
    for name in FAMILIES[1:]:
        yield f"{name}_HSN", "Logit_HSN"


def windows(df):
    origins = SETTINGS["validation_starts"]
    final = SETTINGS["test_start"]
    require(origins + [final] == sorted(set(origins + [final])), "Invalid calendar origins")
    assignment = df[[KEY, "gvkey", WHEN, MATURE]].copy()
    folds = {}
    for year, end in zip(origins, origins[1:] + [final]):
        a, b, roles = partition(df, year, end, final)
        folds[year] = a, b
        assignment[f"cv_{year}"] = roles
    train, test, roles = partition(df, final)
    assignment["main"] = roles
    assignment["unseen_firm_test"] = roles.eq("evaluate") & ~df.gvkey.isin(train.gvkey)
    alt, earlier, roles = partition(df, origins[-1], final, final)
    assignment["earlier"] = roles
    save(assignment, DEST / "membership.csv")
    return train, test, folds, (alt, earlier)


def fit_family(train, test, folds, specs, version, period):
    selected, validation, registry = {}, [], []
    for family, spec in experiments():
        key = f"{family}_{spec}"
        columns = specs[spec]
        params, trials = select(family, SETTINGS["grids"][family], columns, folds, SEED)
        validation.extend(dict(period=period, model=key, **x) for x in trials)
        pipe = fit(train, family, params, columns, SEED)
        selected[key] = pipe
        file = MODELS / f"{period}_{key}.joblib"
        joblib.dump(pipe, file, compress=3)
        registry.append(dict(model=key, period=period, target=Y, status="exploratory",
            features="|".join(columns) if family != "Prior" else "constant prior",
            inputs="|".join(columns), n_train=len(train), n_test=len(test),
            last_mature=train[MATURE].max().date(), first_test=test[WHEN].min().date(),
            last_test=test[WHEN].max().date(), seed=SEED, dataset_sha256=version,
            model_file=file.relative_to(ROOT).as_posix(), parameters=json.dumps(
                pipe.get_params(), sort_keys=True, default=str).replace(": NaN", ": null")))
        print(period, key, params, flush=True)
    return selected, registry, validation


def evaluate_family(test, models, specs, period, prefix, disjoint=None):
    frame = test[[KEY, "gvkey", WHEN, MATURE, Y]].copy()
    if disjoint is not None:
        test = test[disjoint]
        frame = frame[disjoint].copy()
    weights = cluster_weights(test.gvkey, SETTINGS["bootstrap_draws"], SEED)
    scores, draws = {}, {}
    for model, pipe in models.items():
        x = test[specs[model.split("_")[1]]]
        require(x.index.equals(frame.index), "Comparison records misaligned")
        p = pipe.predict_proba(x)[:, 1].astype(float)
        frame[model] = p
        scores[model] = evaluate(test[Y], p)
        draws[model] = bootstrap_scores(test[Y], p, weights)
    levels, deltas = intervals(draws, scores, comparisons())
    metrics = pd.DataFrame.from_dict(scores, orient="index").rename_axis("model").reset_index()
    metrics["firms"] = test.gvkey.nunique()
    for label, table in [("metrics", metrics), ("intervals", levels), ("paired", deltas)]:
        save(table.assign(period=period), DEST / f"{prefix}{label}.csv")
    if disjoint is None:
        save(frame, DEST / f"{prefix}predictions.csv")
    return metrics, deltas, frame


def run():
    for folder in [MODELS, PLOTS, SUMMARY, DEST]:
        folder.mkdir(parents=True, exist_ok=True)
    require(CONFIG["proxy_days"] == 15, "Wrong proxy for prediction registry")
    version = digest(EVENTS)
    specs = feature_sets(json.loads((DOCS / "nlp_features.json").read_text()), SETTINGS)
    specs["Constant"] = ["prior_nt_count"]  # DummyClassifier ignores X.
    df = read_eligible(EVENTS)
    train, test, folds, (alt, earlier) = windows(df)
    # Complete both model selections before scoring any final test observations.
    models, registry, trials = fit_family(train, test, folds, specs, version, "main")
    early_start = SETTINGS["validation_starts"][-1]
    early_folds = {}
    for year, stop in zip(SETTINGS["validation_starts"][:-1], SETTINGS["validation_starts"][1:]):
        a, b, _ = partition(df, year, stop, early_start)
        early_folds[year] = a, b
        # Preserve the exact alternate tuning sample alongside the main one.
        save(pd.concat([a[[KEY]].assign(role="train"), b[[KEY]].assign(role="evaluate")]),
             DEST / f"earlier_cv_{year}.csv")
    old_models, old_registry, old_trials = fit_family(alt, earlier, early_folds, specs, version, "earlier")
    save(pd.DataFrame(trials + old_trials), DEST / "validation.csv")
    metrics, deltas, frame = evaluate_family(test, models, specs, "main", "")
    early, _, _ = evaluate_family(earlier, old_models, specs, "earlier", "earlier_")
    unseen = ~test.gvkey.isin(train.gvkey)
    separate, _, _ = evaluate_family(test, models, specs, "unseen_firm", "unseen_", unseen)
    diagnostics = explain(models, test, specs["HSN"], SETTINGS["permutations"], SEED, DEST)
    summary = dict(seed=SEED, settings=SETTINGS, features=specs, dataset_sha256=version, n=len(df),
                   train=len(train), test=len(test), pending=len(df)-len(train)-len(test),
                   firms=test.gvkey.nunique(), unseen=int(unseen.sum()), **diagnostics)
    curves(frame, metrics.model, PLOTS, DEST, version)
    write_report(summary, metrics, deltas, early, separate, SUMMARY)
    save(pd.DataFrame(registry + old_registry), DOCS / "MODEL_REGISTRY.csv")
    save(summary, SUMMARY / "summary.json")
    print(f"Proxy analysis: {len(train)} training rows, {len(test)} test rows, {unseen.sum()} unseen-firm rows")
    print(deltas[deltas.metric.eq("roc_auc")].to_string(index=False))


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        run()
