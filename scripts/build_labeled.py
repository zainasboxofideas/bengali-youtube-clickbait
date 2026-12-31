"""Build the labeled dataset files from a label backup, with labelers shown only by anonymous code.

    ../.venv/bin/python scripts/build_labeled.py data/label_backups/labels_<ts>.sqlite3 <YYYY-MM-DD>

Writes, in data/labeled/:
  labeled_3x_<date>.csv        one row per dataset video with 3 labels: metadata, majority label, the 3 labels
                               (in the order they were given), their labeler codes and seconds, Gemini's label
  labels_long_anon_<date>.csv  one row per dataset label (full links only)
"""
import sqlite3
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aggregate_labels import ROOT, labeler_codes  # noqa: E402


def main():
    db, date = Path(sys.argv[1]), sys.argv[2]
    out = ROOT / "data/labeled"
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    L = pd.read_sql("""SELECT i.video_id, lb.person_key, lb.id link, l.label, l.seconds, l.video_opened,
                              l.transcript_opened, l.submitted_at
                       FROM labels l JOIN labelers lb ON lb.id=l.labeler_id JOIN items i ON i.id=l.item_id
                       WHERE lb.kind='full' AND i.in_pool=1
                       ORDER BY i.video_id, l.submitted_at""", con)
    L["labeler"] = labeler_codes(L)
    cols = ["video_id", "labeler", "label", "seconds", "video_opened", "transcript_opened", "submitted_at"]
    L[cols].to_csv(out / f"labels_long_anon_{date}.csv", index=False)

    n = L.groupby("video_id").size()
    F = L[L.video_id.isin(n[n == 3].index)].copy()
    F["k"] = F.groupby("video_id").cumcount() + 1
    W = F.pivot(index="video_id", columns="k", values=["label", "labeler", "seconds"])
    W.columns = [f"{a}_{b}" for a, b in W.columns]
    W["n_clickbait"] = W[["label_1", "label_2", "label_3"]].astype(int).sum(axis=1)
    W["label"] = (W.n_clickbait >= 2).astype(int)
    W["unanimous"] = W.n_clickbait.isin([0, 3]).astype(int)

    meta = pd.read_csv(ROOT / "data/final_dataset_5000.csv", encoding="utf-8-sig")
    meta = meta[["video_id", "title", "channel", "channel_id", "category", "format", "gemini_label", "p_clickbait"]]
    D = meta.merge(W.reset_index(), on="video_id", how="inner")
    order = ["video_id", "title", "channel", "channel_id", "category", "format", "label", "n_clickbait", "unanimous",
             "label_1", "label_2", "label_3", "labeler_1", "labeler_2", "labeler_3",
             "seconds_1", "seconds_2", "seconds_3", "gemini_label", "p_clickbait"]
    D[order].to_csv(out / f"labeled_3x_{date}.csv", index=False)

    print(f"labels: {len(L)}  videos: {L.video_id.nunique()}  with 3 labels: {len(W)}  in output: {len(D)}")
    print(f"majority clickbait: {D.label.sum()} ({D.label.mean():.1%})  unanimous: {D.unanimous.sum()}")
    print("n_clickbait:", D.n_clickbait.value_counts().sort_index().to_dict())
    print("by Gemini label, share majority clickbait:", D.groupby("gemini_label").label.mean().round(3).to_dict())


if __name__ == "__main__":
    main()
