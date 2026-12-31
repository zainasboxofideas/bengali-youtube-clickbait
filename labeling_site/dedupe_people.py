"""One-off (PI, 2026-12-14): for every person holding full links, remove repeats of the same video across their
links (see app.dedupe_person). Repeat labels are moved to duplicate_labels, their slots go back to the pool, and
open links are refilled. Run on the server after a backup:
    /opt/clickbait/venv/bin/python /opt/clickbait/labeling_site/dedupe_people.py [--dry-run]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from labeling_site.app import db, dedupe_person, init_db  # noqa: E402


def main():
    dry = "--dry-run" in sys.argv
    init_db()
    with db() as con:
        con.execute("BEGIN IMMEDIATE")
        keys = [r[0] for r in con.execute("SELECT DISTINCT person_key FROM labelers WHERE kind='full' AND person_key IS NOT NULL")]
        total = {}
        for i, key in enumerate(keys, 1):
            r = dedupe_person(con, key)
            if any(r.values()):
                print(f"person {i}: {r}")
            for k, v in r.items():
                total[k] = total.get(k, 0) + v
        print("total:", total, "people:", len(keys))
        if dry:
            con.rollback()
            print("dry run: rolled back")


if __name__ == "__main__":
    main()
