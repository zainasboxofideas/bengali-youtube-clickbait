"""Per-category agreement (Table 5) and the error analysis of Section 6 ("What the rubric changes").

Reads data/labeled/labeled_3x_2026-12-30.csv and bench/results/decisions_predictions.csv (written by
analyze_decisions.py). Writes bench/results/category_agreement.csv and prints every number quoted in the text.
    python bench/analyze_categories.py > bench/results/category_analysis.txt
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "bench/results"
BIG = ["religion", "politics_talkshow", "entertainment", "health", "news", "lifestyle_vlog", "sports"]  # >= 150 videos
BEST = "google/gemini-decision-2"

L = pd.read_csv(ROOT / "data/labeled/labeled_3x_2026-12-30.csv").set_index("video_id")
P = pd.read_csv(RES / "decisions_predictions.csv")
R = P[P.method == "rubric_lr"].pivot(index="video_id", columns="model", values="pred")
models = list(R.columns)

# leave-one-labeler-out pairs: labeler i against the other two, where those two agree
rows = []
for v, r in L.iterrows():
    labs = [r.label_1, r.label_2, r.label_3]
    for i in range(3):
        o = [labs[j] for j in range(3) if j != i]
        if o[0] == o[1]:
            rows.append({"category": r.category, "format": r.format, "human": labs[i] == o[0],
                         **{m: R.loc[v, m] == o[0] for m in models}})
H = pd.DataFrame(rows)
H["models"] = H[models].mean(axis=1)

H["grp"] = H.category.where(H.category.isin(BIG), "other")
L["grp"] = L.category.where(L.category.isin(BIG), "other")
out = []
for col in ("grp", "format"):
    g = H.groupby(col)[["human", "models", BEST]].mean()
    v = L.groupby(col).agg(videos=("label", "size"), cb_rate=("label", "mean"), unanimous=("unanimous", "mean"))
    out.append(v.join(g).reset_index().rename(columns={col: "group"}))
allrow = pd.DataFrame([{"group": "all", "videos": len(L), "cb_rate": L.label.mean(), "unanimous": L.unanimous.mean(),
                        **H[["human", "models", BEST]].mean().to_dict()}])
T = pd.concat(out + [allrow]).rename(columns={BEST: "gemini_decision_2"})
T.to_csv(RES / "category_agreement.csv", index=False)
print("== Table 5: agreement with the agreeing other two labelers ==")
print(T.round(3).to_string(index=False))

full = H.groupby("category")[["human", "models"]].mean()
rho = spearmanr(full.human, full.models)
print(f"\nSpearman rho, human vs mean model agreement over {len(full)} categories: {rho.statistic:.3f} (p = {rho.pvalue:.1e})")

# error analysis on unanimous videos, best decision model
G = P[P.model == BEST].pivot(index="video_id", columns="method", values="p_clickbait")
Gl = P[P.model == BEST].pivot(index="video_id", columns="method", values="pred")
D = L.join(G.add_prefix("p_")).join(Gl[["direct_tuned", "rubric_lr"]])
U = D[D.unanimous == 1]
fix = U[(U.direct_tuned != U.label) & (U.rubric_lr == U.label)]
brk = U[(U.direct_tuned == U.label) & (U.rubric_lr != U.label)]
print(f"\n== {BEST}, {len(U)} unanimous videos ==")
print(f"rubric classifier corrects {len(fix)} tuned-direct errors ({int(fix.label.sum())} clickbait, "
      f"{int((fix.label == 0).sum())} not) and introduces {len(brk)}")
fc = [c for c in D.columns if c.startswith("p_feature:")]
print("mean answer probability among corrected videos, by label:")
print(fix.groupby("label")[fc].mean().T.round(2).rename(index=lambda c: c[10:]).to_string())
nright = R.reindex(U.index).eq(U.label, axis=0).sum(axis=1)
allwrong = U[nright == 0]
print(f"\nunanimous videos missed by all {len(models)} rubric classifiers: {len(allwrong)} "
      f"({int((allwrong.label == 0).sum())} not clickbait, {int(allwrong.label.sum())} clickbait)")
print(allwrong.groupby("label").category.value_counts().to_string())
