"""Rebuild the local files the benchmark scripts read, from the Hugging Face release.

    python scripts/export_from_hf.py [--src DIR]      # DIR: a local snapshot of the HF dataset (default: download)

Writes data/labeled/labeled_3x_2026-12-30.csv, data/labeled/ds_2026-12-30_aggregated.csv,
data/labeled/ds_2026-12-30_labelers.csv, the folds (data/splits/folds_v1.csv, data/splits/generative_train_v1.csv),
data/thumbnails/<id>.jpg and data/transcripts/captions/<id>.txt. The repository holds no data; everything comes
from the Hugging Face release.
The column names match what bench/*.py and paper/scripts/*.py expect. Meant for a fresh clone: it refuses to
overwrite existing files under data/ unless --force is given (the authors' own copies hold more columns).
"""
import argparse
import glob
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REPO = "bruteforcebun/bengali-youtube-clickbait-5k"

ap = argparse.ArgumentParser()
ap.add_argument("--src", help="local snapshot of the HF dataset repo")
ap.add_argument("--force", action="store_true", help="overwrite existing files under data/")
a = ap.parse_args()
targets = [ROOT / "data/labeled/labeled_3x_2026-12-30.csv", ROOT / "data/labeled/ds_2026-12-30_aggregated.csv",
           ROOT / "data/labeled/ds_2026-12-30_labelers.csv", ROOT / "data/splits/folds_v1.csv"]
if not a.force and any(t.exists() for t in targets):
    raise SystemExit("data/ already has label or split files; pass --force to overwrite them")
src = Path(a.src) if a.src else None
if src is None:
    from huggingface_hub import snapshot_download
    src = Path(snapshot_download(REPO, repo_type="dataset"))

V = pd.concat(pd.read_parquet(f) for f in sorted(glob.glob(str(src / "data/videos-*.parquet"))))
out = ROOT / "data/labeled"
out.mkdir(parents=True, exist_ok=True)
cols = ["video_id", "title", "channel", "channel_id", "category", "format", "label", "n_clickbait", "unanimous",
        "label_1", "label_2", "label_3", "labeler_1", "labeler_2", "labeler_3", "seconds_1", "seconds_2", "seconds_3",
        "gemini_label"]
V[cols].assign(p_clickbait=V.gemini_p_clickbait).to_csv(out / "labeled_3x_2026-12-30.csv", index=False)
pd.DataFrame({"video_id": V.video_id, "n_clickbait": V.n_clickbait, "majority": V.label,
              "p_ds": V.dawid_skene_p_clickbait, "ds_label": V.dawid_skene_label,
              "changed": (V.dawid_skene_label != V.label).astype(int)}).to_csv(
    out / "ds_2026-12-30_aggregated.csv", index=False)
pd.read_parquet(src / "data/labelers.parquet").rename(columns={"sensitivity": "sens", "specificity": "spec"}).to_csv(
    out / "ds_2026-12-30_labelers.csv", index=False)

splits = ROOT / "data/splits"
splits.mkdir(parents=True, exist_ok=True)
V.sort_values(["fold", "video_id"])[["video_id", "channel_id", "fold"]].to_csv(splits / "folds_v1.csv", index=False)
V[V.generative_train][["video_id", "fold", "label"]].to_csv(splits / "generative_train_v1.csv", index=False)

(ROOT / "data/thumbnails").mkdir(parents=True, exist_ok=True)
(ROOT / "data/transcripts/captions").mkdir(parents=True, exist_ok=True)
for r in V.itertuples():
    (ROOT / f"data/thumbnails/{r.video_id}.jpg").write_bytes(r.thumbnail["bytes"])
    (ROOT / f"data/transcripts/captions/{r.video_id}.txt").write_text(r.transcript, encoding="utf-8")
print(f"wrote {len(V)} videos from {src}")
