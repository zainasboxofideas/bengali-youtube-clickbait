"""Pick the fixed 100-item test set: 50 items Gemini (prescreen v2) labeled clickbait and 50 it labeled not
clickbait, drawn at random (seed 2026) from items that are in the labeling dataset. Writes
labeling_site/test_set.csv (position, video_id, gemini_label); the site loads it at start-up.

    python labeling_site/make_test_set.py
"""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from src.common import DATA  # noqa: E402

PER_CLASS = 50


def main():
    out = HERE / "test_set.csv"
    if out.exists():
        sys.exit(f"{out} exists; the test set is fixed. Delete it only if no test link has labeled anything.")
    g = pd.read_csv(DATA / "prescreen_v2.csv")
    kept = set(pd.read_csv(DATA / "dataset.csv", usecols=["video_id"]).video_id)
    g = g[g.video_id.isin(kept)]
    picks = pd.concat([g[g.label == k].sample(PER_CLASS, random_state=2026) for k in (1, 0)])
    picks = picks.sample(frac=1, random_state=2026).reset_index(drop=True)     # one fixed mixed order
    picks.insert(0, "position", range(1, len(picks) + 1))
    picks[["position", "video_id", "label", "format", "category"]].rename(columns={"label": "gemini_label"}) \
        .to_csv(out, index=False)
    print(f"wrote {out}: {len(picks)} items, {picks.label.sum()} clickbait; formats {picks.format.value_counts().to_dict()}")


if __name__ == "__main__":
    main()
