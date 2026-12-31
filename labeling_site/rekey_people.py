"""Recompute labelers.person_key for every full link from its name, then remove any repeats (2026-12-16 fix:
person_key had used the wrong email pattern, so names like "spam: a@b.com" were not matched to a@b.com).
    /opt/clickbait/venv/bin/python /opt/clickbait/labeling_site/rekey_people.py [--dry-run]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from labeling_site.app import db, dedupe_person, person_key  # noqa: E402

dry = "--dry-run" in sys.argv
with db() as con:
    con.execute("BEGIN IMMEDIATE")
    changed = 0
    for r in con.execute("SELECT id, name, person_key FROM labelers WHERE kind='full'").fetchall():
        k = person_key(r["name"])
        if k != r["person_key"]:
            changed += 1
            con.execute("UPDATE labelers SET person_key=? WHERE id=?", (k, r["id"]))
    print("links re-keyed:", changed)
    tot = {}
    for key in [r[0] for r in con.execute("SELECT DISTINCT person_key FROM labelers WHERE kind='full' AND person_key IS NOT NULL")]:
        for k, v in dedupe_person(con, key).items():
            tot[k] = tot.get(k, 0) + v
    print("dedupe:", tot)
    if dry:
        con.rollback()
        print("dry run: rolled back")
