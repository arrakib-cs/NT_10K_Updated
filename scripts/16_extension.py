"""Pre-cutoff, exploratory text and model stress tests. See docs/BENCHMARK_EXTENSION.md."""
from pathlib import Path
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.ml.benchmarks import data, SEED
from src.ml.design import MATURE, WHEN, Y
from src.ml.extension import (CFG, PLAN, SPEC, choose, combined, comparison_mask, run_fold, template)
from src.ml.extension_audit import NAMES, correct, evaluate_period, stratified
from src.utils.core import AUDIT, EVENTS, KEY, TABLES, digest, require, save

DEST = AUDIT / "extension"


def curves(tables: dict) -> None:
    """One calibration panel per fit. Retain sparse-bin counts in the machine-readable table."""
    fig, axes = plt.subplots(4, 4, figsize=(11.4, 10.5), sharex=True, sharey=True)
    tab = tables["calibration"]
    for i, ax in enumerate(axes.flat):
        if i >= len(NAMES):
            ax.set_visible(False)
            continue
        name = NAMES[i]
        ax.plot([0, 1], [0, 1], linestyle="--", lw=.75, color="0.6")
        for period, color, marker in [("main", "#1c5268", "o"), ("main_novel", "#b04a21", "x")]:
            rows = tab.loc[(tab.period == period) & (tab.model == name)]
            ax.scatter(rows.forecast, rows.observed, s=14 + rows.n*.18, c=color, marker=marker,
                       alpha=.9, linewidth=.9)
        ax.set(xlim=(-.035, 1.035), ylim=(-.035, 1.035), xticks=[0, .5, 1], yticks=[0, .5, 1])
        ax.set_title(name.replace("_", " "), loc="left", fontsize=10, color="#183546")
        ax.spines[["right", "top"]].set_visible(False)
        ax.tick_params(labelsize=8, labelbottom=True)
    fig.text(.065, .96, "Calibration of exploratory delay predictions, 2020–2024",
             fontsize=17, fontweight="bold", color="#183546")
    fig.text(.065, .929, "Blue dots cover pre-cutoff notices. Orange crosses restrict to new templates. "
             "Marker size increases with bin count.", fontsize=10)
    fig.supylabel("Observed fraction above the supplied 15-day threshold", fontsize=10)
    fig.supxlabel("Mean predicted probability in each occupied bin", fontsize=10)
    fig.tight_layout(rect=(.01, .015, 1, .91))
    fig.savefig(DEST/"calibration.pdf", metadata={"CreationDate": None})
    fig.savefig(DEST/"calibration.png", dpi=190)
    plt.close(fig)


def check_reference(scores: pd.DataFrame, ref: pd.DataFrame) -> None:
    """Validate the new outer denominator independently against the previous stage."""
    require(ref[KEY].is_unique and set(ref[KEY]) == set(scores[KEY]), "Different test IDs")
    aligned = ref.set_index(KEY).loc[scores[KEY]]
    for feature in ["gvkey", WHEN, MATURE, Y]:
        require(np.array_equal(aligned[feature], scores[feature]), "Reference mismatch for "+feature)


def run() -> None:
    version = digest(EVENTS)
    earlier = AUDIT/"benchmarks/summary.json"
    ref_path = TABLES/"benchmarks/predictions.csv"
    require(json.loads(earlier.read_text())["dataset_sha256"] == version, "Rebuild phase 15 first")
    require(SPEC["state"].startswith("SEALED_"), "No prospective access in this script")
    ref = pd.read_csv(ref_path, dtype={KEY:str, "gvkey":str}, parse_dates=[WHEN, MATURE],
                      usecols=[KEY,"gvkey",WHEN,MATURE,Y,"period"])
    frame = data(EVENTS)
    frame["shingles"] = frame.text.map(template)
    require(CFG["schedule"] == [2007, 2010, 2013, 2016, 2020, 2025], "Unreviewed chronology")
    tables, folds, evaluated = {}, [], {}

    def add(name, rows, **cols):
        tables.setdefault(name, []).append(pd.DataFrame(rows).assign(**cols))

    for start, end in zip(CFG["schedule"], CFG["schedule"][1:]):
        print("Chronological fit", start, flush=True)
        if start >= 2016:
            chosen, trials = choose(folds[:-1], folds[-1].year)
        fold = run_fold(frame, start, end, chosen if start == 2020 else None)
        add("membership", fold.members)
        add("registry", fold.fits)
        add("stability", fold.importance)
        if start >= 2016:
            label = "main" if start == 2020 else "earlier"
            scores, weights = combined(folds, fold, chosen)
            add("stacking", [weights])
            add("validation", trials)
            for prior in folds:
                cutoff = start if prior is folds[-1] else folds[-1].year
                used = comparison_mask(prior, cutoff)
                add("selection", prior.test[[KEY]], origin=start, block=prior.year,
                    role="stack" if prior is folds[-1] else "tune", used=used)
            if start == 2016:
                scores = scores.loc[scores[MATURE].lt(pd.Timestamp(2020, 1, 1))]
            else:
                check_reference(scores, ref.loc[ref.period.eq("pre_cutoff")])
            add("predictions", scores, period=label)
            # These descriptive variables enter only after all forecasts are fixed.
            details = pd.read_csv(EVENTS, usecols=[KEY, "ff12", "at", "provided_delay", "repeat_filer"],
                                  dtype=str, keep_default_na=False).set_index(KEY, verify_integrity=True)
            training = fold.members.loc[fold.members.role.eq("train"), KEY]
            add("errors", stratified(scores, details, training), period=label)
            for period, events in [(label, scores), (label+"_novel", scores.loc[scores.novel])]:
                evaluated[period] = dict(rows=len(events), firms=events.gvkey.nunique(),
                                         positives=int(events[Y].sum()), models=len(NAMES))
                for name, tab in evaluate_period(events).items():
                    add(name, tab, period=period)
        folds.append(fold)
    output = {name: pd.concat(values, ignore_index=True) for name, values in tables.items()}
    output["tests"] = correct(output["tests"])
    future = SPEC["future_design"]
    output["prospective"] = pd.DataFrame([dict(layer=k, increment=v, eligible=0, status=SPEC["state"])
                                          for k, v in future["layers"].items()])
    for name, table in output.items():
        save(table, DEST/(name+".csv"))
    curves(output)
    save(dict(status="EXPLORATORY_ONLY", target=Y, dataset_sha256=version, seed=SEED,
        plan_sha256=digest(PLAN), previous_predictions_sha256=digest(ref_path), eligible=len(frame),
        boundary_exclusions=int(frame.at_boundary.sum()), evaluated=evaluated,
        confirmatory=0, future=SPEC["state"], draws=CFG["bootstrap_draws"],
        family_size=len(output["tests"]), aggregate_files=sorted(set(output)-
            {"predictions", "selection", "membership"})), DEST/"summary.json")
    print(evaluated)


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        run()
