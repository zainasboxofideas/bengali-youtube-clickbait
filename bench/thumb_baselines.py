"""Thumbnail-only baselines: can the thumbnail alone predict clickbait?

    ../.venv/bin/python bench/thumb_baselines.py [--backbones resnet50 ...]

Linear probe: a frozen ImageNet / vision-language backbone turns each thumbnail into a feature vector (computed once,
cached in bench/results/thumb_features/), and an L2 logistic regression is trained on those features with the same
5 channel-grouped folds as the LLM benchmark (data/splits/folds_v1.csv): train on 4 folds, predict the 5th, so every
video is predicted once by a model that never saw its channel. The L2 strength is chosen by channel-grouped inner CV.
Thumbnails (1280x720) are resized whole to the backbone's square input, without center-cropping, so text near the
edges is kept. No GPU is used.

Outputs: bench/results/thumb_metrics.csv (5-fold and fold-5 metrics, channel-bootstrap 95% CI for macro-F1),
bench/results/thumb_predictions.csv.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import timm
import torch
from PIL import Image
from sklearn.linear_model import LogisticRegressionCV
from sklearn.metrics import f1_score, roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from torchvision import transforms

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "bench/results"
FEAT = RES / "thumb_features"
BACKBONES = {  # short name -> timm model id (pretrained weights from the Hugging Face Hub)
    "resnet50": "resnet50.a1_in1k",
    "efficientnet_b0": "efficientnet_b0.ra_in1k",
    "convnext_tiny": "convnext_tiny.fb_in22k_ft_in1k",
    "clip_vit_b16": "vit_base_patch16_clip_224.openai",
    "siglip_vit_b16": "vit_base_patch16_siglip_224.webli",
}
SEED = 2026


def features(name, ids):
    out, idf = FEAT / f"{name}.npy", FEAT / f"{name}.ids.txt"
    if out.exists() and idf.exists() and idf.read_text().split() == list(ids):
        return np.load(out)   # cache is reused only if it was computed for exactly this video order
    if out.exists():
        print(f"  {name}: cached features do not match the current video list; recomputing", flush=True)
    torch.set_num_threads(12)
    m = timm.create_model(BACKBONES[name], pretrained=True, num_classes=0).eval()
    cfg = timm.data.resolve_data_config({}, model=m)
    tf = transforms.Compose([transforms.Resize(cfg["input_size"][1:]),  # (h, w): whole image, no crop
                             transforms.ToTensor(), transforms.Normalize(cfg["mean"], cfg["std"])])
    X = []
    with torch.inference_mode():
        for i in range(0, len(ids), 32):
            b = torch.stack([tf(Image.open(ROOT / f"data/thumbnails/{v}.jpg").convert("RGB")) for v in ids[i:i + 32]])
            X.append(m(b).float().numpy())
            if i % 640 == 0:
                print(f"  {name}: {i}/{len(ids)}", flush=True)
    X = np.concatenate(X)
    FEAT.mkdir(parents=True, exist_ok=True)
    np.save(out, X)
    idf.write_text("\n".join(ids) + "\n")
    return X


def fit(X, y, g):
    cv = list(GroupKFold(5).split(X, y, g))
    clf = LogisticRegressionCV(Cs=np.logspace(-4, 1, 11), cv=cv, scoring="roc_auc", max_iter=3000)
    return make_pipeline(StandardScaler(), clf).fit(X, y)


def boot_f1(y, pred, g, B=1000):
    rng = np.random.default_rng(SEED)
    u, inv = np.unique(g, return_inverse=True)
    mem = [np.flatnonzero(inv == k) for k in range(len(u))]
    s = [f1_score(y[i], pred[i], average="macro")
         for i in (np.concatenate([mem[k] for k in rng.integers(0, len(u), len(u))]) for _ in range(B))]
    return np.percentile(s, [2.5, 97.5])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backbones", nargs="+", default=list(BACKBONES))
    a = ap.parse_args()
    L = pd.read_csv(ROOT / "data/labeled/labeled_3x_2026-12-30.csv")[["video_id", "channel_id", "label", "unanimous"]]
    F = pd.read_csv(ROOT / "data/splits/folds_v1.csv")[["video_id", "fold"]]
    D = L.merge(F, on="video_id").sort_values("video_id").reset_index(drop=True)
    ids, y, g, fold = D.video_id.tolist(), D.label.to_numpy(), D.channel_id.to_numpy(), D.fold.to_numpy()

    rows, preds = [], []
    for name in a.backbones:
        X = features(name, ids)
        p = np.zeros(len(y))
        for f in range(1, 6):
            tr, te = fold != f, fold == f
            p[te] = fit(X[tr], y[tr], g[tr]).predict_proba(X[te])[:, 1]
        pred = (p >= 0.5).astype(int)
        lo, hi = boot_f1(y, pred, g)
        t5 = fold == 5
        rows.append({"backbone": name, "timm_id": BACKBONES[name], "dim": X.shape[1], "n": len(y),
                     "auc": roc_auc_score(y, p), "macro_f1": f1_score(y, pred, average="macro"),
                     "macro_f1_ci_low": lo, "macro_f1_ci_high": hi, "accuracy": (pred == y).mean(),
                     "pred_clickbait_rate": pred.mean(),
                     "acc_unanimous": (pred == y)[D.unanimous == 1].mean(),
                     "acc_split_2_1": (pred == y)[D.unanimous == 0].mean(),
                     "fold5_auc": roc_auc_score(y[t5], p[t5]),
                     "fold5_macro_f1": f1_score(y[t5], pred[t5], average="macro")})
        preds.append(pd.DataFrame({"video_id": ids, "fold": fold, "backbone": name, "p_clickbait": p.round(4)}))
        print(pd.DataFrame(rows[-1:]).round(3).to_string(index=False), flush=True)

    M = pd.DataFrame(rows)
    old = RES / "thumb_metrics.csv"
    if old.exists():
        M = pd.concat([pd.read_csv(old).query("backbone not in @a.backbones"), M])
    M.to_csv(old, index=False)
    pd.concat(preds).to_csv(RES / f"thumb_predictions_{'_'.join(a.backbones)}.csv", index=False)
    print("\n" + M.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
