"""Analyze decision-model results: direct clickbait probability vs. a rubric classifier, 5-fold channel-grouped CV.

    ../.venv/bin/python bench/analyze_decisions.py

Methods, per model:
  direct        P(clickbait) from the single direct question. No training. Label = P >= 0.5.
  direct_tuned  same probability, threshold chosen on the 4 training folds (max macro-F1), applied to the test fold.
  rubric_any    the rubric's own rule, no training: clickbait if any of the 8 signal features has P >= 0.5.
  rubric_lr     logistic regression on the 10 rubric feature probabilities, trained on 4 folds (L2 strength chosen
                by channel-grouped inner CV), predicting the 5th; every video is predicted exactly once.
  rubric_lr_nostyle  the same without the sensational_style feature (does style add information beyond the
                deception features?).
Uncertainty: 95% intervals from a bootstrap over channels (videos of a channel are resampled together), for each
method's macro-F1 and AUC, for the paired difference rubric_lr - direct, and for the standardized coefficients of
the all-data fit.
Reference label: majority of the 3 human labels. Also reported: a human reference (one labeler vs. the other two,
where those two agree) and every method on that same leave-one-out reference, so humans and models are compared on
identical items.

Writes bench/results/: decisions_metrics.csv, decisions_metrics_fold5.csv, decisions_coefficients.csv,
decisions_learning_curve.csv, decisions_bootstrap.csv, decisions_predictions.csv (one row per video and model, with its fold).
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.linear_model import LogisticRegression, LogisticRegressionCV
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.model_selection import GroupKFold

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "bench/results"
SIGNALS = ["thumbnail_content_absent", "thumbnail_promise_unmet", "thumbnail_image_fake", "thumbnail_text_misleading",
           "title_false_claim", "title_withheld_payoff", "title_overhyped", "title_bait_and_switch"]
CONTEXT = ["sensational_style", "satire_or_comedy"]
FEATS = SIGNALS + CONTEXT
RNG = np.random.default_rng(2026)


def load(model, task):
    p = RES / f"decisions/{model.replace('/', '__')}__{task}.jsonl"
    rows = {}
    for ln in p.open():
        d = json.loads(ln)
        if "error" not in d and d.get("answers"):
            rows[d["video_id"]] = d["answers"]
    return pd.DataFrame.from_dict(rows, orient="index")


def ece(y, p, bins=10):
    idx = np.minimum((p * bins).astype(int), bins - 1)
    return sum(abs(y[idx == b].mean() - p[idx == b].mean()) * (idx == b).mean() for b in range(bins) if (idx == b).any())


def metrics(y, pred, p=None):
    out = {"n": len(y), "accuracy": accuracy_score(y, pred), "macro_f1": f1_score(y, pred, average="macro"),
           "f1_clickbait": f1_score(y, pred), "recall_clickbait": (pred[y == 1] == 1).mean(),
           "recall_not": (pred[y == 0] == 0).mean(), "pred_clickbait_rate": pred.mean()}
    if p is not None:
        out["auc"] = roc_auc_score(y, p)
    return out


def best_threshold(y, p):
    grid = np.linspace(0.05, 0.95, 91)
    return grid[int(np.argmax([f1_score(y, (p >= t).astype(int), average="macro") for t in grid]))]


def fit_lr(X, y, groups):
    k = min(5, len(np.unique(groups)))
    splits = list(GroupKFold(k).split(X, y, groups))  # inner CV is channel-grouped too
    m = LogisticRegressionCV(Cs=np.logspace(-3, 2, 11), cv=splits, scoring="neg_log_loss", max_iter=2000)
    m.fit(X, y)
    return m


def channel_boot(groups, stat, B=1000, seed=2026):
    """Bootstrap over channels: stat(idx) on rows of resampled channels; returns the B statistics."""
    rng = np.random.default_rng(seed)
    uniq, inv = np.unique(groups, return_inverse=True)
    members = [np.flatnonzero(inv == g) for g in range(len(uniq))]
    out = []
    for _ in range(B):
        idx = np.concatenate([members[g] for g in rng.integers(0, len(uniq), len(uniq))])
        out.append(stat(idx))
    return np.array(out)


def ci(a):
    return float(np.nanpercentile(a, 2.5)), float(np.nanpercentile(a, 97.5))


def loo_reference(D):
    """Rows (video, held-out position) where the other two labels agree; ref = their label, human = held-out label."""
    out = []
    lab = D[["label_1", "label_2", "label_3"]].to_numpy()
    for i in range(3):
        o = [j for j in range(3) if j != i]
        agree = lab[:, o[0]] == lab[:, o[1]]
        out.append(pd.DataFrame({"video_id": D.video_id[agree].to_numpy(), "ref": lab[agree, o[0]],
                                 "human": lab[agree, i]}))
    return pd.concat(out, ignore_index=True)


def main():
    D = pd.read_csv(ROOT / "data/labeled/labeled_3x_2026-12-30.csv")
    D = D.merge(pd.read_csv(ROOT / "data/splits/folds_v1.csv")[["video_id", "fold"]], on="video_id")
    D = D.merge(pd.read_csv(ROOT / "data/labeled/ds_2026-12-30_aggregated.csv")[["video_id", "p_ds"]], on="video_id")
    D = D.set_index("video_id", drop=False)
    loo = loo_reference(D.reset_index(drop=True))

    models = sorted({p.name.split("__direct")[0].split("__rubric")[0].replace("__", "/")
                     for p in (RES / "decisions").glob("*.jsonl")})
    rows, rows5, coefs, curve, preds, boots = [], [], [], [], [], []
    # human reference
    h = metrics(loo.ref.to_numpy(), loo.human.to_numpy())
    rows.append({"model": "human (1 labeler vs other 2)", "method": "human", "reference": "leave-one-out", **h})

    for model in models:
        dr, rb = load(model, "direct"), load(model, "rubric")
        dr = dr.dropna()   # a refusal stored as {"clickbait": null} counts as unanswered (failure policy)
        ids = D.index[D.index.isin(dr.index) & D.index.isin(rb.index.intersection(rb.dropna().index))]
        cov = {"coverage_direct": D.index.isin(dr.index).mean(), "coverage_rubric": D.index.isin(rb.dropna().index).mean()}
        S = D.loc[ids]
        y = S.label.to_numpy()
        p_dir = dr.loc[ids, "clickbait"].astype(float).to_numpy()
        X = rb.loc[ids, FEATS].astype(float).to_numpy()
        fold = S.fold.to_numpy()

        P = {"direct": p_dir, "direct_tuned": np.zeros(len(ids)), "rubric_lr": np.zeros(len(ids)),
             "rubric_lr_nostyle": np.zeros(len(ids))}
        L = {"direct": (p_dir >= 0.5).astype(int), "direct_tuned": np.zeros(len(ids), int),
             "rubric_any": (X[:, :len(SIGNALS)] >= 0.5).any(1).astype(int), "rubric_lr": np.zeros(len(ids), int),
             "rubric_lr_nostyle": np.zeros(len(ids), int)}
        nostyle = [i for i, k in enumerate(FEATS) if k != "sensational_style"]
        P["rubric_any"] = X[:, :len(SIGNALS)].max(1)
        for f in sorted(np.unique(fold)):  # all 5 folds once the run is complete
            tr, te = fold != f, fold == f
            t = best_threshold(y[tr], p_dir[tr])
            P["direct_tuned"][te] = p_dir[te]
            L["direct_tuned"][te] = (p_dir[te] >= t).astype(int)
            m = fit_lr(X[tr], y[tr], S.channel_id.to_numpy()[tr])
            P["rubric_lr"][te] = m.predict_proba(X[te])[:, 1]
            L["rubric_lr"][te] = (P["rubric_lr"][te] >= 0.5).astype(int)
            m2 = fit_lr(X[tr][:, nostyle], y[tr], S.channel_id.to_numpy()[tr])
            P["rubric_lr_nostyle"][te] = m2.predict_proba(X[te][:, nostyle])[:, 1]
            L["rubric_lr_nostyle"][te] = (P["rubric_lr_nostyle"][te] >= 0.5).astype(int)
            coefs.append({"model": model, "fit": f"fold{f}_out", "intercept": m.intercept_[0], "C": m.C_[0],
                          **dict(zip(FEATS, m.coef_[0])), **{f"sd_{k}": v for k, v in zip(FEATS, X[tr].std(0))}})
            # learning curve: subsample training rows
            for n in (100, 250, 500, 1000, 1500, int(tr.sum())):
                for rep in range(5 if n < tr.sum() else 1):
                    idx = np.flatnonzero(tr)
                    if n < len(idx):
                        idx = RNG.choice(idx, n, replace=False)
                    if len(np.unique(y[idx])) < 2:
                        continue
                    mm = LogisticRegression(C=m.C_[0], max_iter=2000).fit(X[idx], y[idx])
                    pp = mm.predict_proba(X[te])[:, 1]
                    curve.append({"model": model, "test_fold": f, "n_train": n, "rep": rep,
                                  "auc": roc_auc_score(y[te], pp),
                                  "macro_f1": f1_score(y[te], (pp >= 0.5).astype(int), average="macro")})
        full = fit_lr(X, y, S.channel_id.to_numpy())
        coefs.append({"model": model, "fit": "all_folds", "intercept": full.intercept_[0], "C": full.C_[0],
                      **dict(zip(FEATS, full.coef_[0])), **{f"sd_{k}": v for k, v in zip(FEATS, X.std(0))}})

        # bootstrap over channels: coefficients of the all-data fit (fixed C), and method metrics
        g = S.channel_id.to_numpy()
        sd = X.std(0)
        cb = channel_boot(g, lambda i: LogisticRegression(C=full.C_[0], max_iter=2000).fit(X[i], y[i]).coef_[0] * sd,
                          B=300)
        for j, k in enumerate(FEATS):
            lo_, hi_ = ci(cb[:, j])
            boots.append({"model": model, "what": f"coef_std:{k}", "estimate": full.coef_[0][j] * sd[j],
                          "ci_low": lo_, "ci_high": hi_})

        # Failure policy (docs/DECISIONS.md 2026-12-30): every metric below is over all 5,000 videos; a video the
        # model did not answer (either request failed, e.g. a content-filter refusal) counts as wrong:
        # predicted label = 1 - truth, probability = 1 - truth. Coefficients and the learning curve above use
        # answered videos only, and so do the calibration and correlation metrics (ECE, Spearman, Brier), which
        # would otherwise score the substituted 0/1 probabilities as if the model had given them.
        feat_ids, feat_fold = ids, fold
        answered = D.index.isin(ids)
        yf = D.label.to_numpy()
        for meth in list(L):
            pf, lf = (1 - yf).astype(float), 1 - yf
            pf[answered], lf[answered] = P[meth], L[meth]
            P[meth], L[meth] = pf, lf
        S, y, ids, fold, g = D, yf, D.index, D.fold.to_numpy(), D.channel_id.to_numpy()
        cov["coverage_both"] = answered.mean()

        soft = S.n_clickbait.to_numpy() / 3
        lo = loo[loo.video_id.isin(ids)]
        pos = pd.Series(np.arange(len(ids)), index=ids)
        def mf1(l_):
            return lambda i: f1_score(y[i], l_[i], average="macro")
        for meth in ["direct", "direct_tuned", "rubric_any", "rubric_lr", "rubric_lr_nostyle"]:
            p_, l_ = P[meth], L[meth]
            bf = channel_boot(g, mf1(l_))
            ba = channel_boot(g, lambda i, p_=p_: roc_auc_score(y[i], p_[i]))
            boots.append({"model": model, "what": f"macro_f1:{meth}", "estimate": f1_score(y, l_, average="macro"),
                          "ci_low": ci(bf)[0], "ci_high": ci(bf)[1]})
            boots.append({"model": model, "what": f"auc:{meth}", "estimate": roc_auc_score(y, p_),
                          "ci_low": ci(ba)[0], "ci_high": ci(ba)[1]})
            r = {"model": model, "method": meth, "reference": "majority", **cov, **metrics(y, l_, p_),
                 "ece": ece(y[answered], p_[answered]) if meth != "rubric_any" else np.nan,
                 "spearman_vs_votes": spearmanr(p_[answered], soft[answered]).correlation,
                 "brier_vs_dawid_skene": float(np.mean((p_ - S.p_ds.to_numpy())[answered] ** 2)),
                 "acc_unanimous": (l_ == y)[S.unanimous.to_numpy() == 1].mean(),
                 "acc_split_2_1": (l_ == y)[S.unanimous.to_numpy() == 0].mean()}
            rows.append(r)
            lp = l_[pos.loc[lo.video_id].to_numpy()]
            rows.append({"model": model, "method": meth, "reference": "leave-one-out",
                         **metrics(lo.ref.to_numpy(), lp)})
            t5 = fold == 5
            rows5.append({"model": model, "method": meth, **metrics(y[t5], l_[t5], p_[t5])})
            preds.append(pd.DataFrame({"video_id": ids, "fold": fold, "model": model, "method": meth,
                                       "p_clickbait": np.round(p_, 4), "pred": l_,
                                       "answered": answered.astype(int)}))
        for a_, b_ in [("rubric_lr", "direct"), ("rubric_lr", "direct_tuned"), ("rubric_lr", "rubric_lr_nostyle")]:
            d = channel_boot(g, lambda i: f1_score(y[i], L[a_][i], average="macro")
                             - f1_score(y[i], L[b_][i], average="macro"))
            boots.append({"model": model, "what": f"diff_macro_f1:{a_}-{b_}",
                          "estimate": f1_score(y, L[a_], average="macro") - f1_score(y, L[b_], average="macro"),
                          "ci_low": ci(d)[0], "ci_high": ci(d)[1]})
        for k, v in zip(FEATS, X.T):
            preds.append(pd.DataFrame({"video_id": feat_ids, "fold": feat_fold, "model": model, "method": f"feature:{k}",
                                       "p_clickbait": np.round(v, 4), "pred": (v >= 0.5).astype(int)}))

    RES.mkdir(parents=True, exist_ok=True)
    M = pd.DataFrame(rows)
    M.to_csv(RES / "decisions_metrics.csv", index=False)
    pd.DataFrame(rows5).to_csv(RES / "decisions_metrics_fold5.csv", index=False)
    pd.DataFrame(coefs).to_csv(RES / "decisions_coefficients.csv", index=False)
    pd.DataFrame(curve).to_csv(RES / "decisions_learning_curve.csv", index=False)
    pd.DataFrame(boots).to_csv(RES / "decisions_bootstrap.csv", index=False)
    pd.concat(preds).to_csv(RES / "decisions_predictions.csv", index=False)

    pd.set_option("display.width", 220)
    cols = ["model", "method", "n", "auc", "macro_f1", "accuracy", "recall_clickbait", "recall_not",
            "pred_clickbait_rate", "ece", "spearman_vs_votes", "acc_unanimous", "acc_split_2_1"]
    print("== majority reference, 5-fold CV (all videos) ==")
    print(M[M.reference == "majority"][cols].round(3).to_string(index=False))
    print("\n== leave-one-out reference (same items as the human reference) ==")
    print(M[M.reference == "leave-one-out"][["model", "method", "n", "macro_f1", "accuracy"]].round(3).to_string(index=False))
    print("\n== fold 5 (official test set) ==")
    print(pd.DataFrame(rows5)[["model", "method", "n", "auc", "macro_f1", "accuracy"]].round(3).to_string(index=False))
    C = pd.DataFrame(coefs)
    std = C[C.fit != "all_folds"].copy()
    for k in FEATS:
        std[k] = std[k] * std[f"sd_{k}"]
    print("\n== standardized coefficients (coef x feature SD), mean over the 5 CV fits ==")
    print(std.groupby("model")[FEATS].mean().T.round(2).to_string())
    Bt = pd.DataFrame(boots)
    print("\n== bootstrap over channels (95% CI): macro-F1, AUC, paired differences ==")
    print(Bt[~Bt.what.str.startswith("coef")].round(3).to_string(index=False))
    print("\n== standardized coefficients, all-data fit, 95% CI ==")
    print(Bt[Bt.what.str.startswith("coef")].round(2).to_string(index=False))
    print("\n== learning curve: mean test macro-F1 by training size ==")
    print(pd.DataFrame(curve).groupby(["model", "n_train"]).macro_f1.mean().unstack().round(3).to_string())


if __name__ == "__main__":
    main()
