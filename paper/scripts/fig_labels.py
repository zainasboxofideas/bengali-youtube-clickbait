"""Figure: human label distribution and labeler operating points.

(a) videos by number of clickbait votes out of 3 (diverging blue<->red ordinal scale, rounded bars, direct labels);
(b) per-labeler sensitivity and false-clickbait rate from the two-coin Dawid-Skene fit (anonymous, aggregate).
    ../.venv/bin/python paper/scripts/fig_labels.py
"""
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyBboxPatch

from style import ROOT, TEXT, TEXT2, save, setup

setup()
plt.rcParams.update({"font.family": "Ubuntu Sans", "font.size": 8, "axes.titlesize": 8.5,
                     "axes.labelsize": 8})
D = pd.read_csv(ROOT / "data/labeled/labeled_3x_2026-12-30.csv")
P = pd.read_csv(ROOT / "data/labeled/ds_2026-12-30_labelers.csv")[["labeler", "sens", "spec", "labels"]]
P = P[P.labeler.isin(pd.unique(D[["labeler_1", "labeler_2", "labeler_3"]].values.ravel()))]

# diverging ordinal scale: unanimous not -> split -> unanimous clickbait (CVD-checked with validate_palette.js)
RAMP = ["#1f6fd1", "#8fbcf0", "#f4a29c", "#d93a3b"]
v = D.n_clickbait.value_counts().sort_index()
n = int(v.sum())

fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 2.55), gridspec_kw={"width_ratios": [1, 1.05], "wspace": 0.28})

# (a) rounded bars, no y axis: direct labels carry the values
W, top = 0.62, v.max() * 1.22
for x, y, c in zip(v.index, v.values, RAMP):
    a.add_patch(FancyBboxPatch((x - W / 2, 0), W, y, boxstyle=f"round,pad=0,rounding_size=0.07",
                               mutation_aspect=top / 4.2, fc=c, ec="none"))
    a.add_patch(plt.Rectangle((x - W / 2, 0), W, min(y, 60), fc=c, ec="none"))   # square baseline end
    a.text(x, y + top * 0.085, f"{y:,}", ha="center", va="bottom", fontsize=8.5, color=TEXT)
    a.text(x, y + top * 0.025, f"{y / n:.0%}", ha="center", va="bottom", fontsize=7, color=TEXT2)
a.set_xlim(-0.55, 3.55)
a.set_ylim(0, top * 1.08)
a.set_xticks([0, 1, 2, 3], ["0 of 3", "1 of 3", "2 of 3", "3 of 3"])
a.tick_params(axis="x", length=0, pad=3, labelcolor=TEXT)
a.set_yticks([])
for s in ("left", "top", "right"):
    a.spines[s].set_visible(False)
a.spines["bottom"].set_color("#bdbdbd")
a.grid(False)
# majority brackets under the axis
for x0, x1, lab in ((-0.33, 1.33, f"majority not ({v[[0, 1]].sum() / n:.0%})"),
                    (1.67, 3.33, f"majority clickbait ({v[[2, 3]].sum() / n:.0%})")):
    tr = a.get_xaxis_transform()
    a.plot([x0, x0, x1, x1], [-0.115, -0.145, -0.145, -0.115], transform=tr, color="#9e9e9e", lw=0.8, clip_on=False)
    a.text((x0 + x1) / 2, -0.17, lab, transform=tr, ha="center", va="top", fontsize=7, color=TEXT2)
a.set_title("(a) How many of the three labelers said clickbait", loc="left", pad=8)
a.text(0, 0.985, f"n = {n:,} videos; {(v[0] + v[3]) / n:.0%} unanimous", transform=a.transAxes,
       fontsize=7, color=TEXT2, va="top")

# (b) operating points
b.scatter(1 - P.spec, P.sens, s=10 + P.labels / 22, color=RAMP[0], alpha=0.85, edgecolor="white", linewidth=0.9, zorder=3)
b.set_xlim(0, 0.42)
b.set_ylim(0.5, 1.0)
b.set_xlabel("False alarms: share of non-clickbait videos\nthis labeler called clickbait")
b.set_ylabel("Hits: share of clickbait videos\nthis labeler called clickbait")
b.grid(color="#ececec", linewidth=0.6)
for s in ("left", "bottom"):
    b.spines[s].set_color("#bdbdbd")
b.tick_params(length=0, pad=3)
b.set_title(f"(b) How strict each of the {len(P)} labelers was", loc="left", pad=8)
b.annotate("", xy=(0.04, 0.53), xytext=(0.16, 0.66), arrowprops=dict(arrowstyle="-|>", color=TEXT2, lw=0.7))
b.text(0.165, 0.665, "stricter", fontsize=6.5, color=TEXT2, va="bottom", ha="left")
b.annotate("", xy=(0.235, 0.995), xytext=(0.17, 0.955), arrowprops=dict(arrowstyle="-|>", color=TEXT2, lw=0.7))
b.text(0.165, 0.952, "more lenient", fontsize=6.5, color=TEXT2, va="center", ha="right")
for k in (100, 500, 2000):
    b.scatter([], [], s=10 + k / 22, color=RAMP[0], alpha=0.85, edgecolor="white", label=f"{k:,} labels")
b.legend(loc="lower right", fontsize=6.5, handletextpad=0.2, labelspacing=0.8, borderpad=0.2)
save(fig, "labels")
