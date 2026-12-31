"""Figure: standardized rubric-classifier coefficients (all-data fit) as a features x models heatmap.

Red-yellow-blue scale (red = a yes pushes towards clickbait), white cell borders, value in each cell; cells whose
95% channel-bootstrap interval spans zero are faded and their value is printed in gray.
From bench/results/decisions_bootstrap.csv (rows coef_std:<feature>).
    ../.venv/bin/python paper/scripts/fig_coefficients.py
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import TwoSlopeNorm

from style import FEATS, RES, save, setup

setup()
B = pd.read_csv(RES / "decisions_bootstrap.csv")
B = B[B.what.str.startswith("coef_std:")].assign(feat=lambda d: d.what.str[9:])
MODELS = [("google/gemini-decision-2", "Gemini Decision 2"), ("microsoft/microsoft-decision-1.1", "Microsoft Decision 1.1"),
          ("liquid/d1.3", "Liquid d1.3"), ("openai/gpt-6-luna-decisions", "GPT-6 Luna Decisions"),
          ("typesafe/jev-1.16", "Jev 1.16"), ("perplexity/pplx-decider-v1.2", "Perplexity decider 1.2")]
LABEL = {"thumbnail_content_absent": "Thumbnail: content absent", "thumbnail_promise_unmet": "Thumbnail: promise unmet",
         "thumbnail_image_fake": "Thumbnail: image fake", "thumbnail_text_misleading": "Thumbnail: text misleading",
         "title_false_claim": "Title: false claim", "title_withheld_payoff": "Title: withheld payoff",
         "title_overhyped": "Title: overhyped", "title_bait_and_switch": "Title: bait and switch",
         "sensational_style": "Context: sensational style", "satire_or_comedy": "Context: satire or comedy"}

est = B.pivot(index="feat", columns="model", values="estimate").loc[FEATS, [m for m, _ in MODELS]]
lo = B.pivot(index="feat", columns="model", values="ci_low").loc[FEATS, [m for m, _ in MODELS]]
hi = B.pivot(index="feat", columns="model", values="ci_high").loc[FEATS, [m for m, _ in MODELS]]
sig = (lo > 0) | (hi < 0)

cmap = plt.get_cmap("RdYlBu_r")
norm = TwoSlopeNorm(vmin=-0.8, vcenter=0, vmax=0.8)
rgba = cmap(norm(est.values))
rgba[~sig.values] = 0.35 * rgba[~sig.values] + 0.65          # fade toward white when not significant

fig, ax = plt.subplots(figsize=(4.6, 3.3))
ax.imshow(rgba, aspect="auto")
ax.set_xticks(np.arange(len(MODELS)), [n for _, n in MODELS], rotation=35, ha="right")
ax.set_yticks(np.arange(len(FEATS)), [LABEL[f] for f in FEATS])
ax.set_xticks(np.arange(len(MODELS) + 1) - 0.5, minor=True)
ax.set_yticks(np.arange(len(FEATS) + 1) - 0.5, minor=True)
ax.grid(which="minor", color="white", linewidth=1.2, linestyle="-")
ax.grid(which="major", visible=False)
ax.tick_params(which="both", length=0)
for s in ax.spines.values():
    s.set_visible(False)
for i in range(len(FEATS)):
    for j in range(len(MODELS)):
        v = est.values[i, j]
        ax.text(j, i, f"{v:+.2f}", ha="center", va="center", fontsize=6,
                color=("white" if sig.values[i, j] and abs(v) > 0.55 else "#222222") if sig.values[i, j] else "#8a8a8a")
sm = plt.cm.ScalarMappable(norm=norm, cmap=cmap)
cb = fig.colorbar(sm, ax=ax, fraction=0.05, pad=0.03, ticks=[-0.8, -0.4, 0, 0.4, 0.8])
cb.outline.set_visible(False)
cb.ax.tick_params(length=0, labelsize=6)
cb.set_label("Weight (towards clickbait \u2192)", fontsize=6.5)
save(fig, "coefficients")
