"""Figure: decision models, asking directly vs. the rubric classifier (5-fold channel-grouped CV, all videos).

Macro-F1 with 95% channel-bootstrap intervals from bench/results/decisions_bootstrap.csv.
    ../.venv/bin/python paper/scripts/fig_direct_vs_rubric.py
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from style import MARKERS, MODELS, NAMES, RES, SERIES, TEXT2, save, setup

setup()
B = pd.read_csv(RES / "decisions_bootstrap.csv")
METH = [("direct", "Direct (P >= 0.5)"), ("direct_tuned", "Direct, tuned cutoff"),
        ("rubric_any", "Rubric, any feature (no training)"), ("rubric_lr", "Rubric classifier")]
order = sorted(MODELS, key=lambda m: B[(B.model == m) & (B.what == "macro_f1:rubric_lr")].estimate.iloc[0])
fig, ax = plt.subplots(figsize=(6.6, 3.1))
off = np.linspace(-0.27, 0.27, len(METH))
for k, ((meth, lab), o) in enumerate(zip(METH, off)):
    for i, m in enumerate(order):
        r = B[(B.model == m) & (B.what == f"macro_f1:{meth}")].iloc[0]
        ax.plot([r.ci_low, r.ci_high], [i + o, i + o], color=SERIES[k], lw=1.4, solid_capstyle="round")
        ax.plot(r.estimate, i + o, MARKERS[k], color=SERIES[k], ms=5.5, mec="white", mew=0.8,
                label=lab if i == 0 else None)
ax.set_yticks(range(len(order)), [NAMES[m] for m in order])
ax.set_xlabel("Macro-F1 vs. majority label (95% CI, bootstrap over channels)")
ax.set_xlim(0.5, 0.85)
ax.grid(axis="y", visible=False)
ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.2), ncol=2, fontsize=7.5)
save(fig, "direct_vs_rubric")
