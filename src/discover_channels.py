"""Step 1: discover candidate Bengali YouTube channels per category, ranked by subscribers.

    python src/discover_channels.py --per-query 100 --min-subs 50000 --top-per-cat 7

Writes config/channel_candidates.csv. Rows with include=1 are the proposed selection
(top-N per category by subscribers). Review the file by hand (drop non-Bengali,
music-only, or miscategorised channels; flip `include`), then run scrape_videos.py.
"""
import argparse
import os
import json
import sys
import urllib.parse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config.categories import API_QUERIES, CATEGORIES  # noqa: E402
from src.langcheck import channel_language  # noqa: E402
from src.common import CONFIG, DATA, bengali_ratio, other_script_ratio, polite_sleep, ydl  # noqa: E402

CHANNEL_FILTER = "EgIQAg%253D%253D"  # YouTube search filter: type=channel
CACHE = DATA / "cache" / "discovery"


def search_channels(query: str, n: int) -> list[dict]:
    cache = CACHE / f"search_{urllib.parse.quote(query, safe='')}_{n}.json"
    if cache.exists():
        return json.loads(cache.read_text())
    url = f"https://www.youtube.com/results?search_query={urllib.parse.quote(query)}&sp={CHANNEL_FILTER}"
    with ydl(extract_flat=True, playlistend=n) as y:
        info = y.extract_info(url, download=False) or {}
    out = [
        {"channel_id": e["id"], "channel": e.get("title"), "subscribers": e.get("channel_follower_count")}
        for e in info.get("entries") or []
        if e and str(e.get("id", "")).startswith("UC")
    ]
    cache.write_text(json.dumps(out, ensure_ascii=False))
    polite_sleep()
    return out


_API = None


def api():
    """YouTube Data API client if YOUTUBE_API_KEY is set, else None."""
    global _API
    if _API is None:
        from dotenv import load_dotenv
        from src.scrape_videos import YouTubeAPI
        load_dotenv(CONFIG.parent / ".env")
        _API = YouTubeAPI(os.environ["YOUTUBE_API_KEY"]) if os.environ.get("YOUTUBE_API_KEY") else False
    return _API or None


def api_search_channels(query: str) -> list[dict]:
    cache = CACHE / f"apisearch_{urllib.parse.quote(query, safe='')}.json"
    if cache.exists():
        return json.loads(cache.read_text())
    res = api().get("search", part="snippet", q=query, type="channel", order="viewCount",
                    relevanceLanguage="bn", maxResults=50)
    ids = [i["snippet"]["channelId"] for i in res.get("items", [])]
    out = []
    if ids:
        for c in api().get("channels", part="snippet,statistics", id=",".join(ids)).get("items", []):
            st = c["statistics"]
            out.append({"channel_id": c["id"], "channel": c["snippet"]["title"],
                        "subscribers": None if st.get("hiddenSubscriberCount") else int(st.get("subscriberCount", 0))})
    cache.write_text(json.dumps(out, ensure_ascii=False))
    return out


def channel_profile(channel_id: str, n_titles: int = 20) -> dict:
    cache = CACHE / f"channel_{channel_id}.json"
    if cache.exists():
        return json.loads(cache.read_text())
    if api():  # official API: avoids yt-dlp rate limits (2 quota units)
        c = (api().get("channels", part="snippet,statistics", id=channel_id).get("items") or [{}])[0]
        try:
            items = api().get("playlistItems", part="snippet", playlistId="UULF" + channel_id[2:],
                              maxResults=n_titles).get("items", [])
        except RuntimeError:
            items = []
        titles = [i["snippet"]["title"] for i in items]
        st = c.get("statistics", {})
        info = {"uploader_id": c.get("snippet", {}).get("customUrl"),
                "channel_follower_count": None if st.get("hiddenSubscriberCount") else int(st.get("subscriberCount", 0) or 0)}
    else:
        with ydl(extract_flat=True, playlistend=n_titles) as y:
            info = y.extract_info(f"https://www.youtube.com/channel/{channel_id}/videos", download=False) or {}
        titles = [e.get("title") for e in info.get("entries") or [] if e]
    out = {
        "handle": info.get("uploader_id"),
        "subscribers": info.get("channel_follower_count"),
        "n_recent_titles": len(titles),
        "bengali_ratio": round(bengali_ratio(titles), 3),
        "sample_titles": " || ".join(t for t in titles[:3] if t),
    }
    cache.write_text(json.dumps(out, ensure_ascii=False))
    polite_sleep()
    return out


