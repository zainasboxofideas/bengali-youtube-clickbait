"""Figure: standardized coefficients of the rubric classifier (all-data fit), 95% channel-bootstrap intervals.

From bench/results/decisions_bootstrap.csv (rows coef_std:<feature>). One panel per decision model would be six
panels; instead the six models are dodged within each feature row (colour + marker per model).
    ../.venv/bin/python paper/scripts/fig_coefficients.py
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from style import FEATS, MARKERS, MODELS, NAMES, RES, SERIES, TEXT2, save, setup

setup()
B = pd.read_csv(RES / "decisions_bootstrap.csv")
B = B[B.what.str.startswith("coef_std:")].assign(feat=lambda d: d.what.str[9:])
fig, ax = plt.subplots(figsize=(6.6, 5.2))
off = np.linspace(-0.3, 0.3, len(MODELS))
for k, m in enumerate(MODELS):
    for i, f in enumerate(FEATS):
        r = B[(B.model == m) & (B.feat == f)].iloc[0]
        y = i + off[k]
        ax.plot([r.ci_low, r.ci_high], [y, y], color=SERIES[k], lw=1.1, solid_capstyle="round")
        ax.plot(r.estimate, y, MARKERS[k], color=SERIES[k], ms=4.5, mec="white", mew=0.6,
                label=NAMES[m] if i == 0 else None)
ax.axvline(0, color=TEXT2, lw=0.8)
ax.axhspan(7.5, 9.5, color="#f2f2f2", zorder=0)
ax.text(1.18, 8.5, "context\nfeatures", ha="right", va="center", fontsize=7.5, color=TEXT2)
ax.set_yticks(range(len(FEATS)), FEATS, family="DejaVu Sans Mono", fontsize=7.5)
ax.invert_yaxis()
ax.set_xlim(-0.6, 1.2)
ax.set_xlabel("Standardized coefficient (log-odds per SD of feature probability)")
ax.grid(axis="y", visible=False)
ax.legend(loc="upper center", bbox_to_anchor=(0.4, -0.1), ncol=3, fontsize=7.5)
save(fig, "coefficients")
