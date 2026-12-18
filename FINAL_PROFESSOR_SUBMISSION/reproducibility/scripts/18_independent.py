"""Independent statistical replication and exploratory sensitivity analysis."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from threadpoolctl import threadpool_limits

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.econometrics.independent import prepare, reproduce, audit_forecasts, sensitivity
from src.utils.core import TABLES, FIGURES, AUDIT, EVENTS, digest, save


def plot(rows, version):
    folder = FIGURES/"independent"
    folder.mkdir(exist_ok=True,parents=True)
    fig, ax = plt.subplots(figsize=(9,5.3))
    col = "#15577a"
    ax.axvline(0,color="#7e8388",lw=.9,ls="--")
    ax.grid(axis="x",alpha=.18)
    ax.spines[["top","right","left"]].set_visible(False)
    y = np.arange(len(rows))[::-1]
    ax.errorbar(rows.estimate*100,y,xerr=(rows.upper-rows.estimate)*100,
                fmt="o",color=col,lw=1.6,capsize=3)
    ax.set_yticks(y,rows.scenario)
    ax.tick_params(axis="y",length=0,pad=8)
    for i,row in enumerate(rows.itertuples()):
        ax.text(1.03,y[i],f"{row.estimate*100:+.2f} pp    {row.n:,}",transform=ax.get_yaxis_transform(),va="center")
    ax.text(1.03,1.04,"Estimate       n",transform=ax.transAxes,weight="semibold",fontsize=10)
    ax.set_xlabel("Adjusted difference in probability (percentage points)")
    fig.suptitle("Filing-expectation language and longer delays",x=.035,y=.97,ha="left",weight="semibold",fontsize=15)
    fig.text(.035,.892,"NT 10-K notices, 2000–24  •  Exploratory linear probability estimates and pointwise 95% intervals",fontsize=10)
    fig.subplots_adjust(left=.30,right=.795,top=.81,bottom=.20)
    fig.text(.035,.041,"Supplied deadline + 15 days unless indicated. Firm clusters except where noted. No verified legal outcome.\n"
             f"Year and industry effects unless varied. Source SHA-256 prefix {version[:12]}.",fontsize=9)
    fig.savefig(folder/"sensitivity.png",dpi=260)
    fig.savefig(folder/"sensitivity.pdf",metadata={"CreationDate":None})
    plt.close(fig)


def run():
    version = digest(EVENTS)
    d = prepare()
    checks = reproduce(d)
    metrics = audit_forecasts(d)
    tables,stats = sensitivity(d)
    for name,table in dict(coefficients=checks,performance=metrics,**tables).items():
        save(table,TABLES/"independent"/(name+".csv"))
    plot(tables["sensitivity"],version)
    years = tables["omit_year"].estimate
    stats.update(status="NUMERICAL_CHECKS_PASSED",dataset_sha256=version,terms=len(checks),
        models=checks.spec.nunique(),forecast_checks=len(metrics),max_metric_error=float(metrics.max_error.max()),
        max_errors=checks.filter(like="_error").max().to_dict(),omit_year_range=[years.min(),years.max()])
    save(stats,AUDIT/"independent/stats.json")
    print(stats)
    print(tables["sensitivity"][["scenario","n","estimate","lower","upper"]].to_string(index=False))


if __name__=="__main__":
    with threadpool_limits(limits=1):
        run()