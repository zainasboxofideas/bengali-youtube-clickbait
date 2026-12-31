"""Assign every dataset video to one of 5 channel-grouped folds (all videos of a channel share a fold).

    ../.venv/bin/python scripts/make_folds.py data/labeled/labeled_3x_2026-12-30.csv data/splits/folds_v1.csv

Balancing: channels start largest-first in the smallest fold, then a seeded local search moves and swaps channels
to bring fold sizes, clickbait counts and per-category counts close to equal. Fold 5 (the official test set) is
the fold whose clickbait rate is closest to the overall rate. Prints per-fold sizes, clickbait rate and category mix.
"""
import random
import sys
from pathlib import Path

import numpy as np
import pandas as pd

K, SEED = 5, 2026


def main():
    src, out = sys.argv[1], Path(sys.argv[2])
    L = pd.read_csv(src)
    cats = sorted(L.category.unique())
    ch = L.groupby("channel_id").agg(n=("video_id", "size"), cb=("label", "sum"))
    for c in cats:
        ch[c] = L[L.category == c].groupby("channel_id").size()
    ch = ch.fillna(0)
    rng = random.Random(SEED)
    C = ch.index.to_list()
    X = ch.to_numpy(float)                      # per-channel counts: n, cb, categories
    target = X.sum(0) / K
    w = np.r_[4.0, 4.0, np.full(len(cats), 1.0 / len(cats))]
    scale = np.maximum(target, 1.0)

    def cost(load):
        return float((w * ((load - target) / scale) ** 2).sum())

    # start: largest channel first into the currently smallest fold
    f_of = {}
    load = np.zeros((K, X.shape[1]))
    for i in sorted(range(len(C)), key=lambda i: (-X[i, 0], rng.random())):
        f = int(np.argmin(load[:, 0]))
        f_of[i] = f
        load[f] += X[i]
    best = cost(load)
    # local search: random single moves and pairwise swaps, keep if the imbalance drops
    for _ in range(200000):
        i = rng.randrange(len(C))
        fi = f_of[i]
        if rng.random() < 0.5:
            fj = rng.randrange(K)
            if fj == fi:
                continue
            load[fi] -= X[i]; load[fj] += X[i]
            c = cost(load)
            if c < best:
                best, f_of[i] = c, fj
            else:
                load[fi] += X[i]; load[fj] -= X[i]
        else:
            j = rng.randrange(len(C))
            fj = f_of[j]
            if fj == fi:
                continue
            d = X[i] - X[j]
            load[fi] -= d; load[fj] += d
            c = cost(load)
            if c < best:
                best, f_of[i], f_of[j] = c, fj, fi
            else:
                load[fi] += d; load[fj] -= d
    # number folds so that fold 5 (official test) is the one closest to the overall clickbait rate
    rate = load[:, 1] / load[:, 0]
    overall = X[:, 1].sum() / X[:, 0].sum()
    order_f = sorted(range(K), key=lambda f: -abs(rate[f] - overall))
    rename = {f: k + 1 for k, f in enumerate(order_f)}
    assign = {C[i]: rename[f] for i, f in f_of.items()}
    print(f"imbalance cost: {best:.5f}")

    L["fold"] = L.channel_id.map(assign).astype(int)
    out.parent.mkdir(parents=True, exist_ok=True)
    L[["video_id", "channel_id", "fold"]].sort_values(["fold", "video_id"]).to_csv(out, index=False)

    s = L.groupby("fold").agg(videos=("video_id", "size"), channels=("channel_id", "nunique"),
                              clickbait_rate=("label", "mean"), short=("format", lambda x: (x == "short").mean()))
    print(s.round(3).to_string())
    mix = pd.crosstab(L.fold, L.category, normalize="index").round(2)
    print(mix.to_string())
    assert L.groupby("channel_id").fold.nunique().max() == 1
    print("wrote", out)


if __name__ == "__main__":
    main()
