"""Assemble what the server needs into release/deploy_bundle/ (then rsync it to /opt/clickbait):
the site code, the rubric, a consistent copy of the labels DB, and only the thumbnails the DB uses
(hard links, no extra disk). Secrets (.env, admin tokens) and other databases are never included."""
import os
import shutil
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "release" / "deploy_bundle"
DB = ROOT / "labeling_site" / "labels.sqlite3"

src = sqlite3.connect(DB)
n, no_summary = src.execute("SELECT COUNT(*), SUM(summary='') FROM items").fetchone()
if no_summary:
    sys.exit(f"{no_summary} of {n} items have no summary yet; import summaries first.")
if os.path.exists(OUT):
    shutil.rmtree(OUT)
(OUT / "labeling_site" / "static").mkdir(parents=True)
for f in ["__init__.py", "app.py", "test_set.csv"]:
    if (ROOT / "labeling_site" / f).exists():
        shutil.copy(ROOT / "labeling_site" / f, OUT / "labeling_site" / f)
for f in (ROOT / "labeling_site" / "static").iterdir():
    shutil.copy(f, OUT / "labeling_site" / "static" / f.name)
(OUT / "docs").mkdir()
shutil.copy(ROOT / "docs" / "RUBRIC_DRAFT.md", OUT / "docs" / "RUBRIC_DRAFT.md")
shutil.copytree(ROOT / "deploy", OUT / "deploy")

dst = sqlite3.connect(OUT / "labeling_site" / "labels.sqlite3")
with dst:
    src.backup(dst)
thumbs = [r[0] for r in dst.execute("SELECT thumb_path FROM items WHERE thumb_path IS NOT NULL")]
dst.close(); src.close()
(OUT / "data" / "thumbnails").mkdir(parents=True)
for t in thumbs:
    os.link(ROOT / t, OUT / t)
print(f"{OUT}: {n} items, {len(thumbs)} thumbnails")
