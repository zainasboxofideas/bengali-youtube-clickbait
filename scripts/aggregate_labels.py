"""Aggregate the 3 crowd labels per video with Dawid-Skene (two-coin) and compare with majority vote.

Dawid-Skene estimates, for every labeler, a sensitivity (P(says clickbait | clickbait)) and a specificity
(P(says not | not)), and for every video a posterior P(clickbait), by EM. Unlike majority vote it can weight
a reliable labeler above an unreliable one and correct for a labeler who is systematically strict or loose.

Fitted on the dataset videos and the test (check) videos together. Validated on the test videos, which have an
answer key and many labels each: repeatedly draw 3 labels per test video, aggregate them with majority vote and
with the fitted labeler parameters, and compare accuracy against the answer key.

    ../.venv/bin/python scripts/aggregate_labels.py data/label_backups/labels_<ts>.sqlite3 data/labeled/<date>

Released-only mode (what the paper and the Hugging Face release use): fit on exactly the 15,000 released labels
(5,000 videos x 3), so anyone can reproduce the posterior from the public data. No test-video columns.

    ../.venv/bin/python scripts/aggregate_labels.py --released data/labeled/labels_long_anon_<date>.csv data/labeled/ds_<date>

Writes <out>_aggregated.csv (one row per fully labeled dataset video), <out>_labelers.csv (anonymous codes)
and prints a summary. Labeler codes come from data/label_backups/labeler_codes_*.json (private mapping);
new people get new codes, which are added to that mapping.
"""
import json
import re
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def person(key: str) -> str:
    m = EMAIL.search(key or "")
    return m.group(0) if m else (key or "")


def labeler_codes(L: pd.DataFrame) -> pd.Series:
    """Anonymous code (L01, L02, ...) per row of L (needs person_key and link columns), from the private mapping
    in data/label_backups/labeler_codes_*.json. People not in it yet get new codes, which are saved to it."""
    p = pd.Series([person(k) if k else f"link{l}" for k, l in zip(L.person_key, L.link)], index=L.index)
    codes_path = sorted((ROOT / "data/label_backups").glob("labeler_codes_*.json"))[-1]
    codes = json.load(open(codes_path))
    by_person = {}
    for k, v in codes.items():
        by_person.setdefault(person(k), v)
    nxt = max(int(v[1:]) for v in codes.values()) + 1
    for q in p.unique():
        if q not in by_person:
            by_person[q] = codes[q] = f"L{nxt:02d}"
            nxt += 1
    json.dump(codes, open(codes_path, "w"), indent=1)
    codes_path.chmod(0o600)
    return p.map(by_person)


def dawid_skene(df: pd.DataFrame, iters: int = 200, tol: float = 1e-7, prior: float = 2.0):
    """df: columns item, worker, y (0/1). Returns (posterior P(y=1) per item, sens, spec per worker, prevalence).
    Beta(prior, prior)-style smoothing keeps workers with few labels near 0.5-plus-data."""
    items = {k: i for i, k in enumerate(df["item"].unique())}
    workers = {k: j for j, k in enumerate(df["worker"].unique())}
    ii = df["item"].map(items).to_numpy()
    jj = df["worker"].map(workers).to_numpy()
    y = df["y"].to_numpy().astype(float)
    # init with per-item mean (soft majority)
    t = np.bincount(ii, y, len(items)) / np.bincount(ii, minlength=len(items))
    for _ in range(iters):
        w1, w0 = t[ii], 1 - t[ii]
        sens = (np.bincount(jj, w1 * y, len(workers)) + prior) / (np.bincount(jj, w1, len(workers)) + 2 * prior)
        spec = (np.bincount(jj, w0 * (1 - y), len(workers)) + prior) / (np.bincount(jj, w0, len(workers)) + 2 * prior)
        pi = t.mean()
        l1 = np.log(np.where(y == 1, sens[jj], 1 - sens[jj]))
        l0 = np.log(np.where(y == 0, spec[jj], 1 - spec[jj]))
        a = np.log(pi) + np.bincount(ii, l1, len(items))
        b = np.log(1 - pi) + np.bincount(ii, l0, len(items))
        new = 1 / (1 + np.exp(b - a))
        if np.max(np.abs(new - t)) < tol:
            t = new
            break
        t = new
    inv_i = {i: k for k, i in items.items()}
    inv_w = {j: k for k, j in workers.items()}
    post = pd.Series(t, index=[inv_i[i] for i in range(len(items))])
    par = pd.DataFrame({"sens": sens, "spec": spec}, index=[inv_w[j] for j in range(len(workers))])
    return post, par, pi


def posterior(labels, par, pi):
    """P(clickbait) for one item from (worker, y) pairs under fitted parameters."""
    a, b = np.log(pi), np.log(1 - pi)
    for w, y in labels:
        s, p = par.loc[w, "sens"], par.loc[w, "spec"]
        a += np.log(s if y else 1 - s)
        b += np.log(1 - p if y else p)
    return 1 / (1 + np.exp(b - a))


