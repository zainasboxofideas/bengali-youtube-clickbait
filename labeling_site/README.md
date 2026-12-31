# Labeling site

FastAPI + SQLite. Labelers open a personal link and see one video at a time: title, thumbnail, a Bengali
AI summary of the transcript, the full transcript on request, and a YouTube link (never the channel name).
They give one label: Clickbait / Not clickbait. The server enforces every rule:

| Rule | How |
|---|---|
| One item at a time | `/api/current` only returns the labeler's current item; no endpoint returns any other item |
| No going back, no relabeling | a label is accepted only for the current item, once (409 otherwise) |
| Only reserved items | a link only ever gets the items reserved for it, in a fixed order (see "Links" below) |
| 3 independent labels per item | the full-run pool holds 3 slots per item; a link never gets an item twice |
| No bulk access to data | thumbnails are served only for the current item; there's no item ID to enumerate |
| Optional wait timer | `min_seconds` (default 0 = off) |

Signals logged for each label (for spotting AI-assisted or careless labeling; none of them is proof):
server-measured seconds on the item, how often the tab lost focus, blocked copy/right-click
attempts, and whether the full transcript and the YouTube link were opened. Text is not selectable. None of this stops someone photographing the screen. The real
safeguards are the test round, agreement with the other labelers, and time-on-item.

## Run

```bash
# 1. load items (re-run any time; new videos/transcripts are added, labeled items are never touched)
../.venv/bin/python labeling_site/import_items.py
# 2. start
ADMIN_TOKEN=<long-random-string> ../.venv/bin/uvicorn labeling_site.app:app --host 0.0.0.0 --port 8000
# 3. open http://<host>:8000/admin?token=<ADMIN_TOKEN> and create links
```

The test set is fixed in `test_set.csv` (made once by `make_test_set.py`) and loaded at start-up.

Settings: `LABEL_DB` (database path), `RUBRIC_PATH` (markdown served at `/rubric`; point it at the
labeler-facing, Bengali/English version), `ADMIN_TOKEN`.

## Deploy (Ubuntu 24.04 server, e.g. 2 GB RAM / 40 GB disk in Singapore)

```bash
python scripts/make_deploy_bundle.py                                   # -> release/deploy_bundle/
rsync -a --info=progress2 release/deploy_bundle/ root@SERVER:/opt/clickbait/
ssh root@SERVER bash /opt/clickbait/deploy/setup_server.sh             # prints the site + admin URLs
```

`setup_server.sh` installs Python + Caddy, runs the site as a systemd service (`clickbait`) behind HTTPS at
`https://<ip-with-dashes>.sslip.io` (set `DOMAIN=...` to use your own domain), opens ports 22/80/443, and
takes an hourly gzip snapshot of the database to `/opt/clickbait/backups/` (last 48 kept, ~2–3 GB), and adds 1 GB swap. The admin token is
generated on the server and stored in `/etc/clickbait.env`.

**Once deployed, the server's database is the only source of truth.** Don't re-run the rsync above (it
would overwrite the labels); to update code only, copy `labeling_site/` and `docs/` and
`systemctl restart clickbait`.

**Getting the labels out.** The admin site has no export on purpose: it may be handed to a third party to
manage. Labels leave the server only over SSH:

```bash
ssh root@SERVER 'sudo -u clickbait LABEL_DB=/opt/clickbait/labeling_site/labels.sqlite3 /opt/clickbait/venv/bin/python /opt/clickbait/labeling_site/export_labels.py /tmp/labels.csv'
scp root@SERVER:/tmp/labels.csv .
# or pull the hourly DB snapshots: rsync root@SERVER:/opt/clickbait/backups/ ./server_backups/
```

## Links
- **Test link:** one link shared with many people. Each person enters an email (one test per email) and labels
  the same 10 items in the same order (5 Gemini-clickbait, 5 not). Use it to choose labelers: the admin page's
  "Test results" lists each person's score against Gemini and agreement with the other test takers. Test links
  stay open; they have no "Mark done".
- **Full-run link:** created with a number of items N. N items are reserved at once from the pool of
  3 × |data| label slots, filling items up to 3 labels first in one fixed random order.
- **Mark done:** the link stops working and its unlabeled items return to the pool.
- Links are created unnamed; type a name in the admin table when you hand one out.
- 3 (labels per item) and 100 (test items) are constants in `app.py`.
