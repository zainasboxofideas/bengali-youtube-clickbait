"""Step 2: pull the most recent V regular uploads (Shorts and live streams excluded) from each
selected channel, with metadata and thumbnail, via the official YouTube Data API v3.

    python src/scrape_videos.py --videos-per-channel 100
    python src/scrape_videos.py --channels config/channel_candidates.csv --limit-channels 2 --videos-per-channel 5   # smoke test

Needs YOUTUBE_API_KEY in .env. Quota cost is about 4 units per channel (10,000/day free).
Regular uploads come from the channel's "UULF" playlist, YouTube's long-form-only uploads list
(UUSH = Shorts, UULV = live streams). It matches the channel's Videos tab.

Resumable: records are appended to data/videos.jsonl and already-scraped IDs are skipped.
Thumbnails go to data/thumbnails/<video_id>.jpg. Finishes by exporting data/videos.csv.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import time
from pathlib import Path

import httpx
import pandas as pd
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.common import CONFIG, DATA, ROOT  # noqa: E402

API = "https://www.googleapis.com/youtube/v3/"
JSONL = DATA / "videos.jsonl"
UPLOAD_CACHE = DATA / "cache" / "uploads"
THUMBS = DATA / "thumbnails"


class QuotaExceeded(Exception):
    """Not a RuntimeError, so per-channel error handling never swallows it."""


class YouTubeAPI:
    def __init__(self, key: str):
        self.key = key
        self.http = httpx.Client(timeout=30)
        self.units = 0

    def get(self, endpoint: str, **params) -> dict:
        for attempt in range(6):
            try:
                r = self.http.get(API + endpoint, params={**params, "key": self.key})
            except httpx.TransportError:   # dropped connection / timeout: back off and retry
                time.sleep(2 ** attempt)
                continue
            self.units += 1
            if r.status_code in (500, 503):
                time.sleep(2 ** attempt)
                continue
            data = r.json()
            if "error" in data:
                reasons = {e.get("reason") for e in data["error"].get("errors", [])}
                if reasons & {"quotaExceeded", "dailyLimitExceeded", "rateLimitExceeded"}:
                    raise QuotaExceeded("YouTube API daily quota exhausted; re-run after it resets "
                                        "(midnight Pacific). Progress is saved.")
                raise RuntimeError(f"{endpoint}: {data['error'].get('message')}")
            return data
        r.raise_for_status()
        return {}

    def uploads_window(self, channel_id: str, days: int, prefix: str = "UULF") -> tuple[list[tuple[str, str]], bool]:
        """(video_id, publishedAt) of every regular upload in the `days` before (and including) the
        channel's most recent upload, newest first. Returns (items, complete): complete=False when
        the API's ~20k-item playlist cap was hit before the window start. Cached in data/cache/uploads/."""
        cache = UPLOAD_CACHE / (f"{channel_id}_last{days}d.json" if prefix == "UULF" else f"{channel_id}_{prefix}_last{days}d.json")
        if cache.exists():
            c = json.loads(cache.read_text())
            return [tuple(x) for x in c["items"]], c["complete"]
        items, token, complete, since = [], None, True, None
        while True:
            try:
                page = self.get("playlistItems", part="contentDetails", playlistId=prefix + channel_id[2:],
                                maxResults=50, **({"pageToken": token} if token else {}))
            except RuntimeError as e:  # channel has no uploads of this format
                print(f"  ! {e}", flush=True)
                break
            batch = [(i["contentDetails"]["videoId"], i["contentDetails"].get("videoPublishedAt") or "")
                     for i in page.get("items", [])]
            batch = [b for b in batch if b[1]]  # private/deleted entries have no date
            if since is None and batch:
                latest = dt.datetime.fromisoformat(max(t for _, t in batch).replace("Z", "+00:00"))
                since = (latest - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
            items += [b for b in batch if since and b[1] >= since]
            token = page.get("nextPageToken")
            if since and any(b[1] < since for b in batch):
                break
            if not token:
                complete = len(items) < 15_000  # playlist API stops at ~18-20k items: treat big lists as capped
                break
        UPLOAD_CACHE.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps({"items": items, "complete": complete, "since": since}))
        return items, complete

    def videos(self, ids: list[str]) -> list[dict]:
        out = []
        for i in range(0, len(ids), 50):
            out += self.get("videos", part="snippet,contentDetails,statistics,status",
                            id=",".join(ids[i:i + 50])).get("items", [])
        return out

    def subscribers(self, channel_ids: list[str]) -> dict[str, int | None]:
        out = {}
        for i in range(0, len(channel_ids), 50):
            for c in self.get("channels", part="statistics", id=",".join(channel_ids[i:i + 50])).get("items", []):
                s = c["statistics"]
                out[c["id"]] = None if s.get("hiddenSubscriberCount") else int(s.get("subscriberCount", 0))
        return out


