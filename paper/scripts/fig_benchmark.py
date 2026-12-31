"""Figure: macro-F1 of all twelve LLMs on fold 5, tuned direct question vs rubric classifier (bench/results/fold5_metrics.csv)."""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from style import FIG, RES, TEXT, TEXT2, save, setup

setup()
LIGHT, DARK = "#8fbcf0", "#1f6fd1"
SUPERVISED = pd.read_csv(RES / "fusion_metrics.csv").set_index("model").loc["all_concat", "fold5_macro_f1"]
NAMES = {"typesafe/jev-1.16": "Jev 1.16", "google/gemini-decision-2": "Gemini Decision 2",
         "openai/gpt-6-luna-decisions": "GPT-6 Luna Decisions", "liquid/d1.3": "Liquid d1.3",
         "microsoft/microsoft-decision-1.1": "Microsoft Decision 1.1", "perplexity/pplx-decider-v1.2": "Perplexity decider 1.2",
         "google/gemini-3.1-pro-preview": "Gemini 3.1 Pro", "google/gemini-3.1-flash-lite": "Gemini 3.1 Flash-Lite",
         "anthropic/claude-haiku-5.5": "Claude Haiku 5.5", "openai/gpt-6-luna": "GPT-6 Luna",
         "qwen/qwen3-vl-235b-a22b-instruct": "Qwen3-VL 235B", "google/gemma-4-31b-it": "Gemma 4 31B"}

M = pd.read_csv(RES / "fold5_metrics.csv")
M = M[M.reference == "majority"]
rub = M[M.method == "rubric_lr"].set_index("model")
tun = M[M.method == "direct_tuned"].set_index("model").macro_f1

fig, axes = plt.subplots(1, 2, figsize=(6.8, 2.8), gridspec_kw={"wspace": 0.7})
H = 0.36
for ax, kind, title in zip(axes, ["decision", "generative"], ["Decision models", "Generative multimodal LLMs"]):
    r = rub[rub.kind == kind].sort_values("macro_f1")
    y = np.arange(len(r))
    ax.barh(y + H / 2 + 0.02, tun[r.index] - 0.5, H, left=0.5, color=LIGHT, label="Asked directly (tuned cutoff)")
    ax.barh(y - H / 2 - 0.02, r.macro_f1 - 0.5, H, left=0.5, color=DARK, label="Rubric classifier")
    ax.errorbar(r.macro_f1, y - H / 2 - 0.02, xerr=[r.macro_f1 - r.macro_f1_ci_low, r.macro_f1_ci_high - r.macro_f1],
                fmt="none", ecolor=TEXT, elinewidth=0.7, capsize=1.5, capthick=0.7)
    for yi, v in zip(y, r.macro_f1):
        ax.text(0.505, yi - H / 2 - 0.02, f"{v:.3f}", va="center", ha="left", fontsize=7, color="white")
    ax.set_yticks(y, [NAMES[m] for m in r.index], fontsize=8)
    ax.tick_params(axis="y", length=0)
    ax.axvline(SUPERVISED, color=TEXT2, lw=0.8, ls=(0, (3, 2)))
    ax.set_title(title, loc="left", fontsize=9, pad=6, x=-0.02)
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0.5, 0.9)
for ax in axes:
    ax.set_xlabel("Macro-F1 on the test fold", fontsize=8)
    ax.tick_params(axis="x", labelsize=8)
    ax.set_ylim(-0.6, 6.0)
    ax.text(SUPERVISED, 5.95, "best supervised", fontsize=7, color=TEXT2, ha="center", va="top",
            bbox=dict(facecolor="white", edgecolor="none", pad=0.6))
h, l = axes[0].get_legend_handles_labels()
fig.legend(h[::-1], l[::-1], loc="lower center", bbox_to_anchor=(0.5, 0.98), ncol=3, fontsize=8, handlelength=1.2,
           columnspacing=1.5)
save(fig, "benchmark")
