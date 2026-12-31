"""Build the Hugging Face release folder (parquet + dataset card) from the labeled files.

    ../.venv/bin/python scripts/build_hf_release.py 2026-12-30

Reads data/labeled/{labeled_3x,labels_long_anon,ds_*_aggregated,ds_*_labelers}_<date>.csv, the video metadata
(data/videos.csv), thumbnails (data/thumbnails) and captions (data/transcripts/captions). Writes release/hf_<date>/ with:
  data/videos-*.parquet      5,000 videos: metadata, thumbnail image, transcript, AI summary, 3 labels, aggregated labels
  data/annotations.parquet   one row per crowd label (anonymous labeler code)
  data/labelers.parquet      per-labeler Dawid-Skene sensitivity / specificity
  README.md                  dataset card (copied from release/hf_card.md)
Nothing here holds labeler names or emails, or the internal check videos used for quality control.
"""
import json
import shutil
import sqlite3
import sys
from pathlib import Path

import pandas as pd
from datasets import Dataset, Features, Image, Value

ROOT = Path(__file__).resolve().parent.parent
SHARD_ROWS = 1250  # ~225 MB per videos shard


def media(ids):
    thumbs, texts = [], []
    for v in ids:
        thumbs.append({"bytes": (ROOT / f"data/thumbnails/{v}.jpg").read_bytes(), "path": f"{v}.jpg"})
        texts.append((ROOT / f"data/transcripts/captions/{v}.txt").read_text(encoding="utf-8").strip())
    return thumbs, texts


def yt_meta(ids):
    v = pd.read_csv(ROOT / "data/videos.csv", usecols=["video_id", "link", "tags", "hashtags", "metadata"])
    v = v[v.video_id.isin(ids)].drop_duplicates("video_id").set_index("video_id")
    m = v.metadata.map(json.loads)
    out = pd.DataFrame(index=v.index)
    out["url"] = v.link
    out["published_at"] = m.map(lambda d: d.get("published_at"))
    out["duration_sec"] = m.map(lambda d: d.get("duration_sec"))
    for k in ["view_count", "like_count", "comment_count", "channel_subscribers"]:
        out[k] = m.map(lambda d, k=k: d.get(k)).astype("Int64")
    out["description"] = m.map(lambda d: d.get("description") or "")
    out["tags"] = v.tags.map(lambda s: json.loads(s) if isinstance(s, str) and s.startswith("[") else [])
    out["hashtags"] = v.hashtags.fillna("")
    return out


def summaries(ids):
    """The AI summary each video was shown with on the labeling site, from the latest label backup."""
    db = sorted((ROOT / "data/label_backups").glob("labels_*.sqlite3"))[-1]
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    s = pd.read_sql("SELECT video_id, summary FROM items", con).drop_duplicates("video_id").set_index("video_id")
    return s.summary.reindex(list(ids)).to_numpy()


def save(df, path, features=None):
    Dataset.from_pandas(df, preserve_index=False, features=features).to_parquet(str(path))


def main():
    date = sys.argv[1]
    lab = ROOT / "data/labeled"
    out = ROOT / f"release/hf_{date}"
    (out / "data").mkdir(parents=True, exist_ok=True)

    L = pd.read_csv(lab / f"labeled_3x_{date}.csv")
    ds = pd.read_csv(lab / f"ds_{date}_aggregated.csv")[["video_id", "p_ds", "ds_label"]]
    V = L.merge(ds, on="video_id", how="left").merge(yt_meta(L.video_id), left_on="video_id", right_index=True)
    assert len(V) == 5000 and V.p_ds.notna().all() and V.url.notna().all()
    V = V.rename(columns={"p_ds": "dawid_skene_p_clickbait", "ds_label": "dawid_skene_label",
                          "p_clickbait": "gemini_p_clickbait"})
    for i in (1, 2, 3):
        V[f"label_{i}"] = V[f"label_{i}"].astype(int)
        V[f"seconds_{i}"] = V[f"seconds_{i}"].round(1)
    cols = ["video_id", "url", "title", "channel", "channel_id", "category", "format", "published_at",
            "duration_sec", "view_count", "like_count", "comment_count", "channel_subscribers", "description",
            "tags", "hashtags", "thumbnail", "transcript", "summary",
            "label", "n_clickbait", "unanimous", "dawid_skene_p_clickbait", "dawid_skene_label",
            "label_1", "label_2", "label_3", "labeler_1", "labeler_2", "labeler_3",
            "seconds_1", "seconds_2", "seconds_3", "gemini_label", "gemini_p_clickbait", "fold", "generative_train"]
    F = pd.read_csv(ROOT / "data/splits/folds_v1.csv")[["video_id", "fold"]]
    G = set(pd.read_csv(ROOT / "data/splits/generative_train_v1.csv").video_id)
    V = V.merge(F, on="video_id", how="left").assign(generative_train=lambda d: d.video_id.isin(G))
    assert V.fold.notna().all() and V.generative_train.sum() == 250
    V = V.sort_values("video_id").reset_index(drop=True)
    n = (len(V) + SHARD_ROWS - 1) // SHARD_ROWS
    for s in range(n):
        part = V.iloc[s * SHARD_ROWS:(s + 1) * SHARD_ROWS].copy()
        part["thumbnail"], part["transcript"] = media(part.video_id)
        part["summary"] = summaries(part.video_id)
        ds_part = Dataset.from_pandas(part[cols], preserve_index=False).cast_column("thumbnail", Image())
        ds_part.to_parquet(str(out / f"data/videos-{s:05d}-of-{n:05d}.parquet"))
        print(f"videos shard {s + 1}/{n}: {len(part)} rows")

    A = pd.read_csv(lab / f"labels_long_anon_{date}.csv")
    A["seconds"] = A.seconds.round(1)
    save(A, out / "data/annotations.parquet")

    P = pd.read_csv(lab / f"ds_{date}_labelers.csv").rename(columns={"sens": "sensitivity", "spec": "specificity"})
    P = P.drop(columns=["test_n", "test_acc"], errors="ignore")  # scores on the internal check videos, which are not released
    save(P, out / "data/labelers.parquet")

    shutil.copy(ROOT / "release/hf_card.md", out / "README.md")
    print(f"annotations {len(A)}, labelers {len(P)} -> {out}")


if __name__ == "__main__":
    main()
