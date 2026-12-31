"""Figure: macro-F1 of all twelve LLMs on fold 5 (rubric classifier bars with 95% intervals; tuned direct question as
markers). Reads bench/results/fold5_metrics.csv and bench/results/fusion_metrics.csv."""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from style import BAR, BAR_EDGE, RES, save, setup

setup()
NAMES = {"typesafe/jev-1.16": "Jev 1.16", "google/gemini-decision-2": "Gemini Decision 2",
         "openai/gpt-6-luna-decisions": "GPT-6 Luna Decisions", "liquid/d1.3": "Liquid d1.3",
         "microsoft/microsoft-decision-1.1": "Microsoft Decision 1.1", "perplexity/pplx-decider-v1.2": "Perplexity decider 1.2",
         "google/gemini-3.1-pro-preview": "Gemini 3.1 Pro", "google/gemini-3.1-flash-lite": "Gemini 3.1 Flash-Lite",
         "anthropic/claude-haiku-5.5": "Claude Haiku 5.5", "openai/gpt-6-luna": "GPT-6 Luna",
         "qwen/qwen3-vl-235b-a22b-instruct": "Qwen3-VL 235B", "google/gemma-4-31b-it": "Gemma 4 31B"}
SUPERVISED = pd.read_csv(RES / "fusion_metrics.csv").set_index("model").loc["all_concat", "fold5_macro_f1"]

M = pd.read_csv(RES / "fold5_metrics.csv")
M = M[M.reference == "majority"]
r = M[M.method == "rubric_lr"].set_index("model").sort_values("macro_f1")
tuned = M[M.method == "direct_tuned"].set_index("model").macro_f1[r.index]
labels = [f"{NAMES[m]} ({k})" for m, k in zip(r.index, r.kind)]

fig, ax = plt.subplots(figsize=(5.2, 3.3))
y = np.arange(len(r))
ax.barh(y, r.macro_f1, height=0.72, color=BAR, edgecolor=BAR_EDGE, linewidth=0.5, label="Rubric classifier")
ax.errorbar(r.macro_f1, y, xerr=[r.macro_f1 - r.macro_f1_ci_low, r.macro_f1_ci_high - r.macro_f1],
            fmt="none", ecolor="black", elinewidth=0.9, capsize=0)
ax.scatter(tuned, y, marker="D", s=11, color="#d1603d", edgecolor="white", linewidth=0.4, zorder=3,
           label="Asked directly (tuned cutoff)")
ax.axvline(SUPERVISED, color="#555555", lw=0.8, ls="--", zorder=1, label="Best supervised baseline")
ax.set_yticks(y, labels)
ax.set_xlim(0.5, 0.9)
ax.set_xlabel("Macro-F1 on the test fold")
ax.grid(axis="y", visible=False)
ax.tick_params(axis="y", length=0)
ax.set_xticks([0.5, 0.6, 0.7, 0.8, 0.9])
ax.legend(loc="lower center", bbox_to_anchor=(0.4, 1.0), ncol=3, handlelength=1.4, columnspacing=1.2)
save(fig, "benchmark")
