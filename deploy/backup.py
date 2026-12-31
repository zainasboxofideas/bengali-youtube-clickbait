"""Hourly consistent snapshot of the labels DB (safe while the site is running), gzip-compressed.
Keeps the last 48 (2 days). The DB is ~220 MB, mostly item text that compresses well."""
import datetime as dt
import gzip
import shutil
import sqlite3
from pathlib import Path

SRC = Path("/opt/clickbait/labeling_site/labels.sqlite3")
DST = Path("/opt/clickbait/backups")
KEEP = 48
DST.mkdir(exist_ok=True)
stamp = f"{dt.datetime.now(dt.timezone.utc):%Y%m%d-%H%M}"
tmp = DST / f"labels-{stamp}.sqlite3"
src, dst = sqlite3.connect(SRC), sqlite3.connect(tmp)
with dst:
    src.backup(dst)
src.close(); dst.close()
with open(tmp, "rb") as f, gzip.open(f"{tmp}.gz", "wb", compresslevel=6) as g:
    shutil.copyfileobj(f, g)
tmp.unlink()
for old in sorted(DST.glob("labels-*.sqlite3.gz"))[:-KEEP]:
    old.unlink()
