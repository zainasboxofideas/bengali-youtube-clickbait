"""Figure: human label distribution and labeler operating points.

(a) videos by number of clickbait votes out of 3; (b) per-labeler sensitivity and specificity from the two-coin
Dawid-Skene fit (anonymous, aggregate; no codes shown).
    ../.venv/bin/python paper/scripts/fig_labels.py
"""
import pandas as pd
import matplotlib.pyplot as plt

from style import CB, NOT_CB, ROOT, TEXT, TEXT2, save, setup

setup()
D = pd.read_csv(ROOT / "data/labeled/labeled_3x_2026-12-30.csv")
P = pd.read_csv(ROOT / "data/labeled/ds_2026-12-30_labelers.csv")[["labeler", "sens", "spec", "labels"]]
P = P[P.labeler.isin(pd.unique(D[["labeler_1", "labeler_2", "labeler_3"]].values.ravel()))]

fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 2.7), gridspec_kw={"width_ratios": [1, 1.1]})
v = D.n_clickbait.value_counts().sort_index()
cols = [NOT_CB, NOT_CB, CB, CB]
bars = a.bar(v.index, v.values, color=cols, width=0.7)
for x, y in zip(v.index, v.values):
    a.text(x, y + 25, f"{y:,}", ha="center", va="bottom", fontsize=8, color=TEXT)
a.set_xticks([0, 1, 2, 3], ["0/3", "1/3", "2/3", "3/3"])
a.set_xlabel("Labelers who said clickbait")
a.set_ylabel("Videos")
a.set_ylim(0, v.max() * 1.15)
a.grid(axis="x", visible=False)
a.text(0.5, -0.30, "majority: not", transform=a.get_xaxis_transform(), ha="center", fontsize=7.5, color=NOT_CB)
a.text(2.5, -0.30, "majority: clickbait", transform=a.get_xaxis_transform(), ha="center", fontsize=7.5, color=CB)
a.set_title("(a) Votes per video (n = 5,000)", loc="left")

s = b.scatter(1 - P.spec, P.sens, s=12 + P.labels / 25, color=NOT_CB, alpha=0.8, edgecolor="white", linewidth=0.8)
b.set_xlim(0, 0.45)
b.set_ylim(0.5, 1.0)
b.set_xlabel("1 - specificity (false clickbait rate)")
b.set_ylabel("Sensitivity")
b.set_title("(b) Labelers, Dawid-Skene estimates (n = 25)", loc="left")
for n in (100, 500, 2000):
    b.scatter([], [], s=12 + n / 25, color=NOT_CB, alpha=0.8, label=f"{n:,} labels")
b.legend(loc="lower right", fontsize=7, handletextpad=0.3, labelspacing=0.9)
fig.tight_layout()
save(fig, "labels")
