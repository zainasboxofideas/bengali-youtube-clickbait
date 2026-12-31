"""Assemble the raw dataset folder for sharing (e.g. Google Drive).

    python src/make_release.py
-> release/bengali_yt_clickbait_raw_<date>/ with videos.csv, thumbnails/, channels/, docs/, README.md.
Thumbnails are hard-linked (no extra disk space). Nothing secret (.env, caches, labeling DBs) is copied.
"""
import os
import shutil
import sys
from datetime import date
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.common import CONFIG, DATA, ROOT, exclusion_reason, transcript_words  # noqa: E402

COLUMNS = ["video_id", "link", "title", "channel", "category", "format", "release_date", "tags", "hashtags",
           "thumbnail_file", "transcript", "transcript_words", "in_dataset", "exclusion_reason", "metadata"]


def main():
    out = ROOT / "release" / f"bengali_yt_clickbait_raw_{date.today().isoformat()}"
    if out.exists():
        shutil.rmtree(out)
    (out / "thumbnails").mkdir(parents=True)

    v = pd.read_csv(DATA / "videos.csv")

    def transcript(vid):
        p = DATA / "transcripts" / "captions" / f"{vid}.txt"
        return p.read_text(encoding="utf-8").strip() if p.exists() else None

    raw = v.video_id.map(transcript)
    v["exclusion_reason"] = raw.map(exclusion_reason)
    v["in_dataset"] = v.exclusion_reason.isna().astype(int)
    v["transcript"] = raw.where(~raw.isin(["[UNAVAILABLE]", "[NO_SPEECH]"]))
    v["transcript_words"] = v.transcript.map(transcript_words)
    v["thumbnail_file"] = "thumbnails/" + v.video_id + ".jpg"
    for vid in v.video_id:
        os.link(DATA / "thumbnails" / f"{vid}.jpg", out / "thumbnails" / f"{vid}.jpg")
    v[COLUMNS].to_csv(out / "videos.csv", index=False, encoding="utf-8-sig")

    (out / "channels").mkdir()
    for f in ["channels.csv", "seed_channels.csv", "category_overrides.csv", "language_check.csv",
              "channel_candidates.csv"]:
        shutil.copy(CONFIG / f, out / "channels" / f)
    (out / "docs").mkdir()
    for f in ["DECISIONS.md", "RUBRIC_DRAFT.md"]:
        shutil.copy(ROOT / "docs" / f, out / "docs" / f)

    print(out)
    print(v.groupby(["format", "in_dataset"]).size().to_string())
    print(v.exclusion_reason.value_counts().to_string())


if __name__ == "__main__":
    main()
