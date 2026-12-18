"""Additional retrospective comparisons, never applied to a prospective sample."""
from pathlib import Path
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.metrics import roc_curve, precision_recall_curve
from threadpoolctl import threadpool_limits

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.ml.benchmarks import (CANDIDATES, TEXT, SEED, estimate, data, evaluate_panel,
                               aligned_forecasts)
from src.ml.design import WHEN, MATURE, Y
from src.ml.scoring import evaluate
from src.utils.core import ROOT, AUDIT, TABLES, FIGURES, REPORTS, EVENTS, KEY, digest, require, save

DEST = TABLES/"benchmarks"
PLOTS = FIGURES/"benchmarks"
PLOTS.mkdir(parents=True,exist_ok=True)


def plot(frame, results, version):
    colors = {"Elastic_HSN":"#24599a", "GAM_HSN":"#008476", "Ridge_HSN":"#ce5512",
              "Ridge_HSN_text":"#845492"}
    fig, axes = plt.subplots(2,2,figsize=(10,7.7))
    roc, pr, cal, utility = axes.flat
    y = frame[Y]
    curves = []
    for name in results["metrics"].model:
        p = frame[name]
        x, z, _ = roc_curve(y,p,drop_intermediate=False)
        precision, recall, _ = precision_recall_curve(y,p)
        for method,a,b in [("roc",x,z),("pr",recall,precision)]:
            curves.append(pd.DataFrame(dict(model=name, curve=method, x=a, y=b)))
        if name not in colors:
            continue
        style = dict(label=name, color=colors[name], linewidth=1.5)
        roc.plot(x,z,**style)
        pr.step(recall,precision,where="post",**style)
        points = results["calibration"].query("model == @name")
        cal.scatter(points.forecast,points.observed,s=10+points.n*.45,alpha=.75,color=colors[name])
        gains = results["utility"].query("model == @name")
        utility.plot(gains.threshold,gains.net_benefit,marker="o",ms=3,**style)
    save(pd.concat(curves, ignore_index=True),DEST/"curves.csv")
    for ax in [roc, cal]:
        ax.plot([0,1],[0,1],"--",color=".6",lw=.9)
    pr.axhline(y.mean(),color=".6",ls="--",lw=.9)
    utility.plot(gains.threshold,gains.review_all,color=".45",ls="--",label="All")
    utility.axhline(0,color=".55",lw=.9,label="None")
    utility.legend(frameon=False,loc="lower left",ncol=2,fontsize=8,handles=utility.get_lines()[-2:])
    roc.set(xlabel="False positive fraction",ylabel="True positive fraction")
    pr.set(xlabel="Recall",ylabel="Precision")
    cal.set(xlabel="Mean predicted probability",ylabel="Observed fraction")
    utility.set(xlabel="Hypothetical review threshold",ylabel="Net benefit per notice")
    for i,(ax,title) in enumerate(zip(axes.flat,["ROC","Precision and recall","Calibration by bin size","Review scenarios"])):
        ax.spines[["top","right"]].set_visible(False)
        ax.set_title(title,loc="left",fontweight="semibold",fontsize=11)
        ax.grid(alpha=.15)
        if i < 3:
            ax.set(xlim=(-.02,1.02),ylim=(-.02,1.02))
    fig.suptitle("Exploratory NT 10-K delay benchmarks, 2020–2024",y=.98,fontsize=15)
    fig.legend(*roc.get_legend_handles_labels(),loc="upper center",bbox_to_anchor=(.5,.946),ncol=4,frameon=False)
    fig.text(.06,.016,f"Proxy >15 days from supplied deadline • {len(y)} notices • {y.mean():.1%} positive • Data SHA-256 prefix {version[:12]}",fontsize=9)
    fig.tight_layout(rect=(0,.04,1,.91),w_pad=2,h_pad=2)
    fig.savefig(PLOTS/"exploratory.png",dpi=250)
    fig.savefig(PLOTS/"exploratory.pdf",metadata={"CreationDate":None})
    plt.close(fig)


def run():
    version = digest(EVENTS)
    require(json.loads((REPORTS/"ml/summary.json").read_text())["dataset_sha256"] == version,
            "Run phase 14 on current data first")
    df = data(EVENTS)
    draws = json.loads((ROOT/"config/ml.json").read_text())["bootstrap_draws"]
    summary = dict(status="EXPLORATORY_ONLY", seed=SEED, dataset_sha256=version, strengths=CANDIDATES,
                   text=TEXT, eligible=len(df), cutoff_day=int(df.at_boundary.sum()), draws=draws,
                   confirmatory=0, evaluated={})
    tables = {}
    def collect(name, frame, period):
        tables.setdefault(name,[]).append(frame.assign(period=period))

    for period, origin, stop in [("earlier",2016,2020), ("main",2020,2025), ("pre_cutoff",2020,2025)]:
        print("Fitting",period,flush=True)
        base = df[~df.at_boundary] if period=="pre_cutoff" else df
        scores, registry, trials, members = estimate(base, origin, stop)
        if period != "pre_cutoff":
            ref = TABLES/"ml"/("earlier_predictions.csv" if period=="earlier" else "predictions.csv")
            prior = pd.read_csv(ref,dtype={KEY:str,"gvkey":str},parse_dates=[WHEN,MATURE])
            scores = aligned_forecasts(scores,prior)
            summary[period+"_prior_sha256"] = digest(ref)
        for name, frame in [("registry",registry),("validation",trials),("membership",members),("predictions",scores)]:
            collect(name,frame,period)
        subsets = {period:scores}
        if period=="main":
            for label in ["unseen_firm","novel_text"]:
                ids = members.loc[members[label], KEY]
                subsets[label] = scores[scores[KEY].isin(ids)]
            yearly = []
            for year, frame in scores.groupby(scores[WHEN].dt.year):
                for model in frame.columns[5:]:
                    yearly.append(dict(year=year,model=model,**evaluate(frame[Y],frame[model])))
            save(pd.DataFrame(yearly),DEST/"yearly.csv")
        for label, subset in subsets.items():
            results = evaluate_panel(subset,draws)
            for name, frame in results.items():
                collect(name,frame,label)
            summary["evaluated"][label] = dict(rows=len(subset),firms=subset.gvkey.nunique(),
                positives=int(subset[Y].sum()),models=len(results["metrics"]))
            if label=="main":
                plot(subset,results,version)
                summary["test_cutoff_day"] = int(df.loc[df[KEY].isin(scores[KEY]),"at_boundary"].sum())
                print(results["metrics"].iloc[:29][["model","roc_auc","average_precision","brier","log_loss"]].to_string(index=False),flush=True)
    for name, frames in tables.items():
        save(pd.concat(frames,ignore_index=True),DEST/(name+".csv"))
    save(summary,AUDIT/"benchmarks/summary.json")
    print(summary["evaluated"])


if __name__=="__main__":
    with threadpool_limits(limits=1):
        run()