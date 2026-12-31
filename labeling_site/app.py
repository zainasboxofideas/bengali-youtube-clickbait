"""Clickbait labeling site: one item at a time, no going back, server-enforced.

Run locally:
    ADMIN_TOKEN=change-me ../.venv/bin/uvicorn labeling_site.app:app --port 8000
then open http://localhost:8000/admin?token=change-me and create links.

Two kinds of labeling link (PI, 2026-12-03):
- Test link: one shareable link that many people open (PI, 2026-12-08). Each of the 10 test links has its own
  question set of TEST_SIZE videos (labeling_site/test_set.csv: 100 videos split into 10 sets with no overlap,
  1-2 clickbait each by the answer key, answer_label). Each person first gives an email, which starts their own
  *attempt* on that link's set, in the set's fixed order, scored against answer_label. One email, one attempt
  per test link; giving the same email again on the same link continues an unfinished attempt. Set 11 is the
  final test (PI, 2026-12-11): 100 videos, all clickbait by the answer key. Test
  links are never marked done. Full links don't ask for an email: a person who passes the test later gets a
  full link.
- Full link: created with a number of items N. The site immediately reserves N items for it from the pool,
  which holds LABELS_PER_ITEM label slots per dataset item (3 x |data|): it takes the items, in one fixed
  random order, that still have a free slot, so items are filled up to 3 labels in random order and a
  link never gets the same item twice. Marking a link done gives its unlabeled items back to the pool.
  Every full link also gets CHECK_ITEMS videos from the 100-video test set (PI, 2026-12-12), mixed in at random
  positions among its first CHECK_WINDOW items and scored against answer_label, to see how each person does on
  that slice. Check videos are not in the pool: they use no pool slots and are left out of pool counts and
  agreement; in the export they are the full-link rows with in_pool 0.
A full link is created for one person (PI, 2026-12-14): the admin gives their email or name, stored as
labelers.person_key (an email found in the name, else the name, lower-cased). A new link never gets a video
that the same person's other links already hold, so a video's 3 labels come from 3 different people. Naming
or renaming a link applies the same rule: dedupe_person() removes repeats and refills open links from the pool.
A repeat label already given is moved to duplicate_labels (kept, not counted) and its slot goes back to the pool.

Rules (all enforced on the server, not just in the browser):
- A labeler only ever receives their *current* item. No endpoint returns any other item, past or future.
- A label can be submitted only for the current item, exactly once, and never changed.
- Time on item is measured on the server, from when the item was first served to submission.
- A link only ever sees the items reserved for it, in their fixed order.
"""
import csv
import datetime as dt
import os
import random
import re
import secrets
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DB_PATH = Path(os.environ.get("LABEL_DB", HERE / "labels.sqlite3"))
RUBRIC_PATHS = {"bn": ROOT / "docs" / "RUBRIC_BN.md", "en": ROOT / "docs" / "RUBRIC.md"}   # labeler-facing v1.0
TEST_SET_PATH = HERE / "test_set.csv"
COMBINED_SET_PATH = HERE / "test_set_combined.csv"
FINAL_POOL_PATH = HERE / "final_pool.csv"   # final dataset (PI, 2026-12-12): 5,000 videos, Gemini 2,500 clickbait : 2,500 not;
                                           # full-run links draw only from these   # set 11: all 100 videos of sets 1-10, shuffled (PI, 2026-12-11)
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "")
LABELS_PER_ITEM = 3     # full run: independent labels per item
AVG_TIME_CAP = 120      # admin 'Avg time': each item counts at most 2 min, so a tab left open doesn't inflate it (PI, 2026-12-14)
CHECK_ITEMS = 5         # test-set videos mixed into every full link, scored against answer_label
CHECK_WINDOW = 50       # ... placed at random among the link's first CHECK_WINDOW items
TEST_SIZE = 10          # test run: items per test link (fixed in test_set.csv)