def spoken_languages(channel_id: str, n_videos: int = 2) -> list[str]:
    """Spoken language of the channel's most recent videos, from YouTube's `<lang>-orig`
    auto-caption track (falls back to the uploader-declared language)."""
    cache = CACHE / f"speech_{channel_id}.json"
    if cache.exists():
        return json.loads(cache.read_text())
    with ydl(extract_flat=True, playlistend=n_videos) as y:
        info = y.extract_info(f"https://www.youtube.com/channel/{channel_id}/videos", download=False) or {}
    langs = []
    for e in info.get("entries") or []:
        if not e:
            continue
        with ydl() as y:
            d = y.extract_info(f"https://www.youtube.com/watch?v={e['id']}", download=False) or {}
        orig = [k[: -len("-orig")] for k in (d.get("automatic_captions") or {}) if k.endswith("-orig")]
        langs.append(orig[0] if orig else (d.get("language") or "unknown"))
        polite_sleep(0.5)
    cache.write_text(json.dumps(langs))
    return langs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-query", type=int, default=100)
    ap.add_argument("--min-subs", type=int, default=50_000)
    ap.add_argument("--min-bengali", type=float, default=0.5, help="min Bengali-script share in recent titles")
    ap.add_argument("--top-per-cat", type=int, default=7)
    ap.add_argument("--workers", type=int, default=6, help="parallel spoken-language checks")
    args = ap.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)

    hits: dict[str, Counter] = defaultdict(Counter)
    meta: dict[str, dict] = {}
    for cat, queries in CATEGORIES.items():
        for q in queries:
            res = search_channels(q, args.per_query)
            print(f"[{cat}] {q!r}: {len(res)} channels", flush=True)
            for r in res:
                hits[r["channel_id"]][cat] += 1
                meta.setdefault(r["channel_id"], r)

    if api():
        for cat, queries in API_QUERIES.items():
            for q in queries:
                res = api_search_channels(q)
                print(f"[{cat}] API {q!r}: {len(res)} channels", flush=True)
                for r in res:
                    hits[r["channel_id"]][cat] += 1
                    meta.setdefault(r["channel_id"], r)

    pool = [cid for cid, m in meta.items() if (m.get("subscribers") or 0) >= args.min_subs]
    print(f"{len(meta)} unique channels, {len(pool)} with >= {args.min_subs} subs; profiling...", flush=True)

    rows = []
    for i, cid in enumerate(pool, 1):
        p = channel_profile(cid)
        cats = hits[cid]
        rows.append({
            "category": cats.most_common(1)[0][0],
            "all_categories": ";".join(f"{c}:{n}" for c, n in cats.most_common()),
            "channel_id": cid,
            "channel": meta[cid]["channel"],
            "handle": p["handle"],
            "subscribers": p["subscribers"] or meta[cid]["subscribers"],
            "bengali_ratio": p["bengali_ratio"],
            "n_recent_titles": p["n_recent_titles"],
            "sample_titles": p["sample_titles"],
        })
        if i % 25 == 0:
            print(f"  profiled {i}/{len(pool)}", flush=True)

    # Language criterion: the *video* must be in Bengali; titles may be Bengali, mixed or romanised.
    # Channels with mostly Bengali-script titles are accepted directly. Channels whose titles are mainly
    # another non-Latin script (Devanagari, Odia, Arabic, ...) are dropped. The rest (mostly Latin-script
    # titles) are checked by Gemini listening to the first minute of their 2 most recent uploads, and kept
    # only if both are Bengali. YouTube's own caption-language label was tried first and proved unreliable.
    df = pd.DataFrame(rows)
    df = df[df.n_recent_titles > 0]
    df["other_script_ratio"] = df.sample_titles.fillna("").map(other_script_ratio).round(3)
    df = df[df.other_script_ratio < 0.3]
    df["spoken_langs"] = ""
    need = df.index[df.bengali_ratio < args.min_bengali]
    print(f"Gemini language check for {len(need)} channels with mostly Latin-script titles...", flush=True)
    with ThreadPoolExecutor(max_workers=args.workers) as pool_ex:
        futures = {pool_ex.submit(channel_language, api(), df.at[idx, "channel_id"]): idx for idx in need}
        for i, fut in enumerate(as_completed(futures), 1):
            df.at[futures[fut], "spoken_langs"] = ";".join(fut.result())
            if i % 50 == 0:
                print(f"  language-checked {i}/{len(need)}", flush=True)
    speech_bn = df.spoken_langs.map(lambda s: bool(s) and all(l == "bn" for l in s.split(";")))
    # Audit trail: every Gemini-checked channel and its outcome, kept or not (for the paper's reporting).
    df.loc[need].assign(kept=speech_bn.loc[need].astype(int))[
        ["channel_id", "channel", "category", "subscribers", "bengali_ratio", "spoken_langs", "kept", "sample_titles"]
    ].sort_values("subscribers", ascending=False).to_csv(CONFIG / "language_check.csv", index=False, encoding="utf-8-sig")
    errors = df.spoken_langs.str.contains("err:").sum()
    if errors:
        print(f"  ! {errors} channels had Gemini errors; re-run to retry them", flush=True)
    df = df[(df.bengali_ratio >= args.min_bengali) | speech_bn]
    df["lang_check"] = (df.bengali_ratio < args.min_bengali).map({True: "gemini", False: "title_script"})

    # Expert-curated seeds: always included, exempt from the title-script filter
    # (e.g. channels with Bengali speech but romanised titles), category set by hand.
    seeds = pd.read_csv(CONFIG / "seed_channels.csv")
    df = df[~df.channel_id.isin(seeds.channel_id)]
    seed_rows = []
    for s in seeds.itertuples():
        p = channel_profile(s.channel_id)
        seed_rows.append({"category": s.category, "all_categories": "seed", "channel_id": s.channel_id,
                          "channel": s.channel, "handle": p["handle"], "subscribers": p["subscribers"],
                          "bengali_ratio": p["bengali_ratio"], "n_recent_titles": p["n_recent_titles"],
                          "sample_titles": p["sample_titles"]})
    df = pd.concat([pd.DataFrame(seed_rows).assign(seed=1, needs_review=0, lang_check="seed"), df.assign(seed=0, needs_review=0)], ignore_index=True)

    df["title_script"] = df.bengali_ratio.map(lambda r: "bengali" if r >= 0.8 else "mixed" if r >= 0.2 else "latin")

    # Manual corrections (config/category_overrides.csv): move misfiled channels or exclude them.
    ov = pd.read_csv(CONFIG / "category_overrides.csv")
    df = df[~df.channel_id.isin(ov[ov.action == "exclude"].channel_id)]
    moves = dict(ov[ov.action == "move"][["channel_id", "category"]].values)
    df["category"] = df.channel_id.map(moves).fillna(df.category)

    # Seeds fill their category first; remaining slots go to the top channels by subscribers.
    df = df.sort_values(["category", "seed", "needs_review", "subscribers"], ascending=[True, False, True, False])
    df["rank_in_cat"] = df.groupby("category").cumcount() + 1
    df["include"] = ((df.seed == 1) | ((df.needs_review == 0) & (df.rank_in_cat <= args.top_per_cat))).astype(int)
    out = CONFIG / "channel_candidates.csv"
    df.to_csv(out, index=False, encoding="utf-8-sig")
    print(f"wrote {out}: {len(df)} candidates, {df.include.sum()} proposed")
    print(df.groupby("category").agg(n=("channel_id", "size"), included=("include", "sum")).to_string())


if __name__ == "__main__":
    main()
