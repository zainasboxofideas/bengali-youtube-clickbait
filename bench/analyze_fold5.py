"""Decision vs. generative models on the official test set (fold 5), under one protocol.

    ../.venv/bin/python bench/analyze_fold5.py

Every model, decision (bench/results/decisions/) and generative (bench/results/generative/), is treated identically:
  train  the 250-video training sample (data/splits/generative_train_v1.csv, folds 1-4, stratified by label)
  test   fold 5 (997 videos)
Methods: direct (P >= 0.5), direct_tuned (cutoff chosen on the training sample), rubric_any (any signal feature
>= 0.5), rubric_lr and rubric_lr_nostyle (logistic regression on the rubric probabilities, trained on the training
sample with channel-grouped inner CV for the L2 strength).
Failure policy (docs/DECISIONS.md 2026-12-30): a test video the model did not answer (refusal, content filter,
unparseable output) counts as wrong: predicted label = 1 - truth and probability = 1 - truth. Coverage and
answered-only macro-F1 are reported alongside.
Uncertainty: 95% intervals from a bootstrap over channels of fold 5, including paired differences.
Also: a human reference on fold 5 (one labeler vs. the other two where they agree) and every rubric_lr on the same
items; cost per video (mean usage.cost on fold 5, direct and rubric requests separately).

Writes bench/results/fold5_metrics.csv, fold5_pairs.csv, fold5_predictions.csv.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score, roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_decisions import FEATS, SIGNALS, best_threshold, channel_boot, ci, ece, fit_lr, loo_reference  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "bench/results"
DECISION = ["typesafe/jev-1.16", "google/gemini-decision-2", "openai/gpt-6-luna-decisions", "liquid/d1.3",
            "microsoft/microsoft-decision-1.1", "perplexity/pplx-decider-v1.2"]
GENERATIVE = ["google/gemini-3.1-pro-preview", "google/gemini-3.1-flash-lite", "anthropic/claude-haiku-5.5",
              "openai/gpt-6-luna", "qwen/qwen3-vl-235b-a22b-instruct", "google/gemma-4-31b-it"]
PAIRS = [("openai/gpt-6-luna-decisions", "openai/gpt-6-luna"),
         ("google/gemini-decision-2", "google/gemini-3.1-pro-preview"),
         ("google/gemini-decision-2", "google/gemini-3.1-flash-lite")]
NOSTYLE = [i for i, k in enumerate(FEATS) if k != "sensational_style"]


def load(model, task):
    kind = "decisions" if model in DECISION else "generative"
    p = RES / f"{kind}/{model.replace('/', '__')}__{task}.jsonl"
    ans, cost = {}, {}
    for ln in p.open():
        d = json.loads(ln)
        if d.get("answers") and "error" not in d:
            ans[d["video_id"]] = d["answers"]
            u = d.get("usage") or {}
            cost[d["video_id"]] = d.get("cost_total", u.get("cost")) or 0
    return pd.DataFrame.from_dict(ans, orient="index"), pd.Series(cost, dtype=float)


def main():
    D = pd.read_csv(ROOT / "data/labeled/labeled_3x_2026-12-30.csv")
    D = D.merge(pd.read_csv(ROOT / "data/splits/folds_v1.csv")[["video_id", "fold"]], on="video_id")
    D = D.set_index("video_id", drop=False)
    train_ids = pd.read_csv(ROOT / "data/splits/generative_train_v1.csv").video_id.tolist()
    TR, TE = D.loc[train_ids], D[D.fold == 5].sort_index()
    y, g = TE.label.to_numpy(), TE.channel_id.to_numpy()
    te_ids = TE.index

    loo = loo_reference(TE.reset_index(drop=True))
    rows = [{"model": "human (1 labeler vs other 2)", "kind": "human", "method": "human", "reference": "leave-one-out",
             "n": len(loo), "macro_f1": f1_score(loo.ref, loo.human, average="macro"),
             "accuracy": (loo.ref == loo.human).mean()}]
    preds, pred_store = [], {}

    for model in DECISION + GENERATIVE:
        kind = "decision" if model in DECISION else "generative"
        (dr, dcost), (rb, rcost) = load(model, "direct"), load(model, "rubric")
        rb = rb.reindex(columns=FEATS).dropna()
        dr = dr.dropna(subset=["clickbait"])   # a refusal stored as {"clickbait": null} is unanswered
        # training rows (answered only)
        trd = [v for v in train_ids if v in dr.index]
        trr = [v for v in train_ids if v in rb.index]
        t = best_threshold(D.loc[trd, "label"].to_numpy(), dr.loc[trd, "clickbait"].astype(float).to_numpy())
        m = fit_lr(rb.loc[trr, FEATS].to_numpy(float), D.loc[trr, "label"].to_numpy(), D.loc[trr, "channel_id"].to_numpy())
        m2 = fit_lr(rb.loc[trr, FEATS].to_numpy(float)[:, NOSTYLE], D.loc[trr, "label"].to_numpy(),
                    D.loc[trr, "channel_id"].to_numpy())
        has_d, has_r = te_ids.isin(dr.index), te_ids.isin(rb.index)
        pd_ = np.full(len(y), np.nan)
        pd_[has_d] = dr.loc[te_ids[has_d], "clickbait"].astype(float).to_numpy()
        Xr = np.full((len(y), len(FEATS)), np.nan)
        Xr[has_r] = rb.loc[te_ids[has_r], FEATS].to_numpy(float)
        methods = {
            "direct": (has_d, pd_, pd_ >= 0.5),
            "direct_tuned": (has_d, pd_, pd_ >= t),
            "rubric_any": (has_r, np.nanmax(Xr[:, :len(SIGNALS)], 1) if has_r.any() else pd_,
                           (Xr[:, :len(SIGNALS)] >= 0.5).any(1)),
            "rubric_lr": (has_r, None, None),
            "rubric_lr_nostyle": (has_r, None, None),
        }
        p_lr, p_lr2 = np.full(len(y), np.nan), np.full(len(y), np.nan)
        p_lr[has_r] = m.predict_proba(Xr[has_r])[:, 1]
        p_lr2[has_r] = m2.predict_proba(Xr[has_r][:, NOSTYLE])[:, 1]
        methods["rubric_lr"] = (has_r, p_lr, p_lr >= 0.5)
        methods["rubric_lr_nostyle"] = (has_r, p_lr2, p_lr2 >= 0.5)
        cost = {"cost_per_video_direct": dcost.reindex(te_ids).mean(), "cost_per_video_rubric": rcost.reindex(te_ids).mean()}

        for meth, (ok, p, lab) in methods.items():
            lab = np.where(ok, lab, 1 - y).astype(int)  # failure counts as wrong
            p = np.where(ok, p, 1 - y).astype(float)
            pred_store[(model, meth)] = lab
            bf = channel_boot(g, lambda i: f1_score(y[i], lab[i], average="macro"))
            ba = channel_boot(g, lambda i: roc_auc_score(y[i], p[i]))
            r = {"model": model, "kind": kind, "method": meth, "reference": "majority", "n": len(y),
                 "coverage": ok.mean(), "auc": roc_auc_score(y, p), "auc_ci_low": ci(ba)[0], "auc_ci_high": ci(ba)[1],
                 "macro_f1": f1_score(y, lab, average="macro"), "macro_f1_ci_low": ci(bf)[0],
                 "macro_f1_ci_high": ci(bf)[1], "accuracy": (lab == y).mean(),
                 "macro_f1_answered_only": f1_score(y[ok], lab[ok], average="macro"),
                 "recall_clickbait": (lab[y == 1] == 1).mean(), "recall_not": (lab[y == 0] == 0).mean(),
                 "pred_clickbait_rate": lab.mean(),
                 "ece_answered": ece(y[ok], p[ok]) if meth != "rubric_any" else np.nan,
                 "train_rows": len(trr) if meth.startswith("rubric_lr") else (len(trd) if meth == "direct_tuned" else 0),
                 **cost}
            rows.append(r)
            preds.append(pd.DataFrame({"video_id": te_ids, "model": model, "method": meth, "answered": ok,
                                       "p_clickbait": np.round(p, 4), "pred": lab}))
        # same items as the human leave-one-out reference
        pos = pd.Series(np.arange(len(y)), index=te_ids)
        lp = pred_store[(model, "rubric_lr")][pos.loc[loo.video_id].to_numpy()]
        rows.append({"model": model, "kind": kind, "method": "rubric_lr", "reference": "leave-one-out", "n": len(loo),
                     "macro_f1": f1_score(loo.ref, lp, average="macro"), "accuracy": (loo.ref.to_numpy() == lp).mean()})

    pairs = []
    for model in DECISION + GENERATIVE:
        a, b = pred_store[(model, "rubric_lr")], pred_store[(model, "direct_tuned")]
        pairs.append(("rubric_lr - direct_tuned", model, model, a, b))
    for dm, gm in PAIRS:
        for meth in ("direct_tuned", "rubric_lr"):
            pairs.append((f"decision - generative ({meth})", dm, gm, pred_store[(dm, meth)], pred_store[(gm, meth)]))
    P = []
    for what, m1, m2, a, b in pairs:
        d = channel_boot(g, lambda i: f1_score(y[i], a[i], average="macro") - f1_score(y[i], b[i], average="macro"))
        P.append({"comparison": what, "model_a": m1, "model_b": m2,
                  "diff_macro_f1": f1_score(y, a, average="macro") - f1_score(y, b, average="macro"),
                  "ci_low": ci(d)[0], "ci_high": ci(d)[1]})

    M, P = pd.DataFrame(rows), pd.DataFrame(P)
    M.to_csv(RES / "fold5_metrics.csv", index=False)
    P.to_csv(RES / "fold5_pairs.csv", index=False)
    pd.concat(preds).to_csv(RES / "fold5_predictions.csv", index=False)

    pd.set_option("display.width", 250)
    maj = M[M.reference == "majority"]
    print("== fold 5, all 997 videos, failures counted as wrong ==")
    print(maj[["model", "kind", "method", "coverage", "auc", "macro_f1", "macro_f1_ci_low", "macro_f1_ci_high",
               "macro_f1_answered_only", "pred_clickbait_rate", "ece_answered"]].round(3).to_string(index=False))
    print("\n== cost per video (USD, fold 5) ==")
    print(maj.drop_duplicates("model")[["model", "kind", "cost_per_video_direct", "cost_per_video_rubric"]]
          .round(5).to_string(index=False))
    print("\n== leave-one-out reference on fold 5 (human vs rubric_lr, same items) ==")
    print(M[M.reference == "leave-one-out"][["model", "method", "n", "macro_f1", "accuracy"]].round(3).to_string(index=False))
    print("\n== paired differences in macro-F1 (95% CI, channel bootstrap) ==")
    print(P.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
