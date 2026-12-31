"""Figure: reliability diagrams, direct probability vs. rubric classifier (out-of-fold), per decision model.

From bench/results/decisions_predictions.csv; 10 equal-width bins; reference = majority label.
    ../.venv/bin/python paper/scripts/fig_calibration.py
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from style import MARKERS, MODELS, NAMES, ROOT, RES, SERIES, TEXT2, save, setup

setup()
P = pd.read_csv(RES / "decisions_predictions.csv", usecols=["video_id", "model", "method", "p_clickbait", "answered"])
P = P[P.method.isin(["direct", "rubric_lr"]) & (P.answered == 1)]   # failure-policy substitutes are not predictions
y = pd.read_csv(ROOT / "data/labeled/labeled_3x_2026-12-30.csv", usecols=["video_id", "label"]).set_index("video_id").label
fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.3), sharey=True)
for ax, (meth, title) in zip(axes, [("direct", "(a) Direct question"), ("rubric_lr", "(b) Rubric classifier")]):
    ax.plot([0, 1], [0, 1], color=TEXT2, lw=0.8, ls="--")
    for k, m in enumerate(MODELS):
        d = P[(P.model == m) & (P.method == meth)]
        t = y.loc[d.video_id].to_numpy()
        b = np.minimum((d.p_clickbait.to_numpy() * 10).astype(int), 9)
        xs, ys = [], []
        for j in range(10):
            s = b == j
            if s.sum() >= 20:
                xs.append(d.p_clickbait.to_numpy()[s].mean()); ys.append(t[s].mean())
        ax.plot(xs, ys, color=SERIES[k], marker=MARKERS[k], ms=3.8, mec="white", mew=0.5, lw=1.3,
                label=NAMES[m])
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.set_aspect("equal")
    ax.set_xlabel("Predicted P(clickbait), bin mean")
    ax.set_title(title, loc="left")
axes[0].set_ylabel("Observed clickbait rate")
axes[1].legend(loc="center left", bbox_to_anchor=(1.02, 0.5), fontsize=7.5)
fig.text(0.01, -0.07, "Bins with fewer than 20 videos are not drawn.", fontsize=7, color=TEXT2)
save(fig, "calibration")
