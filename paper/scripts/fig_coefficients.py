"""Figure: standardized rubric-classifier coefficients (all-data fit) as a features x models heatmap.

Diverging blue <-> gray <-> red scale (red = pushes towards clickbait, matching Fig. 1). Value printed in each cell;
cells whose 95% channel-bootstrap interval spans zero are faded and printed in gray.
From bench/results/decisions_bootstrap.csv (rows coef_std:<feature>).
    ../.venv/bin/python paper/scripts/fig_coefficients.py
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, to_rgb

from style import FEATS, RES, TEXT, TEXT2, save, setup

setup()
plt.rcParams.update({"font.size": 7})
B = pd.read_csv(RES / "decisions_bootstrap.csv")
B = B[B.what.str.startswith("coef_std:")].assign(feat=lambda d: d.what.str[9:])

# models ordered by 5-fold rubric-classifier macro-F1 (Table 2)
MODELS = [("google/gemini-decision-2", "Gemini\nDec. 2"), ("microsoft/microsoft-decision-1.1", "Microsoft\nDec. 1.1"),
          ("liquid/d1.3", "Liquid\nd1.3"), ("openai/gpt-6-luna-decisions", "Luna\nDec."),
          ("typesafe/jev-1.16", "Jev\n1.16"), ("perplexity/pplx-decider-v1.2", "Perplexity\n1.2")]
LABEL = {"thumbnail_content_absent": "content absent", "thumbnail_promise_unmet": "promise unmet",
         "thumbnail_image_fake": "image fake / out of context", "thumbnail_text_misleading": "text misleading",
         "title_false_claim": "false claim", "title_withheld_payoff": "withheld payoff",
         "title_overhyped": "overhyped", "title_bait_and_switch": "bait and switch",
         "sensational_style": "sensational style", "satire_or_comedy": "satire or comedy"}
GROUPS = [("Thumbnail vs. content", FEATS[0:4]), ("Title vs. content", FEATS[4:8]), ("Context", FEATS[8:10])]

cmap = LinearSegmentedColormap.from_list("div", ["#1f6fd1", "#efefef", "#d93a3b"])
VMAX = 0.8
rows, labels, heads = [], [], []
for g, fs in GROUPS:
    heads.append((len(rows), g))
    for f in fs:
        rows.append(f)
        labels.append(LABEL[f])

fig, ax = plt.subplots(figsize=(3.5, 3.9))
gap = 0.45                       # vertical gap before each group header
y, ys = 0.0, []
for i, f in enumerate(rows):
    if any(i == h for h, _ in heads):
        y += gap + (0.55 if i else 0.55)
    ys.append(y)
    y += 1
for j, (m, _) in enumerate(MODELS):
    for f, yy in zip(rows, ys):
        r = B[(B.model == m) & (B.feat == f)].iloc[0]
        sig = (r.ci_low > 0) or (r.ci_high < 0)
        c = np.array(cmap(0.5 + np.clip(r.estimate, -VMAX, VMAX) / (2 * VMAX))[:3])
        if not sig:
            c = 0.35 * c + 0.65 * np.ones(3)
        ax.add_patch(plt.Rectangle((j + 0.04, yy + 0.04), 0.92, 0.92, fc=c, ec="none"))
        dark = sig and abs(r.estimate) > 0.45
        ax.text(j + 0.5, yy + 0.52, f"{r.estimate:+.2f}".replace("-", "−"), ha="center", va="center", fontsize=6.3,
                color="white" if dark else (TEXT if sig else "#9a9a9a"))
for (h, g) in heads:
    ax.annotate(g, xy=(0, ys[h] - 0.25), xycoords=("figure fraction", "data"), xytext=(4, 0), textcoords="offset points",
                ha="left", va="bottom", fontsize=7, color=TEXT2, style="italic")
ax.set_yticks([yy + 0.5 for yy in ys], labels, fontsize=6.8)
ax.set_xticks([j + 0.5 for j in range(len(MODELS))], [n for _, n in MODELS], fontsize=6)
ax.xaxis.tick_top()
ax.tick_params(length=0, pad=2)
ax.set_xlim(0, len(MODELS))
ax.set_ylim(ys[-1] + 1.05, -0.05)
for s in ax.spines.values():
    s.set_visible(False)
ax.grid(False)
# colour key
cax = fig.add_axes([0.42, 0.035, 0.5, 0.018])
grad = np.linspace(-VMAX, VMAX, 256)[None, :]
cax.imshow(grad, aspect="auto", cmap=cmap, extent=[-VMAX, VMAX, 0, 1])
cax.set_yticks([])
cax.set_xticks([-0.8, -0.4, 0, 0.4, 0.8], ["−0.8", "−0.4", "0", "+0.4", "+0.8"], fontsize=6)
cax.tick_params(length=0, pad=1.5)
for s in cax.spines.values():
    s.set_visible(False)
fig.text(0.40, 0.044, "weight", ha="right", va="center", fontsize=6, color=TEXT2)
cax.text(0, -1.9, "towards not clickbait", transform=cax.transAxes, ha="left", va="top", fontsize=6, color=TEXT2)
cax.text(1, -1.9, "towards clickbait", transform=cax.transAxes, ha="right", va="top", fontsize=6, color=TEXT2)
fig.subplots_adjust(left=0.40, right=0.98, top=0.90, bottom=0.10)
save(fig, "coefficients")
