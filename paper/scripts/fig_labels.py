"""Figure: how strict each labeler was (sensitivity and false-clickbait rate from the Dawid-Skene fit; anonymous).
    ../.venv/bin/python paper/scripts/fig_labels.py
"""
import matplotlib.pyplot as plt
import pandas as pd

from style import ROOT, TEXT, TEXT2, save, setup

setup()
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 8, "axes.titlesize": 8.5,
                     "axes.labelsize": 8})
D = pd.read_csv(ROOT / "data/labeled/labeled_3x_2026-12-30.csv")
P = pd.read_csv(ROOT / "data/labeled/ds_2026-12-30_labelers.csv")[["labeler", "sens", "spec", "labels"]]
P = P[P.labeler.isin(pd.unique(D[["labeler_1", "labeler_2", "labeler_3"]].values.ravel()))]
RAMP = ["#1f6fd1"]

fig, b = plt.subplots(figsize=(3.7, 2.9))
b.scatter(1 - P.spec, P.sens, s=10 + P.labels / 22, color=RAMP[0], alpha=0.85, edgecolor="white", linewidth=0.9, zorder=3)
b.set_xlim(0, 0.42)
b.set_ylim(0.5, 1.0)
b.set_xlabel("False alarms: share of non-clickbait videos\nthis labeler called clickbait")
b.set_ylabel("Hits: share of clickbait videos\nthis labeler called clickbait")
b.grid(color="#ececec", linewidth=0.6)
for s in ("left", "bottom"):
    b.spines[s].set_color("#bdbdbd")
b.tick_params(length=0, pad=3)
b.set_title(f"How strict each of the {len(P)} labelers was", loc="left", pad=8)
b.annotate("", xy=(0.04, 0.53), xytext=(0.16, 0.66), arrowprops=dict(arrowstyle="-|>", color=TEXT2, lw=0.7))
b.text(0.165, 0.665, "stricter", fontsize=6.5, color=TEXT2, va="bottom", ha="left")
b.annotate("", xy=(0.235, 0.995), xytext=(0.17, 0.955), arrowprops=dict(arrowstyle="-|>", color=TEXT2, lw=0.7))
b.text(0.165, 0.952, "more lenient", fontsize=6.5, color=TEXT2, va="center", ha="right")
for k in (100, 500, 2000):
    b.scatter([], [], s=10 + k / 22, color=RAMP[0], alpha=0.85, edgecolor="white", label=f"{k:,} labels")
b.legend(loc="lower right", fontsize=6.5, handletextpad=0.2, labelspacing=0.8, borderpad=0.2)
save(fig, "labels")
