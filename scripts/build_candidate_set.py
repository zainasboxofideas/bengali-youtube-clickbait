"""Build the 5,000-video candidate set for Claude labeling (PI, 2026-12-11): 2,500 Gemini-clickbait and 2,500
Gemini-not-clickbait from data/dataset.csv.

- Excluded: every test video (test_set.csv, test_set_100.csv, test_set_combined.csv) and the rubric examples.
- Clickbait half: at most CAP (125 = 5% of 2,500) per channel; the most confident Gemini flags first
  (Claude agreed more often when Gemini's p_clickbait was high).
- Not-clickbait half: first, from each channel as many as it gives to the clickbait half (so a channel does not
  predict the label), then filled at random from all channels, again at most CAP per channel.
Writes data/rebalance/candidate_set_5000.csv.
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
N_EACH, CAP, SEED = 2500, 125, 20261211
RUBRIC_EXAMPLES = {"iY_Rsgb6CU8", "0BW3Q2ULkUk", "G1WnjGXfmjM", "qcsnIghDP1o", "z5O-zmL4U2g", "PeCagVMC77c",
                   "fQTiShlVDKs", "_PpVuH2qtZ0"}


def main():
    ds = pd.read_csv(DATA / "dataset.csv", usecols=["video_id", "title", "channel", "category", "format", "metadata"])
    ds["channel_id"] = ds.metadata.map(lambda m: json.loads(m).get("channel_id"))
    ds["scrape_batch"] = ds.metadata.map(lambda m: json.loads(m).get("scrape_batch") or "original")
    g = pd.DataFrame([json.loads(p.read_text()) for p in (DATA / "prescreen_v2").glob("*.json")])
    d = ds.drop(columns="metadata").merge(g[["video_id", "label", "p_clickbait"]], on="video_id")
    used = RUBRIC_EXAMPLES.copy()
    for f in ("test_set.csv", "test_set_100.csv", "test_set_combined.csv"):
        used |= set(pd.read_csv(ROOT / "labeling_site" / f).video_id)
    d = d[~d.video_id.isin(used)].sample(frac=1, random_state=SEED)   # shuffle, then stable sorts below

    cb = d[d.label == 1].sort_values("p_clickbait", ascending=False, kind="stable")
    cb = cb.groupby("channel_id", group_keys=False).head(CAP).sort_values("p_clickbait", ascending=False, kind="stable")
    cb = cb.head(N_EACH)
    per_ch = cb.channel_id.value_counts()

    nb_all = d[d.label == 0]
    rank = nb_all.groupby("channel_id").cumcount()
    first = nb_all[rank < nb_all.channel_id.map(per_ch).fillna(0)]
    rest = nb_all[~nb_all.video_id.isin(first.video_id)]
    room = (CAP - first.channel_id.value_counts()).clip(lower=0)
    rest = rest[rest.groupby("channel_id").cumcount() < rest.channel_id.map(room).fillna(CAP)]
    nb = pd.concat([first, rest.sample(frac=1, random_state=SEED)]).head(N_EACH)

    out = pd.concat([cb, nb]).rename(columns={"label": "gemini_label"})
    prev = pd.read_csv(DATA / "audit" / "claude_vs_gemini_labels.csv")[["video_id", "claude_label"]]
    out = out.merge(prev, on="video_id", how="left")   # Claude labels already given in-session (rounds 1-4)
    out.to_csv(DATA / "rebalance" / "candidate_set_5000.csv", index=False, encoding="utf-8-sig")
    print(f"{len(out)} videos: {int(out.gemini_label.sum())} Gemini clickbait, {int((out.gemini_label == 0).sum())} not; "
          f"{out.channel_id.nunique()} channels; {out.claude_label.notna().sum()} already labeled by Claude")
    print("clickbait half by category:", cb.category.value_counts().to_dict())
    print("not-clickbait half by category:", nb.category.value_counts().to_dict())
    print("clickbait p_clickbait:", cb.p_clickbait.describe()[["min", "25%", "50%"]].to_dict())
    print("max per channel: clickbait", int(per_ch.max()), "| not", int(nb.channel_id.value_counts().max()))
    print("batches:", out.scrape_batch.value_counts().to_dict())


if __name__ == "__main__":
    main()
