"""Figure: rubric-classifier learning curve (mean held-out macro-F1 over folds and repeats vs. training size).

From bench/results/decisions_learning_curve.csv. The full-training-set point (about 4,000 videos; its exact size
varies by fold) is pooled into one "all" point per model.
    ../.venv/bin/python paper/scripts/fig_learning_curve.py
"""
import pandas as pd
import matplotlib.pyplot as plt

from style import MARKERS, MODELS, NAMES, RES, SERIES, save, setup

setup()
C = pd.read_csv(RES / "decisions_learning_curve.csv")
C["n"] = C.n_train.where(C.n_train <= 1500, 4000)
fig, ax = plt.subplots(figsize=(5.2, 3.0))
for k, m in enumerate(MODELS):
    g = C[C.model == m].groupby("n").macro_f1.mean()
    ax.plot(g.index, g.values, color=SERIES[k], marker=MARKERS[k], ms=4.5, mec="white", mew=0.6, lw=1.6,
            label=NAMES[m])
ax.set_xscale("log")
ax.set_xticks([100, 250, 500, 1000, 1500, 4000], ["100", "250", "500", "1,000", "1,500", "all\n(~4,000)"])
ax.minorticks_off()
ax.set_xlabel("Training videos for the rubric classifier")
ax.set_ylabel("Held-out macro-F1")
ax.legend(loc="center left", bbox_to_anchor=(1.0, 0.5), fontsize=7.5)
save(fig, "learning_curve")
