"""Rebalancing, step 1 (PI, 2026-12-11): find new Bengali channels in clickbait-prone genres.

The first dataset is ~4% clickbait by Claude's labels. Clickbait concentrates in waz, remedy/talisman sellers,
gossip-style news and political commentary (see docs/DECISIONS.md, 2026-12-11), so this searches for more
channels of those kinds. Reuses src/discover_channels.py (yt-dlp channel search, no API quota; channel profile
via the YouTube API, 2 units). Channels already in config/channels.csv are left out.

    python scripts/discover_clickbait_channels.py --per-query 60 --min-subs 20000

Writes config/rebalance_candidates.csv (one row per channel, with the queries that found it). The pilot
(scripts/rebalance_pilot.py) then scrapes a few videos per candidate to measure its clickbait rate.
"""
import argparse
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.common import CONFIG, other_script_ratio  # noqa: E402
from src.discover_channels import CACHE, channel_profile, search_channels  # noqa: E402

# Search queries per dataset category, aimed at genres where clickbait is common. Part of the methodology.
QUERIES: dict[str, list[str]] = {
    "religion": ["নতুন ওয়াজ ২০২৬", "ওয়াজ মাহফিল", "হুজুরের নতুন ওয়াজ", "তাফসির মাহফিল", "ইসলামিক কাহিনী",
                 "আমল ও তদবির", "তাবিজ তদবির", "দোয়া ও আমল", "bangla waz new"],
    "health": ["ঘরোয়া চিকিৎসা", "ভেষজ চিকিৎসা", "প্রাকৃতিক চিকিৎসা", "হারবাল চিকিৎসা", "যৌন সমস্যার সমাধান",
               "রূপচর্চা টিপস", "ওজন কমানোর উপায়", "চুল পড়া বন্ধের উপায়", "bangla health tips",
               "রোগের লক্ষণ ও প্রতিকার", "সুস্থ থাকার উপায়", "ডাক্তারের পরামর্শ"],
    "entertainment": ["তারকাদের খবর", "বিনোদন সংবাদ", "ভাইরাল খবর", "আলোচিত ঘটনা", "চাঞ্চল্যকর তথ্য",
                      "রহস্যময় ঘটনা", "অজানা তথ্য", "জীবনের গল্প", "bangla gossip"],
    "politics_talkshow": ["রাজনৈতিক বিশ্লেষণ", "গোপন তথ্য ফাঁস", "এক্সক্লুসিভ খবর", "রাজনীতির খবর আজকের",
                          # round 2 (PI, 2026-12-11: politics is very important): YouTube-native commentators
                          # and exiled journalists (mainstream TV politics is rarely clickbait), party news
                          "এলিয়াস হোসাইন", "কনক সরওয়ার", "গোলাম মাওলা রনি", "মাসুদ কামাল", "খালেদ মুহিউদ্দীন",
                          "শাহেদ আলম", "জুলকারনাইন সায়ের", "রাজনীতির গরম খবর", "আওয়ামী লীগের খবর",
                          "বিএনপির খবর আজকের", "জামায়াতের খবর", "তারেক রহমানের খবর", "শেখ হাসিনার খবর আজকের",
                          "ইউনূস সরকারের খবর", "নির্বাচনের খবর", "ভারত বাংলাদেশ সম্পর্ক",
                          "বাংলাদেশের রাজনীতি বিশ্লেষণ", "পশ্চিমবঙ্গের রাজনীতি", "মমতা বিজেপি খবর",
                          "bd politics", "bangla political analysis", "bangla talk show today"],
    "news": ["আজকের তাজা খবর", "ব্রেকিং নিউজ বাংলা", "এইমাত্র পাওয়া খবর", "আজকের সর্বশেষ খবর", "bangla news viral"],
    "tech": ["মোবাইলের দাম বাংলাদেশ", "টেক নিউজ বাংলা"],
    "business_finance": ["অনলাইনে আয়", "টাকা ইনকাম করার উপায়", "ধনী হওয়ার উপায়"],
    "sports": ["ক্রিকেট খবর আজকের", "ফুটবল খবর বাংলা", "খেলার খবর আজকের", "ক্রিকেট আপডেট বাংলা",
               "মেসি রোনালদো খবর", "বাংলাদেশ ক্রিকেট দলের খবর"],
    "gaming": ["ফ্রি ফায়ার বাংলা", "free fire bangla"],
    "lifestyle_vlog": ["প্রাংক ভিডিও বাংলা", "বাংলা ভ্লগ ভাইরাল", "গ্রামের ভ্লগ"],
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-query", type=int, default=60)
    ap.add_argument("--min-subs", type=int, default=20_000)
    ap.add_argument("--min-bengali", type=float, default=0.5, help="min Bengali-script share in recent titles")
    args = ap.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)

    have = set(pd.read_csv(CONFIG / "channels.csv").channel_id)
    hits: dict[str, Counter] = defaultdict(Counter)
    found_by: dict[str, list[str]] = defaultdict(list)
    meta: dict[str, dict] = {}
    for cat, queries in QUERIES.items():
        for q in queries:
            res = search_channels(q, args.per_query)
            print(f"[{cat}] {q!r}: {len(res)} channels", flush=True)
            for r in res:
                hits[r["channel_id"]][cat] += 1
                found_by[r["channel_id"]].append(q)
                meta.setdefault(r["channel_id"], r)

    pool = [c for c, m in meta.items() if c not in have and (m.get("subscribers") or 0) >= args.min_subs]
    print(f"{len(meta)} unique channels, {len(pool)} new with >= {args.min_subs} subs; profiling...", flush=True)
    rows = []
    for i, cid in enumerate(pool, 1):
        p = channel_profile(cid)
        rows.append({"category": hits[cid].most_common(1)[0][0], "channel_id": cid, "channel": meta[cid]["channel"],
                     "handle": p["handle"], "subscribers": p["subscribers"] or meta[cid]["subscribers"],
                     "bengali_ratio": p["bengali_ratio"], "n_recent_titles": p["n_recent_titles"],
                     "found_by": " | ".join(found_by[cid]), "sample_titles": p["sample_titles"]})
        if i % 50 == 0:
            print(f"  profiled {i}/{len(pool)}", flush=True)
    df = pd.DataFrame(rows)
    df = df[df.n_recent_titles > 0]
    df["other_script_ratio"] = df.sample_titles.fillna("").map(other_script_ratio).round(3)
    # Bengali-script titles only (no Gemini speech check here: the pilot drops channels whose captions
    # aren't Bengali anyway, by the dataset's inclusion rule)
    df = df[(df.bengali_ratio >= args.min_bengali) & (df.other_script_ratio < 0.3)]
    df = df.sort_values(["category", "subscribers"], ascending=[True, False])
    out = CONFIG / "rebalance_candidates.csv"
    df.to_csv(out, index=False, encoding="utf-8-sig")
    print(f"wrote {out}: {len(df)} candidates")
    print(df.category.value_counts().to_string())


if __name__ == "__main__":
    main()
