"""Export every label to CSV. Run on the server (over SSH); the admin site deliberately has no export.

    sudo -u clickbait /opt/clickbait/venv/bin/python /opt/clickbait/labeling_site/export_labels.py /tmp/labels.csv
    scp root@SERVER:/tmp/labels.csv .
"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from labeling_site.app import db  # noqa: E402

# link_kind full_discarded: a label from a link the admin discarded (not dataset data)
# link_kind full_duplicate: a person's repeat label on a video they already labeled (not dataset data)
# in_pool 0 on a full link: a test-set check video, not dataset data
# link_id: the full-run link, or for a test the attempt; test_link: the shared test link the attempt came from
COLS = ["video_id", "format", "link_kind", "link_id", "labeler", "email", "test_link", "test_link_set", "link_status", "label", "test_set", "test_position",
        "answer_label", "gemini_label", "in_pool", "seconds", "blur_count", "copy_attempts", "video_opened", "transcript_opened",
        "served_at", "submitted_at"]


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "labels.csv")
    with db() as con, out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(COLS)
        rows = con.execute("""
            SELECT i.video_id, i.format, lb.kind, lb.id, lb.name, lb.email, tl.name, tl.test_set, lb.status, l.label, i.test_set, i.test_position, i.answer_label, i.gemini_label, i.in_pool,
                   ROUND(l.seconds, 1), l.blur_count, l.copy_attempts, l.video_opened, l.transcript_opened,
                   l.served_at, l.submitted_at
            FROM labels l JOIN items i ON i.id=l.item_id JOIN labelers lb ON lb.id=l.labeler_id
            LEFT JOIN labelers tl ON tl.id=lb.link_id
            ORDER BY lb.kind, i.id, lb.id""").fetchall()
        # a person's repeat label on a video they already labeled through another link (kept, not dataset data)
        rows += con.execute("""
            SELECT i.video_id, i.format, 'full_duplicate', lb.id, lb.name, lb.email, NULL, NULL, lb.status, l.label, i.test_set, i.test_position, i.answer_label, i.gemini_label, i.in_pool,
                   ROUND(l.seconds, 1), l.blur_count, l.copy_attempts, l.video_opened, l.transcript_opened,
                   l.served_at, l.submitted_at
            FROM duplicate_labels l JOIN items i ON i.id=l.item_id JOIN labelers lb ON lb.id=l.labeler_id
            ORDER BY i.id, lb.id""").fetchall()
        # labels of links the admin discarded ("Discard all"): kept, not dataset data
        rows += con.execute("""
            SELECT i.video_id, i.format, 'full_discarded', lb.id, lb.name, lb.email, NULL, NULL, lb.status, l.label, i.test_set, i.test_position, i.answer_label, i.gemini_label, i.in_pool,
                   ROUND(l.seconds, 1), l.blur_count, l.copy_attempts, l.video_opened, l.transcript_opened,
                   l.served_at, l.submitted_at
            FROM discarded_labels l JOIN items i ON i.id=l.item_id JOIN labelers lb ON lb.id=l.labeler_id
            ORDER BY i.id, lb.id""").fetchall()
        w.writerows([list(r) for r in rows])
    print(f"wrote {len(rows)} labels to {out}")


if __name__ == "__main__":
    main()
