"""Screen more videos with Gemini (prescreen v2 prompt) without overwriting data/prescreen_v2.csv.
Used to find more test-set candidates (PI, 2026-12-08): picks N random dataset videos not yet screened,
excluding the rubric's worked examples. Writes data/prescreen_v2_extra.csv; per-video cache is shared with
src/prescreen.py (data/prescreen_v2/<id>.json).

    python scripts/prescreen_extra.py --n 500
"""
import argparse
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.common import DATA  # noqa: E402
from src.prescreen import OUT, client, screen  # noqa: E402

RUBRIC_EXAMPLES = {"iY_Rsgb6CU8", "0BW3Q2ULkUk", "G1WnjGXfmjM", "qcsnIghDP1o", "z5O-zmL4U2g", "PeCagVMC77c",
                   "fQTiShlVDKs", "_PpVuH2qtZ0"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=500)
    ap.add_argument("--model", default="gemini-2.5-flash")
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    client()
    d = pd.read_csv(DATA / "dataset.csv", usecols=["video_id", "title", "thumbnail_path", "channel", "category",
                                                    "format", "release_date", "transcript"])
    done = {p.stem for p in OUT.glob("*.json")}
    d = d[~d.video_id.isin(done | RUBRIC_EXAMPLES)]
    d = d.sample(min(args.n, len(d)), random_state=20261208)
    if d.empty:
        print("nothing new to screen")
        return
    today = date.today().isoformat()
    res, errors = [], 0
    with ThreadPoolExecutor(args.workers) as pool:
        futs = {pool.submit(screen, r, args.model, today): r for r in d.itertuples()}
        for i, f in enumerate(as_completed(futs), 1):
            try:
                res.append(f.result())
            except Exception as e:  # noqa: BLE001
                errors += 1
                print(f"error {futs[f].video_id}: {type(e).__name__}: {str(e)[:120]}", flush=True)
            if i % 50 == 0:
                print(f"  {i}/{len(d)}", flush=True)
    r = pd.DataFrame(res).merge(d.drop(columns=["transcript"]), on="video_id")
    out = DATA / "prescreen_v2_extra.csv"
    if out.exists():
        r = pd.concat([pd.read_csv(out), r]).drop_duplicates("video_id")
    r.to_csv(out, index=False, encoding="utf-8-sig")
    print(f"{len(r)} in {out.name}, {errors} errors; clickbait rate {r.label.mean():.1%}")


if __name__ == "__main__":
    main()
