"""Load scraped videos + transcripts into the labeling database. Safe to re-run: new videos are
added (each gets a fixed random place in the hand-out order), and transcripts are refreshed for items nobody has
labeled yet. Items that someone has already labeled are never changed.

    python labeling_site/import_items.py                      # import everything scraped so far
The fixed test set comes from labeling_site/test_set.csv (make_test_set.py) and is loaded by the app.

Transcripts: YouTube captions (data/transcripts/captions/<id>.txt). Only videos that meet the
dataset inclusion rule are imported: captions exist, >= 20 words, mostly Bengali script
(src.common.exclusion_reason; see docs/DECISIONS.md).
"""
import argparse
import re
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from labeling_site.app import db, init_db, load_test_set, set_order_keys  # noqa: E402
from src.common import DATA, exclusion_reason  # noqa: E402

TAG_RUN = re.compile(r"(\[[^\]\n]{1,30}\])(\s*\1)+")   # "[মিউজিক] [মিউজিক] [মিউজিক]" -> one tag
SPEAKER = re.compile(r"\s*>>\s*")                     # YouTube's speaker-change marker


def clean_transcript(t: str) -> str:
    t = TAG_RUN.sub(r"\1", t)
    t = SPEAKER.sub("\n", t)
    return re.sub(r"[ \t]+", " ", t).strip()


def load_summary(video_id: str) -> str:
    p = DATA / "summaries" / f"{video_id}.txt"
    return p.read_text(encoding="utf-8").strip() if p.exists() else ""


def load_transcript(video_id: str) -> str | None:
    p = DATA / "transcripts" / "captions" / f"{video_id}.txt"
    return p.read_text(encoding="utf-8").strip() if p.exists() else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--videos", default=str(DATA / "videos.csv"))
    args = ap.parse_args()

    init_db()
    videos = pd.read_csv(args.videos)
    if "format" not in videos:
        videos["format"] = "long"
    added = updated = 0
    skipped = {}
    with db() as con:
        labeled = {r["video_id"] for r in con.execute(
            "SELECT DISTINCT i.video_id FROM labels l JOIN items i ON i.id=l.item_id")}
        existing = {r["video_id"] for r in con.execute("SELECT video_id FROM items")}
        for v in videos.itertuples():
            raw = load_transcript(v.video_id)
            reason = exclusion_reason(raw) if raw is not None else "not_checked_yet"
            if reason:
                skipped[reason] = skipped.get(reason, 0) + 1
                continue
            text = clean_transcript(raw)
            thumb = v.thumbnail_path if isinstance(v.thumbnail_path, str) else None
            if v.video_id not in existing:
                con.execute("""INSERT INTO items (video_id, title, transcript, transcript_available, thumb_path, format,
                               summary) VALUES (?, ?, ?, ?, ?, ?, ?)""",
                            (v.video_id, v.title, text, int(bool(raw)), thumb, v.format, load_summary(v.video_id)))
                added += 1
            elif v.video_id not in labeled:
                con.execute("UPDATE items SET title=?, transcript=?, transcript_available=?, thumb_path=?, format=?, "
                            "summary=? WHERE video_id=?",
                            (v.title, text, int(bool(raw)), thumb, v.format, load_summary(v.video_id), v.video_id))
                updated += 1

        set_order_keys(con)
        load_test_set(con)
        total = con.execute("SELECT COUNT(*) n FROM items").fetchone()["n"]
    print(f"added {added}, refreshed {updated}, skipped {skipped}; {total} items in the site")


if __name__ == "__main__":
    main()