SCHEMA = """
CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY,
    video_id TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    transcript TEXT NOT NULL,           -- cleaned for display; '' if unavailable
    transcript_available INTEGER NOT NULL,
    summary TEXT NOT NULL DEFAULT '',   -- AI summary of the transcript (Bengali); '' if none
    thumb_path TEXT,
    format TEXT NOT NULL,               -- 'long' | 'short'
    is_pilot INTEGER NOT NULL DEFAULT 0,   -- legacy; unused
    gold_label INTEGER,                    -- legacy; unused
    order_key INTEGER,                  -- fixed random order in which the pool hands items out
    test_set INTEGER,                   -- question set (1..10) if a test item, else NULL
    test_position INTEGER,              -- position within its question set
    gemini_label INTEGER,               -- Gemini pre-screen label (test-set items only)
    answer_label INTEGER,               -- answer key for the current test set (test_set.csv)
    in_pool INTEGER NOT NULL DEFAULT 0  -- 1 if in the final dataset (final_pool.csv): full-run links draw only these
);
CREATE TABLE IF NOT EXISTS labelers (    -- one row per link, and one per test attempt
    id INTEGER PRIMARY KEY AUTOINCREMENT,   -- never reused, so a new link can't inherit old rows
    name TEXT NOT NULL DEFAULT '',      -- '' until the admin names it
    token TEXT UNIQUE NOT NULL,
    kind TEXT NOT NULL,                 -- 'test' | 'full'
    status TEXT NOT NULL DEFAULT 'open',   -- 'open' | 'done' (closed, unlabeled items released) | 'discarded' (closed, every label set aside and all items released)
    email TEXT,                         -- test attempts: given by the labeler before the first item (lower-case)
    link_id INTEGER,                    -- test attempts: the test link it was started from; NULL for links
    test_set INTEGER,                   -- test links: the question set this link serves
    created_at TEXT NOT NULL,
    done_at TEXT,
    person_key TEXT                     -- full links: who holds it (email, else name; lower-case); NULL if unnamed
);
CREATE TABLE IF NOT EXISTS assignments (   -- items reserved for a link, in the order it gets them
    labeler_id INTEGER NOT NULL,
    item_id INTEGER NOT NULL,
    position INTEGER NOT NULL,
    PRIMARY KEY (labeler_id, item_id)
);
CREATE TABLE IF NOT EXISTS serves (        -- first time an item was shown to a link
    labeler_id INTEGER NOT NULL,
    item_id INTEGER NOT NULL,
    served_at TEXT NOT NULL,
    PRIMARY KEY (labeler_id, item_id)
);
CREATE TABLE IF NOT EXISTS labels (
    labeler_id INTEGER NOT NULL,
    item_id INTEGER NOT NULL,
    a TEXT, b TEXT, c TEXT, d TEXT,     -- legacy criterion ratings (not asked since rubric v0.5)
    label INTEGER NOT NULL,
    served_at TEXT NOT NULL,
    submitted_at TEXT NOT NULL,
    seconds REAL NOT NULL,              -- server-measured time on item
    blur_count INTEGER NOT NULL,        -- times the tab/window lost focus (client-reported)
    copy_attempts INTEGER NOT NULL,     -- blocked copy/select attempts (client-reported)
    video_opened INTEGER NOT NULL DEFAULT 0,  -- times the YouTube link was clicked (client-reported)
    transcript_opened INTEGER NOT NULL DEFAULT 0,  -- 1 if the full transcript was expanded (client-reported)
    PRIMARY KEY (labeler_id, item_id)
);
CREATE TABLE IF NOT EXISTS test_set_items (   -- question sets; a video can be in more than one set
    test_set INTEGER NOT NULL,
    position INTEGER NOT NULL,
    item_id INTEGER NOT NULL,
    PRIMARY KEY (test_set, position)
);
CREATE TABLE IF NOT EXISTS duplicate_labels (   -- a person's second label on a video they already labeled
    labeler_id INTEGER NOT NULL,                  -- (from another of their links); kept, but not part of the data
    item_id INTEGER NOT NULL,
    label INTEGER NOT NULL,
    served_at TEXT NOT NULL,
    submitted_at TEXT NOT NULL,
    seconds REAL NOT NULL,
    blur_count INTEGER NOT NULL,
    copy_attempts INTEGER NOT NULL,
    video_opened INTEGER NOT NULL,
    transcript_opened INTEGER NOT NULL,
    kept_labeler_id INTEGER,                      -- the link whose label on this video was kept
    moved_at TEXT NOT NULL,
    PRIMARY KEY (labeler_id, item_id)
);
CREATE TABLE IF NOT EXISTS discarded_labels (   -- labels of a link the admin discarded ("Discard all"); kept, not used
    labeler_id INTEGER NOT NULL,
    item_id INTEGER NOT NULL,
    label INTEGER NOT NULL,
    served_at TEXT NOT NULL,
    submitted_at TEXT NOT NULL,
    seconds REAL NOT NULL,
    blur_count INTEGER NOT NULL,
    copy_attempts INTEGER NOT NULL,
    video_opened INTEGER NOT NULL,
    transcript_opened INTEGER NOT NULL,
    discarded_at TEXT NOT NULL,
    PRIMARY KEY (labeler_id, item_id)
);
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS labels_item ON labels (item_id);
CREATE INDEX IF NOT EXISTS assignments_item ON assignments (item_id);
"""
DEFAULT_SETTINGS = {"min_seconds": "0"}   # no wait timer (PI, 2026-12-02)


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds")


@contextmanager
def db():
    con = sqlite3.connect(DB_PATH, timeout=30)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    try:
        yield con
        con.commit()
    finally:
        con.close()


def table_cols(con, table: str) -> set[str]:
    return {r["name"] for r in con.execute(f"PRAGMA table_info({table})")}