def released(long_csv, out):
    """Fit Dawid-Skene on the released labels only (long format: video_id, labeler, label)."""
    L = pd.read_csv(long_csv, usecols=["video_id", "labeler", "label"])
    assert len(L) == 15000 and L.video_id.nunique() == 5000 and (L.groupby("video_id").size() == 3).all()
    post, par, pi = dawid_skene(L.rename(columns={"video_id": "item", "labeler": "worker", "label": "y"}))
    agg = L.groupby("video_id").label.sum().rename("n_clickbait").to_frame()
    agg["majority"] = (agg.n_clickbait >= 2).astype(int)
    agg["p_ds"] = post.loc[agg.index].round(4)
    agg["ds_label"] = (agg.p_ds >= 0.5).astype(int)
    agg["changed"] = (agg.ds_label != agg.majority).astype(int)
    agg.reset_index().to_csv(f"{out}_aggregated.csv", index=False)
    cnt = L.groupby("labeler").agg(labels=("label", "size"), cb_rate=("label", "mean"))
    P = par.join(cnt).sort_values("labels", ascending=False)
    P["balanced_acc"] = (P.sens + P.spec) / 2
    P.round(3).to_csv(f"{out}_labelers.csv", index_label="labeler")
    ch = agg[agg.changed == 1]
    print(f"released labels: {len(L)} on {len(agg)} videos, {len(P)} labelers; prevalence (DS): {pi:.3f}")
    print(f"majority clickbait: {agg.majority.mean():.3f}; DS clickbait: {agg.ds_label.mean():.3f}")
    print(f"labels changed by DS: {len(ch)} ({len(ch) / len(agg):.1%}); majority->clickbait "
          f"{int((ch.ds_label == 1).sum())}, majority->not {int((ch.ds_label == 0).sum())}; "
          f"by n_clickbait {ch.n_clickbait.value_counts().sort_index().to_dict()}")


def main():
    if sys.argv[1] == "--released":
        return released(sys.argv[2], sys.argv[3])
    db, out = Path(sys.argv[1]), sys.argv[2]
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    L = pd.read_sql("""SELECT i.video_id, i.in_pool, i.answer_label, lb.person_key, lb.id link, l.label
                       FROM labels l JOIN labelers lb ON lb.id=l.labeler_id JOIN items i ON i.id=l.item_id
                       WHERE lb.kind='full'""", con)
    L["worker"] = labeler_codes(L)

    fit = L.rename(columns={"video_id": "item", "label": "y"})[["item", "worker", "y"]]
    post, par, pi = dawid_skene(fit)

    # ---- dataset videos with 3 labels
    D = L[L.in_pool == 1]
    n = D.groupby("video_id").label.agg(["size", "sum"])
    full = n[n["size"] == 3].index
    agg = pd.DataFrame({"n_clickbait": n.loc[full, "sum"]})
    agg["majority"] = (agg.n_clickbait >= 2).astype(int)
    agg["p_ds"] = post.loc[full].round(4)
    agg["ds_label"] = (agg.p_ds >= 0.5).astype(int)
    agg["changed"] = (agg.ds_label != agg.majority).astype(int)
    agg.index.name = "video_id"
    agg.reset_index().to_csv(f"{out}_aggregated.csv", index=False)

    # ---- labeler parameters, with test-video accuracy for comparison
    C = L[(L.in_pool == 0) & L.answer_label.notna()]
    tv = C.assign(ok=(C.label == C.answer_label)).groupby("worker").agg(test_n=("ok", "size"), test_acc=("ok", "mean"))
    cnt = D.groupby("worker").agg(labels=("label", "size"), cb_rate=("label", "mean"))
    P = par.join(cnt).join(tv).fillna({"test_n": 0}).sort_values("labels", ascending=False)
    P["balanced_acc"] = (P.sens + P.spec) / 2
    P.round(3).to_csv(f"{out}_labelers.csv", index_label="labeler")

    # ---- validation on test videos: 3 random labels each, majority vs DS (fitted params), vs answer key
    rng = np.random.default_rng(0)
    T = C.groupby("video_id")
    key = C.groupby("video_id").answer_label.first()
    res = {"majority": [], "ds": []}
    for _ in range(300):
        mj = ds = tot = 0
        for vid, g in T:
            if len(g) < 3:
                continue
            s = g.sample(3, random_state=int(rng.integers(1 << 31)))
            m = int(s.label.sum() >= 2)
            d = int(posterior(zip(s.worker, s.label), par, pi) >= 0.5)
            mj += m == key[vid]
            ds += d == key[vid]
            tot += 1
        res["majority"].append(mj / tot)
        res["ds"].append(ds / tot)

    print(f"videos with 3 labels: {len(agg)}; prevalence (DS): {pi:.3f}")
    print(f"majority clickbait: {agg.majority.mean():.3f}; DS clickbait: {agg.ds_label.mean():.3f}")
    print(f"labels changed by DS: {agg.changed.sum()} ({agg.changed.mean():.1%}); "
          f"majority->clickbait {int(((agg.changed == 1) & (agg.ds_label == 1)).sum())}, "
          f"majority->not {int(((agg.changed == 1) & (agg.ds_label == 0)).sum())}")
    print("changed by n_clickbait:", agg[agg.changed == 1].n_clickbait.value_counts().sort_index().to_dict())
    print(f"test-video validation ({tot} videos x 300 draws of 3 labels): "
          f"majority {np.mean(res['majority']):.3f} +- {np.std(res['majority']):.3f}, "
          f"DS {np.mean(res['ds']):.3f} +- {np.std(res['ds']):.3f}")
    print(f"corr(DS balanced accuracy, test accuracy) over labelers with >=10 test videos: "
          f"{P[P.test_n >= 10][['balanced_acc', 'test_acc']].corr().iloc[0, 1]:.2f}")
    print(P[P.labels >= 100][["labels", "cb_rate", "sens", "spec", "balanced_acc", "test_n", "test_acc"]].round(2).to_string())


if __name__ == "__main__":
    main()
