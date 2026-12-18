"""Machine-readable curves and a prespecified feature-set comparison."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_curve, roc_curve

from src.ml.design import Y, WHEN
from src.utils.core import save


def curves(frame, models, plots, tables, version):
    y = frame[Y].to_numpy()
    data = []
    fig, axes = plt.subplots(1, 3, figsize=(11.7, 4.5))
    for ax in axes:
        ax.set(xlim=(-.02, 1.02), ylim=(-.02, 1.02))
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(alpha=.18)
    for i in [0, 2]:
        axes[i].plot([0, 1], [0, 1], color="#969ca7", ls="--", lw=1)
    axes[1].axhline(y.mean(), color="#969ca7", ls="--", lw=1)
    colors = {"Logit": "#17547c", "L1": "#b04629", "Forest": "#08766b", "XGB": "#8162a8"}
    for key in models:
        p = frame[key].to_numpy()
        fpr, tpr, _ = roc_curve(y, p, drop_intermediate=False)
        prec, rec, _ = precision_recall_curve(y, p)
        bins = pd.DataFrame(dict(y=y, p=p)).groupby(np.minimum((p * 10).astype(int), 9))
        rel = bins.agg(prob=("p", "mean"), fraction=("y", "mean"), n=("y", "size"))
        for i, (name, x, z) in enumerate([("ROC", fpr, tpr), ("PR", rec, prec),
                                           ("calibration", rel.prob, rel.fraction)]):
            points = pd.DataFrame(dict(model=key, curve=name, x=x, y=z))
            if i == 2:
                points["n"] = rel.n
            data.append(points)
            if key.endswith("_HSN"):
                label = key.split("_")[0]
                axes[i].plot(x, z, lw=1.35, label=label, color=colors[label],
                             marker="o" if i == 2 else None, markersize=3.2)
    axes[0].set(xlabel="False positive rate", ylabel="True positive rate")
    axes[1].set(xlabel="Recall", ylabel="Precision")
    axes[2].set(xlabel="Mean forecast", ylabel="Observed fraction")
    for title, ax in zip(["ROC", "Precision and recall", "Calibration"], axes):
        ax.set_title(title, loc="left", fontweight="semibold", fontsize=11)
    begin, end = frame[WHEN].dt.year.agg(["min", "max"])
    fig.suptitle(f"NT 10-K notices, {begin}–{end}   |   History, structured cues and textual attributes",
                 x=.06, ha="left", fontsize=14, fontweight="semibold")
    fig.legend(*axes[0].get_legend_handles_labels(), ncol=4, loc="upper center",
               bbox_to_anchor=(.5, .92), frameon=False)
    fig.text(.06, .025, f"Provisional delay >15 days from supplied deadline   •   n = {len(frame):,}   •   "
             f"Observed fraction = {y.mean():.1%}   •   Data SHA-256 prefix {version[:12]}", fontsize=9)
    fig.tight_layout(rect=(0, .065, 1, .91), w_pad=1.8)
    fig.savefig(plots / "heldout_curves.png", dpi=300)
    fig.savefig(plots / "heldout_curves.pdf", metadata={"CreationDate": None})
    plt.close(fig)
    save(pd.concat(data, ignore_index=True), tables / "curves.csv")


def write_report(summary, metrics, deltas, early, separate, folder):
    rows = deltas[deltas.metric.eq("roc_auc")].copy()
    performance = ["model", "n", "firms", "prevalence", "roc_auc", "pr_auc", "average_precision",
                   "balanced_accuracy", "brier", "log_loss"]
    def render(frame):
        return frame.to_markdown(index=False, floatfmt=".4f")

    sections = [
        "# Provisional NT 10-K delay prediction",
        f"The training set has {summary['train']:,} resolved events. Another {summary['pending']} earlier "
        f"notices lacked mature labels at the cutoff. The test set contains {summary['test']} notices "
        f"from {summary['firms']} firms. Dataset SHA-256 `{summary['dataset_sha256']}`.",
        "These comparisons concern filings more than 15 calendar days after the supplied deadline. "
        "Unverified report matches, conditioning on resolved outcomes and unknown historical coverage "
        "limit inference. Legal breaches, managerial trust and incremental value over verified risk "
        "controls remain untested.",
        "## Held-out classifications", render(metrics[performance]),
        "## Paired changes in ROC AUC",
        "Each estimate subtracts the reference on the same notices. The pointwise 95% firm bootstrap "
        "intervals hold fitted models fixed. They do not adjust for year shocks, model selection or "
        "multiple comparisons. All specifications are exploratory.", render(rows.drop(columns=["metric"])),
        "## Earlier window", render(early[performance]),
        "## Firms absent from training", render(separate[performance]),
        "The study design and model labels are in docs/ML.md. See output/tables/ml for full results, "
        "including curves, confusion counts, confidence intervals, signed permutation losses and "
        "TreeSHAP contributions. These diagnostics describe fitted predictions.",
    ]
    (folder / "evaluation.md").write_text("\n\n".join(sections) + "\n", encoding="utf-8")
