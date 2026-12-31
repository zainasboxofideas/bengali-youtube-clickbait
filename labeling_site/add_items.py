"""Add videos to the labeling database from a JSON-lines file (one item per line: video_id, title, transcript,
summary, format, thumb_path), for a server that has no scraped data on disk. Videos already present are left as
they are. Then reloads the final pool (final_pool.csv).

    python labeling_site/add_items.py items.jsonl
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from labeling_site.app import db, init_db, load_final_pool, set_order_keys  # noqa: E402


def main(path: str):
    rows = [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]
    with db() as con:
        con.execute("BEGIN IMMEDIATE")
        have = {r[0] for r in con.execute("SELECT video_id FROM items")}
        new = [r for r in rows if r["video_id"] not in have]
        con.executemany("""INSERT INTO items (video_id, title, transcript, transcript_available, thumb_path, format,
                           summary) VALUES (?, ?, ?, 1, ?, ?, ?)""",
                        [(r["video_id"], r["title"], r["transcript"], r["thumb_path"], r["format"], r["summary"])
                         for r in new])
        set_order_keys(con)
        load_final_pool(con)
        n_pool = con.execute("SELECT COUNT(*), SUM(gemini_label) FROM items WHERE in_pool=1").fetchone()
    print(f"added {len(new)} of {len(rows)}; pool {n_pool[0]} items, {n_pool[1]} Gemini clickbait")


if __name__ == "__main__":
    main(sys.argv[1])