def init_db():
    with db() as con:
        if "labelers" in {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")} \
                and "kind" not in table_cols(con, "labelers"):
            # links from before test/full links (2026-12-03). Only migrate a database without labels.
            if con.execute("SELECT COUNT(*) FROM labels").fetchone()[0]:
                raise RuntimeError("Old-style labelers with labels exist; migrate by hand")
            for t in ("labelers", "serves", "assignments", "campaigns", "campaign_items"):
                con.execute(f"DROP TABLE IF EXISTS {t}")
        con.executescript(SCHEMA)
        cols = table_cols(con, "items")
        for col, typ in (("summary", "TEXT NOT NULL DEFAULT ''"), ("order_key", "INTEGER"),
                         ("test_position", "INTEGER"), ("gemini_label", "INTEGER"),
                         ("answer_label", "INTEGER"), ("test_set", "INTEGER"),
                         ("in_pool", "INTEGER NOT NULL DEFAULT 0")):
            if col not in cols:
                con.execute(f"ALTER TABLE items ADD COLUMN {col} {typ}")
        if "email" not in table_cols(con, "labelers"):
            con.execute("ALTER TABLE labelers ADD COLUMN email TEXT")
        if "test_set" not in table_cols(con, "labelers"):
            con.execute("ALTER TABLE labelers ADD COLUMN test_set INTEGER")
        if "person_key" not in table_cols(con, "labelers"):
            con.execute("ALTER TABLE labelers ADD COLUMN person_key TEXT")
            for r in con.execute("SELECT id, name FROM labelers WHERE kind='full'").fetchall():
                con.execute("UPDATE labelers SET person_key=? WHERE id=?", (person_key(r["name"]), r["id"]))
        if "link_id" not in table_cols(con, "labelers"):
            con.execute("ALTER TABLE labelers ADD COLUMN link_id INTEGER")
            # test links are now shared: the items belong to each attempt, not to the link itself
            con.execute("""DELETE FROM assignments WHERE labeler_id IN
                           (SELECT id FROM labelers WHERE kind='test' AND email IS NULL)""")
        # one attempt per email per test link (PI, 2026-12-11: the final test is open to people who took a
        # 10-video test, so the earlier one-email-across-all-tests rule became per link)
        con.execute("DROP INDEX IF EXISTS test_email")
        con.execute("CREATE UNIQUE INDEX IF NOT EXISTS test_email_link ON labelers (link_id, email) "
                    "WHERE kind='test' AND email IS NOT NULL")
        set_order_keys(con)
        load_test_set(con)
        load_final_pool(con, strict=False)
        con.execute("DELETE FROM settings WHERE key NOT IN ('min_seconds')")
        for k, v in DEFAULT_SETTINGS.items():
            con.execute("INSERT OR IGNORE INTO settings VALUES (?, ?)", (k, v))


PERSON_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def person_key(name: str | None) -> str | None:
    """Who a full link belongs to: the email in its name if there is one, else the name without a leading
    "12:" number; lower-case. None if that leaves nothing."""
    name = (name or "").strip().lower()
    m = PERSON_EMAIL_RE.search(name)
    if m:
        return m.group(0)
    name = re.sub(r"^\d+\s*[:.)-]\s*", "", name).strip()   # "12: " numbering alone is not a person
    return name or None


def person_items(con, key: str | None, except_link: int | None = None) -> set[int]:
    """Videos held (labeled or reserved) by any full link of this person, plus those whose label was moved."""
    if not key:
        return set()
    q = """SELECT a.item_id FROM assignments a JOIN labelers lb ON lb.id=a.labeler_id
             WHERE lb.kind='full' AND lb.person_key=? AND lb.id IS NOT ?
             UNION SELECT d.item_id FROM duplicate_labels d JOIN labelers lb ON lb.id=d.labeler_id
             WHERE lb.person_key=? AND lb.id IS NOT ?
             UNION SELECT d.item_id FROM discarded_labels d JOIN labelers lb ON lb.id=d.labeler_id
             WHERE lb.person_key=? AND lb.id IS NOT ?"""
    return {r[0] for r in con.execute(q, (key, except_link) * 3)}


def dedupe_person(con, key: str | None) -> dict:
    """Make sure one person never holds the same pool video twice across their full links. For each repeat:
    keep a labeled copy (the earliest label), else one on screen, else the link created first. The other copy:
    a label is moved to duplicate_labels; its assignment (and serve) is removed, so the slot goes back to the
    pool. An item currently on screen (served, not labeled) is left alone. Open links that lost unlabeled
    items are refilled from the pool with videos this person doesn't hold. Call inside a transaction."""
    out = {"moved_labels": 0, "released": 0, "refilled": 0, "skipped_on_screen": 0}
    if not key:
        return out
    rows = con.execute("""SELECT a.labeler_id, a.item_id, l.submitted_at, lb.status,
                                  EXISTS (SELECT 1 FROM serves s WHERE s.labeler_id=a.labeler_id AND s.item_id=a.item_id) served
                           FROM assignments a JOIN labelers lb ON lb.id=a.labeler_id JOIN items i ON i.id=a.item_id
                           LEFT JOIN labels l ON l.labeler_id=a.labeler_id AND l.item_id=a.item_id
                           WHERE lb.kind='full' AND lb.person_key=? AND i.in_pool=1""", (key,)).fetchall()
    by_item: dict[int, list] = {}
    for r in rows:
        by_item.setdefault(r["item_id"], []).append(r)
    short: dict[int, int] = {}
    for item, copies in by_item.items():
        if len(copies) < 2:
            continue
        copies.sort(key=lambda r: (r["submitted_at"] is None, not r["served"], r["submitted_at"] or "", r["labeler_id"]))
        keep = copies[0]
        for c in copies[1:]:
            lid = c["labeler_id"]
            if c["submitted_at"] is None and c["served"]:
                out["skipped_on_screen"] += 1
                continue
            if c["submitted_at"] is not None:
                con.execute("""INSERT OR REPLACE INTO duplicate_labels SELECT labeler_id, item_id, label, served_at,
                                 submitted_at, seconds, blur_count, copy_attempts, video_opened, transcript_opened, ?, ?
                                 FROM labels WHERE labeler_id=? AND item_id=?""", (keep["labeler_id"], now(), lid, item))
                con.execute("DELETE FROM labels WHERE labeler_id=? AND item_id=?", (lid, item))
                out["moved_labels"] += 1
            elif c["status"] == "open":
                short[lid] = short.get(lid, 0) + 1
            con.execute("DELETE FROM serves WHERE labeler_id=? AND item_id=?", (lid, item))
            con.execute("DELETE FROM assignments WHERE labeler_id=? AND item_id=?", (lid, item))
            out["released"] += 1
    for lid, k in short.items():
        out["refilled"] += refill_link(con, lid, key, k)
    return out


def refill_link(con, lid: int, key: str | None, k: int) -> int:
    """Append up to k free pool videos that this person doesn't hold to the end of an open link."""
    free, held = pool_free(con), person_items(con, key)
    add = [r[0] for r in con.execute("SELECT id FROM items WHERE in_pool=1 ORDER BY order_key")
           if r[0] in free and r[0] not in held][:k]
    last = con.execute("SELECT COALESCE(MAX(position), 0) FROM assignments WHERE labeler_id=?", (lid,)).fetchone()[0]
    con.executemany("INSERT INTO assignments VALUES (?, ?, ?)", [(lid, i, last + p) for p, i in enumerate(add, 1)])
    return len(add)


def setting(con, key: str) -> str:
    return con.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()["value"]


def set_order_keys(con):
    """Give items without one a fixed random position (seeded by video id, so re-imports are stable)."""
    rows = con.execute("SELECT id, video_id FROM items WHERE order_key IS NULL").fetchall()
    con.executemany("UPDATE items SET order_key=? WHERE id=?",
                    [(random.Random(r["video_id"]).getrandbits(48), r["id"]) for r in rows])


def load_final_pool(con, strict: bool = True):
    """Mark the final dataset's videos as the full-run pool (idempotent) and store their Gemini label (never shown
    to labelers). If a video is missing: strict raises; otherwise (app start-up) the pool is left unchanged and a
    warning printed, so the site keeps running until add_items.py has imported the videos."""
    if not FINAL_POOL_PATH.exists():
        return
    with FINAL_POOL_PATH.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    ids = dict(con.execute("SELECT video_id, id FROM items").fetchall())
    missing = [r["video_id"] for r in rows if r["video_id"] not in ids]
    if missing:
        msg = f"{len(missing)} final-pool videos are not imported, e.g. {missing[:3]}"
        if strict:
            raise RuntimeError(msg)
        print("WARNING:", msg, "- pool left unchanged", flush=True)
        return
    con.execute("UPDATE items SET in_pool=0")
    con.executemany("UPDATE items SET in_pool=1, gemini_label=? WHERE id=?",
                    [(int(r["gemini_label"]), ids[r["video_id"]]) for r in rows])


def load_test_set(con):
    """Load the question sets and answer key from test_set.csv and test_set_combined.csv (idempotent), and give
    each test link without a set the next unused one, in link order. A video keeps one answer_label; the combined
    set reuses the videos of sets 1-10. items.test_set/test_position hold a video's original set (1-10).
    Gemini labels are kept for reference (also for the earlier 100-item set, test_set_100.csv)."""
    import csv
    con.execute("""UPDATE items SET test_set=NULL, test_position=NULL, gemini_label=NULL, answer_label=NULL
                   WHERE test_set IS NOT NULL OR test_position IS NOT NULL OR gemini_label IS NOT NULL
                   OR answer_label IS NOT NULL""")
    for path, sets in ((HERE / "test_set_100.csv", False), (TEST_SET_PATH, True)):
        if not path.exists():
            continue
        with path.open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        con.executemany("UPDATE items SET gemini_label=? WHERE video_id=?", [(int(r["gemini_label"]), r["video_id"]) for r in rows])
        if sets:
            con.executemany("UPDATE items SET test_set=?, test_position=?, answer_label=? WHERE video_id=?",
                            [(int(r["link"]), int(r["position"]), int(r["answer_label"]), r["video_id"]) for r in rows])
    con.execute("DELETE FROM test_set_items")
    for path in (TEST_SET_PATH, COMBINED_SET_PATH):
        if not path.exists():
            continue
        with path.open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        ids = dict(con.execute("SELECT video_id, id FROM items WHERE video_id IN (%s)" % ",".join("?" * len(rows)),
                               [r["video_id"] for r in rows]).fetchall())
        missing = [r["video_id"] for r in rows if r["video_id"] not in ids]
        if missing:
            raise RuntimeError(f"{path.name}: videos not in the database: {missing[:5]}")
        con.executemany("INSERT INTO test_set_items VALUES (?, ?, ?)",
                        [(int(r["link"]), int(r["position"]), ids[r["video_id"]]) for r in rows])
    for lid in [r[0] for r in con.execute("SELECT id FROM labelers WHERE kind='test' AND link_id IS NULL AND test_set IS NULL ORDER BY id")]:
        free = next_free_set(con)
        if free is None:
            break
        con.execute("UPDATE labelers SET test_set=? WHERE id=?", (free, lid))


def next_free_set(con) -> int | None:
    used = {r[0] for r in con.execute("SELECT test_set FROM labelers WHERE test_set IS NOT NULL")}
    return next((r[0] for r in con.execute("SELECT DISTINCT test_set FROM test_set_items ORDER BY test_set")
                 if r[0] not in used), None)


def labeler_from_token(con, token: str | None):
    row = con.execute("SELECT * FROM labelers WHERE token=? AND status='open'", (token or "",)).fetchone()
    if not row:
        raise HTTPException(401, "This link is closed or not valid")
    return row


def is_test_link(lab) -> bool:
    return lab["kind"] == "test" and lab["link_id"] is None


def test_items(con, test_set: int | None) -> list[int]:
    """The videos of one question set, in order."""
    return [r[0] for r in con.execute("SELECT item_id FROM test_set_items WHERE test_set=? ORDER BY position", (test_set,))]


def open_item(con, labeler_id: int):
    """The item currently in front of this link (served, not yet labeled), or None."""
    return con.execute("""
        SELECT i.* FROM serves s JOIN items i ON i.id = s.item_id
        WHERE s.labeler_id=? AND NOT EXISTS
              (SELECT 1 FROM labels l WHERE l.labeler_id=s.labeler_id AND l.item_id=s.item_id)
        ORDER BY s.served_at LIMIT 1""", (labeler_id,)).fetchone()


def progress(con, labeler_id: int):
    done = con.execute("SELECT COUNT(*) n FROM labels WHERE labeler_id=?", (labeler_id,)).fetchone()["n"]
    total = con.execute("SELECT COUNT(*) n FROM assignments WHERE labeler_id=?", (labeler_id,)).fetchone()["n"]
    return done, total


def next_item(con, labeler_id: int):
    """Serve the link's next reserved item (in order), or None when all are labeled."""
    row = con.execute("""SELECT i.* FROM assignments a JOIN items i ON i.id=a.item_id
                         WHERE a.labeler_id=? AND a.item_id NOT IN (SELECT item_id FROM serves WHERE labeler_id=?)
                         ORDER BY a.position LIMIT 1""", (labeler_id, labeler_id)).fetchone()
    if row is not None:
        con.execute("INSERT INTO serves VALUES (?, ?, ?)", (labeler_id, row["id"], now()))
    return row


def pool_free(con) -> dict[int, int]:
    """item_id -> free label slots in the full-run pool (items with no free slot are left out)."""
    used = dict(con.execute("""SELECT a.item_id, COUNT(*) FROM assignments a JOIN labelers lb ON lb.id=a.labeler_id
                               WHERE lb.kind='full' GROUP BY a.item_id""").fetchall())
    return {r["id"]: LABELS_PER_ITEM - used.get(r["id"], 0) for r in con.execute("SELECT id FROM items WHERE in_pool=1")
            if used.get(r["id"], 0) < LABELS_PER_ITEM}


def require_admin(token: str | None):
    if not ADMIN_TOKEN or not secrets.compare_digest(token or "", ADMIN_TOKEN):
        raise HTTPException(401, "Admin token required")


app = FastAPI(title="Clickbait labeling", docs_url=None, redoc_url=None, openapi_url=None)
init_db()

NO_STORE = {"Cache-Control": "no-store"}


# ---------------------------------------------------------------- pages
def page(name: str, body: str | None = None) -> HTMLResponse:
    """Serve an HTML page with its /static/ CSS and JS links versioned by file time, so a browser never
    keeps an old stylesheet or script after an update."""
    import re
    html = (HERE / "static" / name).read_text(encoding="utf-8")
    if body is not None:
        html = html.replace("{{BODY}}", body)

    def versioned(m):
        f = HERE / "static" / m.group(1)
        return f'"/static/{m.group(1)}?v={int(f.stat().st_mtime) if f.is_file() else 0}"'
    return HTMLResponse(re.sub(r'"/static/([\w.-]+\.(?:css|js))"', versioned, html), headers=NO_STORE)


@app.get("/", response_class=HTMLResponse)
def label_page():
    return page("label.html")


@app.get("/admin", response_class=HTMLResponse)
def admin_page():
    return page("admin.html")


@app.get("/static/{name}")
def static(name: str):
    p = (HERE / "static" / name).resolve()
    if p.parent != (HERE / "static").resolve() or not p.is_file():
        raise HTTPException(404)
    return FileResponse(p, headers={"Cache-Control": "no-cache"})   # always revalidate


@app.get("/rubric", response_class=HTMLResponse)
def rubric(lang: str = Query("bn", pattern="^(bn|en)$")):
    """The labeling rubric, Bengali by default; ?lang=en for English."""
    from markdown_it import MarkdownIt
    body = MarkdownIt("commonmark").enable("table").render(RUBRIC_PATHS[lang].read_text(encoding="utf-8"))
    switch = '<a class="head-link" href="/rubric?lang=en" lang="en">English</a>' if lang == "bn" else \
        '<a class="head-link" href="/rubric" lang="bn">বাংলা</a>'
    resp = page("rubric.html", body)
    html = resp.body.decode().replace("{{LANG}}", lang).replace("{{SWITCH}}", switch)
    return HTMLResponse(html, headers=NO_STORE)


# ---------------------------------------------------------------- labeler API
@app.get("/api/current")
def api_current(x_token: str | None = Header(None)):
    with db() as con:
        lab = labeler_from_token(con, x_token)
        con.execute("BEGIN IMMEDIATE")
        done, total = progress(con, lab["id"])
        base = {"labeler": lab["name"], "done": done, "total": total, "unlocked": total,
                "min_seconds": float(setting(con, "min_seconds"))}
        if is_test_link(lab):     # a shared test link serves nothing; an email starts an attempt
            n_test = len(test_items(con, lab["test_set"]))
            return {**base, "total": n_test, "unlocked": n_test, "need_email": True, "item": None}
        item = open_item(con, lab["id"]) or next_item(con, lab["id"])
        if item is None:
            return {**base, "item": None}
        served = con.execute("SELECT served_at FROM serves WHERE labeler_id=? AND item_id=?",
                             (lab["id"], item["id"])).fetchone()["served_at"]
        elapsed = (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(served)).total_seconds()
        return {**base, "elapsed": elapsed, "item": {
            "id": item["id"], "title": item["title"], "format": item["format"],
            "url": ("https://www.youtube.com/shorts/" if item["format"] == "short" else "https://www.youtube.com/watch?v=") + item["video_id"],
            "transcript": item["transcript"], "transcript_available": bool(item["transcript_available"]),
            "summary": item["summary"],
            "has_thumbnail": bool(item["thumb_path"])}}


@app.get("/api/thumbnail")
def api_thumbnail(token: str = Query(...)):
    """Thumbnail of the link's *current* item only (no item id in the URL to enumerate)."""
    with db() as con:
        lab = labeler_from_token(con, token)
        item = open_item(con, lab["id"])
    if item is None or not item["thumb_path"]:
        raise HTTPException(404)
    p = (ROOT / item["thumb_path"]).resolve()
    if not p.is_file():
        raise HTTPException(404)
    return FileResponse(p, headers=NO_STORE)


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class Registration(BaseModel):
    email: str = Field(max_length=254)


@app.post("/api/register")
def api_register(body: Registration, x_token: str | None = Header(None)):
    """Start a test attempt on a shared test link and return the attempt's own token. One email, one attempt;
    the same email on the same link continues its unfinished attempt. One attempt per email per test link."""
    email = body.email.strip().lower()
    if not EMAIL_RE.match(email):
        raise HTTPException(422, "Please enter a valid email address")
    with db() as con:
        lab = labeler_from_token(con, x_token)
        if not is_test_link(lab):
            raise HTTPException(409, "This link does not need an email")
        con.execute("BEGIN IMMEDIATE")
        prev = con.execute("SELECT * FROM labelers WHERE kind='test' AND email=? AND link_id=?",
                           (email, lab["id"])).fetchone()
        if prev is not None:
            done, total = progress(con, prev["id"])
            if prev["status"] == "open" and done < total:
                return {"token": prev["token"], "resumed": True}
            raise HTTPException(409, "This email has already been used for this test")
        items = test_items(con, lab["test_set"])
        if not items:
            raise HTTPException(409, "This test link has no question set")
        token = secrets.token_urlsafe(18)
        aid = con.execute("INSERT INTO labelers (name, token, kind, email, link_id, created_at) VALUES ('', ?, 'test', ?, ?, ?)",
                          (token, email, lab["id"], now())).lastrowid
        con.executemany("INSERT INTO assignments VALUES (?, ?, ?)", [(aid, i, p) for p, i in enumerate(items, 1)])
    return {"token": token, "resumed": False}


class Submission(BaseModel):
    item_id: int
    label: int = Field(ge=0, le=1)
    blur_count: int = Field(ge=0, default=0)
    copy_attempts: int = Field(ge=0, default=0)
    video_opened: int = Field(ge=0, default=0)
    transcript_opened: int = Field(ge=0, le=1, default=0)


@app.post("/api/submit")
def api_submit(s: Submission, x_token: str | None = Header(None)):
    with db() as con:
        lab = labeler_from_token(con, x_token)
        item = open_item(con, lab["id"])
        if item is None or item["id"] != s.item_id:
            raise HTTPException(409, "This is not your current item (labels can't be changed or skipped)")
        served = con.execute("SELECT served_at FROM serves WHERE labeler_id=? AND item_id=?",
                             (lab["id"], item["id"])).fetchone()
        sub = now()
        secs = (dt.datetime.fromisoformat(sub) - dt.datetime.fromisoformat(served["served_at"])).total_seconds()
        if secs < float(setting(con, "min_seconds")):
            raise HTTPException(429, "Please read the item before submitting")
        try:
            con.execute("INSERT INTO labels (labeler_id, item_id, label, served_at, submitted_at, seconds, "
                        "blur_count, copy_attempts, video_opened, transcript_opened) VALUES (?,?,?,?,?,?,?,?,?,?)",
                        (lab["id"], item["id"], s.label, served["served_at"], sub, secs, s.blur_count,
                         s.copy_attempts, s.video_opened, s.transcript_opened))
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Already labeled")
    return {"ok": True}


# ---------------------------------------------------------------- admin API
def kripp_alpha(units) -> float | None:
    """Krippendorff's alpha (nominal, binary labels) over units given as (ones, n_labels) pairs.
    Works with any number of labelers per item and different labelers on different items."""
    units = [(ones, m) for ones, m in units if m >= 2]
    o01 = sum(ones * (m - ones) / (m - 1) for ones, m in units)
    n1 = sum(ones for ones, _ in units)
    n0 = sum(m - ones for ones, m in units)
    n = n0 + n1
    if n < 2 or n0 == 0 or n1 == 0:
        return None
    return round(1 - (n - 1) * o01 / (n0 * n1), 3)


def kind_agreement(con, kind: str):
    """For one kind of link: alpha over items with >= 2 labels, and each link's agreement with the majority
    of the other links' labels on the same item (ties skipped)."""
    by_item: dict[int, dict[int, int]] = {}
    for r in con.execute("""SELECT l.labeler_id, l.item_id, l.label FROM labels l JOIN labelers lb
                            ON lb.id=l.labeler_id JOIN items i ON i.id=l.item_id
                            WHERE lb.kind=? AND (lb.kind='test' OR i.in_pool=1)""", (kind,)):
        by_item.setdefault(r["item_id"], {})[r["labeler_id"]] = r["label"]
    multi = [v for v in by_item.values() if len(v) >= 2]
    per_link: dict[int, list[int]] = {}
    for labs in multi:
        for lid, lab in labs.items():
            others = [v for o, v in labs.items() if o != lid]
            if 2 * sum(others) != len(others):
                per_link.setdefault(lid, []).append(int(lab == int(2 * sum(others) > len(others))))
    alpha = kripp_alpha([(sum(v.values()), len(v)) for v in multi])
    return {"alpha": alpha, "items": len(multi)}, per_link


@app.get("/api/admin/overview")
def admin_overview(x_admin_token: str | None = Header(None)):
    require_admin(x_admin_token)
    with db() as con:
        fmt = {r["format"]: r["n"] for r in con.execute("SELECT format, COUNT(*) n FROM items WHERE in_pool=1 GROUP BY format")}
        n_items = sum(fmt.values())
        full = con.execute("""SELECT COUNT(*) assigned, SUM(EXISTS (SELECT 1 FROM labels l WHERE l.labeler_id=a.labeler_id
                              AND l.item_id=a.item_id)) labeled FROM assignments a JOIN labelers lb ON lb.id=a.labeler_id
                              JOIN items i ON i.id=a.item_id WHERE lb.kind='full' AND i.in_pool=1""").fetchone()
        per_item = [r[0] for r in con.execute("""SELECT COUNT(l.item_id) FROM items i LEFT JOIN
                    (SELECT l.item_id FROM labels l JOIN labelers lb ON lb.id=l.labeler_id WHERE lb.kind='full') l
                    ON l.item_id=i.id WHERE i.in_pool=1 GROUP BY i.id""")]
        slots = LABELS_PER_ITEM * n_items
        pool = {"slots": slots, "labeled": full["labeled"] or 0,
                "reserved": (full["assigned"] or 0) - (full["labeled"] or 0),
                "unassigned": slots - (full["assigned"] or 0),
                "items_complete": sum(n >= LABELS_PER_ITEM for n in per_item),
                "items_partial": sum(0 < n < LABELS_PER_ITEM for n in per_item)}
        agree = {}
        links, attempts = [], []
        for kind in ("test", "full"):
            agree[kind], per_link = kind_agreement(con, kind)
            for lab in con.execute("SELECT * FROM labelers WHERE kind=? ORDER BY id", (kind,)):
                if is_test_link(lab):
                    links.append({"id": lab["id"], "name": lab["name"], "token": lab["token"], "kind": "test",
                                  "test_set": lab["test_set"], "set_size": len(test_items(con, lab["test_set"])),
                                  "created_at": lab["created_at"]})
                    continue
                st = con.execute("""
                    SELECT COUNT(*) n, AVG(MIN(seconds, ?)) avg_s, SUM(seconds < 20) fast, SUM(blur_count > 0) blurred,
                           SUM(copy_attempts) copies, SUM(video_opened > 0) opened, SUM(transcript_opened) tx_opened,
                           AVG(label) cb_rate, MAX(submitted_at) last FROM labels WHERE labeler_id=?""",
                                 (AVG_TIME_CAP, lab["id"])).fetchone()
                gem = con.execute("""SELECT COUNT(*) n, SUM(l.label = i.answer_label) ok FROM labels l
                                     JOIN items i ON i.id=l.item_id WHERE l.labeler_id=? AND i.answer_label IS NOT NULL""",
                                  (lab["id"],)).fetchone()
                ag = per_link.get(lab["id"], [])
                row = {"id": lab["id"], "name": lab["name"], "email": lab["email"], "kind": kind,
                       "status": lab["status"], "created_at": lab["created_at"], "done_at": lab["done_at"],
                       "done": st["n"], "assigned": progress(con, lab["id"])[1],
                       "avg_seconds": st["avg_s"], "fast_items": st["fast"] or 0,
                       "items_with_focus_loss": st["blurred"] or 0, "copy_attempts": st["copies"] or 0,
                       "videos_opened": st["opened"] or 0, "transcripts_opened": st["tx_opened"] or 0,
                       "clickbait_rate": st["cb_rate"], "agree_n": len(ag),
                       "agree_rate": sum(ag) / len(ag) if ag else None,
                       "score_n": gem["n"], "score_ok": gem["ok"] or 0,
                       "score_rate": (gem["ok"] or 0) / gem["n"] if gem["n"] else None,
                       "last_submit": st["last"]}
                if kind == "test":
                    attempts.append({**row, "link_id": lab["link_id"]})
                else:
                    row["repeat_labels"] = con.execute("SELECT COUNT(*) FROM duplicate_labels WHERE labeler_id=?",
                                                       (lab["id"],)).fetchone()[0]
                    row["discarded_labels"] = con.execute("SELECT COUNT(*) FROM discarded_labels WHERE labeler_id=?",
                                                          (lab["id"],)).fetchone()[0]
                    links.append({**row, "token": lab["token"]})
        for l in links:
            if l["kind"] == "test":
                mine = [a for a in attempts if a["link_id"] == l["id"]]
                l["attempts"], l["finished"] = len(mine), sum(a["done"] >= a["assigned"] > 0 for a in mine)
        n_test = TEST_SIZE
        return {"n_items": n_items, "formats": fmt, "labels_per_item": LABELS_PER_ITEM, "test_size": n_test,
                "pool": pool, "agreement": agree, "links": links, "attempts": attempts, "people": people_totals(con)}


def people_totals(con) -> list[dict]:
    """Work done per person across their full links (PI, 2026-12-14): labels that count, plus repeat labels
    (a video they had already labeled through another link; set aside in duplicate_labels but still work done).
    Check (test) videos are counted separately. Links without a person are left out."""
    rows = con.execute("""
        SELECT lb.person_key key, COUNT(DISTINCT lb.id) links,
               (SELECT COUNT(*) FROM labels l JOIN labelers x ON x.id=l.labeler_id JOIN items i ON i.id=l.item_id
                WHERE x.kind='full' AND x.person_key=lb.person_key AND i.in_pool=1) labels,
               (SELECT COUNT(*) FROM labels l JOIN labelers x ON x.id=l.labeler_id JOIN items i ON i.id=l.item_id
                WHERE x.kind='full' AND x.person_key=lb.person_key AND i.in_pool=0) checks,
               (SELECT COUNT(*) FROM labels l JOIN labelers x ON x.id=l.labeler_id JOIN items i ON i.id=l.item_id
                WHERE x.kind='full' AND x.person_key=lb.person_key AND i.in_pool=0 AND i.answer_label IS NOT NULL
                AND l.label=i.answer_label) checks_ok,
               (SELECT COUNT(*) FROM duplicate_labels d JOIN labelers x ON x.id=d.labeler_id
                WHERE x.person_key=lb.person_key) repeats,
               (SELECT COUNT(*) FROM discarded_labels d JOIN labelers x ON x.id=d.labeler_id
                WHERE x.person_key=lb.person_key) discarded,
               (SELECT MAX(l.submitted_at) FROM labels l JOIN labelers x ON x.id=l.labeler_id
                WHERE x.kind='full' AND x.person_key=lb.person_key) last
        FROM labelers lb WHERE lb.kind='full' AND lb.person_key IS NOT NULL GROUP BY lb.person_key""").fetchall()
    out = [{**dict(r), "total": r["labels"] + r["checks"] + r["repeats"] + r["discarded"]} for r in rows]
    return sorted(out, key=lambda r: -r["total"])


# The 10 shared test links are fixed (PI, 2026-12-08): the admin site creates full-run links only.
# A test link can still be made on the server with create_link.
def create_link(con, kind: str, name: str = "", n_items: int | None = None) -> dict:
    """Create a test link or a full-run link, on the server only (over SSH), from Python:
        with db() as con: print(create_link(con, "test", "Test 11"))"""
    con.execute("BEGIN IMMEDIATE")
    test_set = None
    if kind == "test":
        test_set = next_free_set(con)
        if test_set is None:
            raise ValueError("Every question set in test_set.csv already has a link")
        items = []      # a test link holds no items; each attempt copies its question set
    else:
        key = person_key(name)
        if not key:
            raise ValueError("Give the labeler's email or name: a person never gets the same video twice")
        free, held = pool_free(con), person_items(con, key)
        items = [r[0] for r in con.execute("SELECT id FROM items WHERE in_pool=1 ORDER BY order_key")
                 if r[0] in free and r[0] not in held][:n_items]
        if not items:
            raise ValueError("No free videos left in the pool for this person")
        items = add_check_items(con, items, held)
    token = secrets.token_urlsafe(18)
    lid = con.execute("INSERT INTO labelers (name, token, kind, created_at, test_set, person_key) VALUES (?, ?, ?, ?, ?, ?)",
                      (name.strip(), token, kind, now(), test_set, person_key(name) if kind == "full" else None)).lastrowid
    con.executemany("INSERT INTO assignments VALUES (?, ?, ?)", [(lid, i, p) for p, i in enumerate(items, 1)])
    return {"id": lid, "token": token, "n_items": len(items)}


def add_check_items(con, items: list[int], held: set[int] = frozenset()) -> list[int]:
    """Mix CHECK_ITEMS videos from the 100-video test set into a full link's items: 2 or 3 clickbait by the
    answer key, the rest not, drawn at random for each link, at random positions among the first CHECK_WINDOW.
    Test videos this person already got in another link are avoided while enough others are left."""
    rng = random.SystemRandom()
    pool = {lab: [r[0] for r in con.execute("SELECT id FROM items WHERE answer_label=? AND in_pool=0", (lab,))]
            for lab in (0, 1)}
    if CHECK_ITEMS <= 0 or len(pool[0]) < CHECK_ITEMS or len(pool[1]) < CHECK_ITEMS:
        raise ValueError("The test set is not loaded, so check videos can't be added")
    n_cb = rng.choice([CHECK_ITEMS // 2, CHECK_ITEMS - CHECK_ITEMS // 2])
    for lab, k in ((1, n_cb), (0, CHECK_ITEMS - n_cb)):
        unseen = [i for i in pool[lab] if i not in held]
        if len(unseen) >= k:
            pool[lab] = unseen
    checks = rng.sample(pool[1], n_cb) + rng.sample(pool[0], CHECK_ITEMS - n_cb)
    window = min(len(items), CHECK_WINDOW) + CHECK_ITEMS
    slots = sorted(rng.sample(range(window), CHECK_ITEMS))
    rng.shuffle(checks)
    out, rest, chk = [], iter(items), iter(checks)
    for pos in range(len(items) + CHECK_ITEMS):
        out.append(next(chk) if pos in slots else next(rest))
    return out


class NewFullLink(BaseModel):
    n_items: int = Field(ge=1)
    name: str = Field(default="", max_length=80)


@app.post("/api/admin/links")
def admin_new_link(body: NewFullLink, x_admin_token: str | None = Header(None)):
    """Create a full-run link with n_items reserved from the pool."""
    require_admin(x_admin_token)
    with db() as con:
        try:
            return create_link(con, "full", body.name, body.n_items)
        except ValueError as e:
            raise HTTPException(409, str(e))


@app.get("/api/admin/attempts/{attempt_id}")
def admin_attempt(attempt_id: int, x_admin_token: str | None = Header(None)):
    """One person's test submissions, in test order (test videos only; never any other part of the dataset)."""
    require_admin(x_admin_token)
    with db() as con:
        lab = con.execute("SELECT * FROM labelers WHERE id=? AND kind='test' AND link_id IS NOT NULL",
                          (attempt_id,)).fetchone()
        if lab is None:
            raise HTTPException(404, "No test attempt with that id")
        rows = con.execute("""
            SELECT a.position, i.video_id, i.title, i.format, i.answer_label, l.label, l.seconds, l.blur_count,
                   l.copy_attempts, l.video_opened, l.transcript_opened, l.submitted_at
            FROM assignments a JOIN items i ON i.id=a.item_id
            LEFT JOIN labels l ON l.labeler_id=a.labeler_id AND l.item_id=a.item_id
            WHERE a.labeler_id=? ORDER BY a.position""", (attempt_id,)).fetchall()
        subs = [{**dict(r), "url": ("https://www.youtube.com/shorts/" if r["format"] == "short"
                                    else "https://www.youtube.com/watch?v=") + r["video_id"]} for r in rows]
    return {"id": attempt_id, "email": lab["email"], "started_at": lab["created_at"], "submissions": subs}


class LinkUpdate(BaseModel):
    name: str = Field(max_length=80)


@app.post("/api/admin/links/{link_id}")
def admin_rename_link(link_id: int, body: LinkUpdate, x_admin_token: str | None = Header(None)):
    require_admin(x_admin_token)
    with db() as con:
        con.execute("BEGIN IMMEDIATE")
        lab = con.execute("SELECT * FROM labelers WHERE id=?", (link_id,)).fetchone()
        if lab is None:
            raise HTTPException(404, "No link with that id")
        con.execute("UPDATE labelers SET name=? WHERE id=?", (body.name.strip(), link_id))
        fixed = None
        if lab["kind"] == "full":
            key = person_key(body.name)
            con.execute("UPDATE labelers SET person_key=? WHERE id=?", (key, link_id))
            fixed = dedupe_person(con, key)
    return {"ok": True, "dedupe": fixed}


@app.post("/api/admin/links/{link_id}/done")
def admin_mark_done(link_id: int, x_admin_token: str | None = Header(None)):
    """Close a link for good: it stops working and its unlabeled items go back to the pool."""
    require_admin(x_admin_token)
    with db() as con:
        con.execute("BEGIN IMMEDIATE")
        if not con.execute("SELECT 1 FROM labelers WHERE id=? AND status='open' AND kind='full'", (link_id,)).fetchone():
            raise HTTPException(409, "No open full-run link with that id (test links are never marked done)")
        con.execute("UPDATE labelers SET status='done', done_at=? WHERE id=?", (now(), link_id))
        unl = "item_id NOT IN (SELECT item_id FROM labels WHERE labeler_id=:l)"
        released = con.execute(f"DELETE FROM assignments WHERE labeler_id=:l AND {unl}", {"l": link_id}).rowcount
        con.execute(f"DELETE FROM serves WHERE labeler_id=:l AND {unl}", {"l": link_id})
    return {"ok": True, "released": released}


@app.post("/api/admin/links/{link_id}/discard")
def admin_discard_all(link_id: int, x_admin_token: str | None = Header(None)):
    """Discard a full link entirely (open or already done): it stops working, every label it gave is moved to
    discarded_labels (kept, never used in the data or agreement), and all its videos go back to the pool."""
    require_admin(x_admin_token)
    with db() as con:
        con.execute("BEGIN IMMEDIATE")
        if not con.execute("SELECT 1 FROM labelers WHERE id=? AND kind='full' AND status!='discarded'", (link_id,)).fetchone():
            raise HTTPException(409, "No full-run link with that id that isn't already discarded")
        moved = con.execute("""INSERT INTO discarded_labels SELECT labeler_id, item_id, label, served_at, submitted_at,
                                seconds, blur_count, copy_attempts, video_opened, transcript_opened, ?
                                FROM labels WHERE labeler_id=?""", (now(), link_id)).rowcount
        con.execute("DELETE FROM labels WHERE labeler_id=?", (link_id,))
        released = con.execute("DELETE FROM assignments WHERE labeler_id=?", (link_id,)).rowcount
        con.execute("DELETE FROM serves WHERE labeler_id=?", (link_id,))
        con.execute("UPDATE labelers SET status='discarded', done_at=? WHERE id=?", (now(), link_id))
    return {"ok": True, "discarded_labels": moved, "released": released}

# No export endpoint on purpose (PI, 2026-12-04): the admin page may be run by a third party, so labels
# leave the server only over SSH (export_labels.py, or the hourly backups).
