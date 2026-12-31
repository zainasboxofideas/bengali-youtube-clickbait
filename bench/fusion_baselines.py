"""Supervised text + image baselines on frozen embeddings (stage A).

    ../.venv/bin/python bench/fusion_baselines.py [--thumb siglip_vit_b16]

Every row is an L2 logistic regression on standardised frozen features, evaluated with the benchmark's 5
channel-grouped folds (train on 4, predict the 5th; L2 strength by channel-grouped inner CV), exactly as in
bench/thumb_baselines.py. Rows (skipped if their features are not computed yet):

  thumbnail             best thumbnail backbone (by 5-fold AUC in thumb_metrics.csv, or --thumb)
  title_bge / title_banglabert / transcript_bge     unimodal text
  title+thumbnail       the BanClickThumb input setting
  all_concat            thumbnail + title + transcript embeddings concatenated (early fusion)
  all_concat+gap        all_concat plus title-transcript "gap" features from the same encoder (BGE-M3):
                        |u - v|, u * v and cos(u, v), with u = title and v = transcript embedding (as in
                        Sentence-BERT pair classifiers). Our labels define clickbait as a promise-delivery gap,
                        so these features let a linear model see mismatch, not only style.
  late_average          mean of the out-of-fold probabilities of thumbnail, title_bge and transcript_bge

Feature files: bench/results/thumb_features/{backbone}.npy and bench/results/text_features/{encoder}__{field}.npy,
rows in sorted video_id order. BanglaBERT is used without its authors' text normaliser (frozen features only).
Outputs: bench/results/fusion_metrics.csv, bench/results/fusion_predictions.csv.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score, roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
from thumb_baselines import boot_f1, fit  # noqa: E402  same classifier and bootstrap as the thumbnail probes

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "bench/results"


def load(path):
    return np.load(path) if path.exists() else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--thumb", default=None)
    a = ap.parse_args()
    L = pd.read_csv(ROOT / "data/labeled/labeled_3x_2026-12-30.csv")[["video_id", "channel_id", "label", "unanimous"]]
    F = pd.read_csv(ROOT / "data/splits/folds_v1.csv")[["video_id", "fold"]]
    D = L.merge(F, on="video_id").sort_values("video_id").reset_index(drop=True)
    y, g, fold = D.label.to_numpy(), D.channel_id.to_numpy(), D.fold.to_numpy()

    thumb = a.thumb or pd.read_csv(RES / "thumb_metrics.csv").sort_values("auc").backbone.iloc[-1]
    tf = RES / "text_features"
    thumb_ids = RES / f"thumb_features/{thumb}.ids.txt"
    for p in [*tf.glob("*.ids.txt"), *([thumb_ids] if thumb_ids.exists() else [])]:  # all features share row order
        if p.read_text().split() != D.video_id.tolist():
            raise ValueError(f"{p} was computed for a different video list; recompute it")
    if (RES / f"thumb_features/{thumb}.npy").exists() and not thumb_ids.exists():
        raise ValueError(f"thumb_features/{thumb}.npy has no .ids.txt; rerun bench/thumb_baselines.py")
    B = {"thumbnail": load(RES / f"thumb_features/{thumb}.npy"),
         "title_bge": load(tf / "bge_m3__title.npy"),
         "title_banglabert": load(tf / "banglabert__title.npy"),
         "transcript_bge": load(tf / "bge_m3__transcript.npy")}
    if B["title_bge"] is not None and B["transcript_bge"] is not None:
        u, v = B["title_bge"], B["transcript_bge"]
        B["gap"] = np.hstack([np.abs(u - v), u * v, (u * v).sum(1, keepdims=True)])
    rows_def = {
        "thumbnail": ["thumbnail"], "title_bge": ["title_bge"], "title_banglabert": ["title_banglabert"],
        "transcript_bge": ["transcript_bge"], "title+thumbnail": ["title_bge", "thumbnail"],
        "all_concat": ["thumbnail", "title_bge", "transcript_bge"],
        "all_concat+gap": ["thumbnail", "title_bge", "transcript_bge", "gap"],
    }

    rows, preds, oof = [], [], {}
    def report(name, p, blocks):
        pred = (p >= 0.5).astype(int)
        lo, hi = boot_f1(y, pred, g)
        t5 = fold == 5
        rows.append({"model": name, "inputs": "+".join(blocks), "thumb_backbone": thumb, "n": len(y),
                     "auc": roc_auc_score(y, p), "macro_f1": f1_score(y, pred, average="macro"),
                     "macro_f1_ci_low": lo, "macro_f1_ci_high": hi, "accuracy": (pred == y).mean(),
                     "acc_unanimous": (pred == y)[D.unanimous == 1].mean(),
                     "acc_split_2_1": (pred == y)[D.unanimous == 0].mean(),
                     "fold5_auc": roc_auc_score(y[t5], p[t5]),
                     "fold5_macro_f1": f1_score(y[t5], pred[t5], average="macro")})
        preds.append(pd.DataFrame({"video_id": D.video_id, "fold": fold, "model": name, "p_clickbait": p.round(4)}))
        print(pd.DataFrame(rows[-1:]).drop(columns=["inputs"]).round(3).to_string(index=False), flush=True)

    for name, blocks in rows_def.items():
        if any(B.get(b) is None for b in blocks):
            print(f"skip {name}: features not ready ({[b for b in blocks if B.get(b) is None]})")
            continue
        X = np.hstack([B[b] for b in blocks])
        p = np.zeros(len(y))
        for f in range(1, 6):
            tr, te = fold != f, fold == f
            p[te] = fit(X[tr], y[tr], g[tr]).predict_proba(X[te])[:, 1]
        oof[name] = p
        report(name, p, blocks)
    parts = [k for k in ("thumbnail", "title_bge", "transcript_bge") if k in oof]
    if len(parts) == 3:
        report("late_average", np.mean([oof[k] for k in parts], 0), parts)

    pd.DataFrame(rows).to_csv(RES / "fusion_metrics.csv", index=False)
    pd.concat(preds).to_csv(RES / "fusion_predictions.csv", index=False)
    print("\n" + pd.DataFrame(rows).drop(columns=["inputs"]).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
