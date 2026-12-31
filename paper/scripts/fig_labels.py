"""Figure: how strict each labeler was (sensitivity and false-clickbait rate from the Dawid-Skene fit; anonymous).
    ../.venv/bin/python paper/scripts/fig_labels.py
"""
import matplotlib.pyplot as plt
import pandas as pd

from style import BAR_EDGE, ROOT, save, setup

setup()
D = pd.read_csv(ROOT / "data/labeled/labeled_3x_2026-12-30.csv")
P = pd.read_csv(ROOT / "data/labeled/ds_2026-12-30_labelers.csv")[["labeler", "sens", "spec", "labels"]]
P = P[P.labeler.isin(pd.unique(D[["labeler_1", "labeler_2", "labeler_3"]].values.ravel()))]

fig, ax = plt.subplots(figsize=(3.6, 2.8))
ax.scatter(1 - P.spec, P.sens, s=8 + P.labels / 25, color="#4c72b0", alpha=0.8, edgecolor="white", linewidth=0.6,
           zorder=3)
ax.set_xlim(0, 0.42)
ax.set_ylim(0.5, 1.0)
ax.set_xlabel("Share of non-clickbait videos called clickbait")
ax.set_ylabel("Share of clickbait videos called clickbait")
ax.annotate("stricter", xy=(0.03, 0.55), xytext=(0.13, 0.62), fontsize=6.5, color="#555555",
            arrowprops=dict(arrowstyle="->", color="#555555", lw=0.6))
ax.annotate("more lenient", xy=(0.25, 0.985), xytext=(0.08, 0.955), fontsize=6.5, color="#555555", va="center",
            arrowprops=dict(arrowstyle="->", color="#555555", lw=0.6))
for k in (100, 500, 2000):
    ax.scatter([], [], s=8 + k / 25, color="#4c72b0", alpha=0.8, edgecolor="white", linewidth=0.6, label=f"{k:,}")
ax.legend(loc="lower right", labelspacing=0.9, handletextpad=0.3, title="Labels given", title_fontsize=6.5)
save(fig, "labels")