def sample_even_in_time(items: list[tuple[str, str]], n: int) -> list[str]:
    """Pick n videos spread evenly over the time span of `items`: n equally spaced target times,
    each taking the nearest not-yet-picked upload. Deterministic. Returns all if len <= n."""
    if len(items) <= n:
        return [v for v, _ in items]
    pts = sorted((dt.datetime.fromisoformat(t.replace("Z", "+00:00")).timestamp(), v) for v, t in items)
    lo, hi = pts[0][0], pts[-1][0]
    taken: set[int] = set()
    for k in range(n):
        target = lo + (k + 0.5) * (hi - lo) / n
        best = min((j for j in range(len(pts)) if j not in taken), key=lambda j: abs(pts[j][0] - target))
        taken.add(best)
    return [pts[j][1] for j in sorted(taken)]


def equal_allocation(available: dict[str, int], total: int) -> dict[str, int]:
    """Split `total` as equally as possible across channels, capped by what each has; whatever a
    channel can't use is shared out among the others ("water-filling")."""
    alloc = {c: 0 for c in available}
    remaining, open_ = total, {c for c, n in available.items() if n > 0}
    while remaining > 0 and open_:
        share = max(1, remaining // len(open_))
        for c in sorted(open_, key=lambda c: available[c]):
            give = min(share, available[c] - alloc[c], remaining)
            alloc[c] += give
            remaining -= give
            if alloc[c] >= available[c]:
                open_.discard(c)
            if remaining == 0:
                break
    return alloc


def iso_duration_sec(d: str | None) -> int | None:
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", d or "")
    if not m:
        return None
    days, h, mi, s = (int(x or 0) for x in m.groups())
    return ((days * 24 + h) * 60 + mi) * 60 + s


def download_thumbnail(http: httpx.Client, video_id: str, thumbs: dict) -> str | None:
    dest = THUMBS / f"{video_id}.jpg"
    if not dest.exists():
        for name in ("maxres", "standard", "high", "medium", "default"):
            if name not in thumbs:
                continue
            try:
                r = http.get(thumbs[name]["url"])
                if r.status_code == 200:
                    dest.write_bytes(r.content)
                    break
            except httpx.HTTPError:
                continue
        else:
            return None
    return str(dest.relative_to(DATA.parent))


def video_record(v: dict, category: str, subs: int | None, http: httpx.Client, window: dict,
                 fmt: str = "long", batch: str | None = None) -> dict:
    sn, cd, st = v["snippet"], v["contentDetails"], v.get("statistics", {})
    as_int = lambda x: int(x) if x is not None else None  # noqa: E731
    return {
        "video_id": v["id"],
        "link": f"https://www.youtube.com/watch?v={v['id']}",
        "title": sn.get("title"),
        "transcript": None,  # filled by transcribe.py
        "thumbnail_path": download_thumbnail(http, v["id"], sn.get("thumbnails", {})),
        "tags": json.dumps(sn.get("tags") or [], ensure_ascii=False),
        "hashtags": " ".join(w for w in (sn.get("description") or "").split() if w.startswith("#")),
        "channel": sn.get("channelTitle"),
        "release_date": (sn.get("publishedAt") or "")[:10] or None,
        "category": category,
        "format": fmt,  # "long" (regular upload) or "short" (YouTube Short)
        "metadata": json.dumps({
            "channel_id": sn.get("channelId"),
            "channel_subscribers": subs,
            "published_at": sn.get("publishedAt"),
            "duration_sec": iso_duration_sec(cd.get("duration")),
            "view_count": as_int(st.get("viewCount")),
            "like_count": as_int(st.get("likeCount")),
            "comment_count": as_int(st.get("commentCount")),
            "yt_category_id": sn.get("categoryId"),
            "default_language": sn.get("defaultLanguage"),
            "default_audio_language": sn.get("defaultAudioLanguage"),  # uploader-declared
            "has_captions": cd.get("caption") == "true",  # uploader captions only, not auto-captions
            "made_for_kids": v.get("status", {}).get("madeForKids"),
            "description": sn.get("description"),
            "sample_window": window,  # time span this channel's videos were sampled from
            "scrape_batch": batch,  # None = original scrape; e.g. "rebalance_pilot" (2026-12-11)
            "scraped_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        }, ensure_ascii=False),
    }


def export():
    rows = [json.loads(l) for l in JSONL.read_text(encoding="utf-8").splitlines() if l.strip()]
    df = pd.DataFrame(rows).drop_duplicates("video_id", keep="last")
    df["format"] = df.get("format", pd.Series(index=df.index, dtype=object)).fillna("long")
    df.to_csv(DATA / "videos.csv", index=False, encoding="utf-8-sig")
    print(f"exported {len(df)} videos -> {DATA / 'videos.csv'}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--channels", default=str(CONFIG / "channels.csv"),
                    help="CSV with channel_id, channel, category (and optional include) columns")
    ap.add_argument("--videos-per-channel", type=int, default=100)
    ap.add_argument("--limit-channels", type=int, default=None)
    ap.add_argument("--format", choices=["long", "short"], default="long",
                    help="long = regular uploads (UULF playlist); short = YouTube Shorts (UUSH playlist)")
    ap.add_argument("--total-shorts", type=int, default=3000, help="with --format short: total across all channels")
    ap.add_argument("--window-days", type=int, default=365,
                    help="sample from this many days before each channel's most recent upload")
    ap.add_argument("--batch", default=None, help="tag stored in metadata.scrape_batch (e.g. rebalance_pilot)")
    args = ap.parse_args()

    load_dotenv(ROOT / ".env")
    if not os.environ.get("YOUTUBE_API_KEY"):
        sys.exit("YOUTUBE_API_KEY not set (put it in clickbait-dataset/.env)")
    api = YouTubeAPI(os.environ["YOUTUBE_API_KEY"])

    DATA.mkdir(exist_ok=True)
    THUMBS.mkdir(parents=True, exist_ok=True)
    chans = pd.read_csv(args.channels)
    if "include" in chans:
        chans = chans[chans.include == 1]
    if args.limit_channels:
        chans = chans.head(args.limit_channels)
    subs = api.subscribers(chans.channel_id.tolist())

    done = set()
    if JSONL.exists():
        done = {json.loads(l)["video_id"] for l in JSONL.read_text(encoding="utf-8").splitlines() if l.strip()}

    prefix = "UULF" if args.format == "long" else "UUSH"
    listings = {}
    for ch in chans.itertuples():
        listings[ch.channel_id] = api.uploads_window(ch.channel_id, args.window_days, prefix)
    if args.format == "long":
        quota_per = {c: args.videos_per_channel for c in listings}
    else:  # fixed total across all channels, split equally
        quota_per = equal_allocation({c: len(items) for c, (items, _) in listings.items()}, args.total_shorts)
        print(f"Shorts allocation: {sum(quota_per.values())} of {args.total_shorts} requested "
              f"(per channel: min {min(quota_per.values())}, max {max(quota_per.values())})", flush=True)

    with JSONL.open("a", encoding="utf-8") as f:
        for ci, ch in enumerate(chans.itertuples(), 1):
            items, complete = listings[ch.channel_id]
            ids = sample_even_in_time(items, quota_per[ch.channel_id])
            window = {"from": min((t for _, t in items), default=None), "to": max((t for _, t in items), default=None),
                      "uploads_in_window": len(items), "reached_since": complete}
            todo = [v for v in ids if v not in done]
            for v in api.videos(todo):
                rec = video_record(v, ch.category, subs.get(ch.channel_id), api.http, window, args.format, args.batch)
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                done.add(v["id"])
            f.flush()
            note = "" if complete else f" [API cap: window starts {(window['from'] or '')[:10]}]"
            print(f"[{ci}/{len(chans)}] {ch.channel} ({ch.category}) [{args.format}]: {len(items)} in window, "
                  f"{len(ids)} sampled, {len(todo)} new{note} | quota used ~{api.units}", flush=True)
    export()


if __name__ == "__main__":
    main()
