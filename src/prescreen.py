"""Clickbait prevalence check with Gemini. A data-validation screen, NOT a label source: its output must not
be used as ground truth or to choose what gets labeled (see docs/DECISIONS.md).

v1 (data/prescreen_v1*): title + thumbnail only. Gemini judged facts from its own (stale) knowledge and
     called real recent events false, so v1 over-flags.
v2 (this script): title + thumbnail + release date + today's date + the transcript (the same information the
     human labelers get, plus the date). Same videos as v1 so the two can be compared.

    python src/prescreen.py                     # the v1 videos (data/prescreen_v1.csv)
    python src/prescreen.py --n 600             # a fresh random sample of data/dataset.csv instead
Cached per video in data/prescreen_v2/<id>.json; table in data/prescreen_v2.csv.
"""
import argparse
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.common import DATA, ROOT  # noqa: E402

VERSION = "v2"
OUT = DATA / f"prescreen_{VERSION}"
MAX_TRANSCRIPT_CHARS = 50_000      # ~ the first hour of speech; only a handful of videos are longer
_client = None


def client():
    """One shared client (v1beta: JSON mode needs it), created before the worker threads start."""
    global _client
    if _client is None:
        from google import genai
        load_dotenv(ROOT / ".env")
        _client = genai.Client(api_key=os.environ["GEMINI_API_KEY"], http_options={"api_version": "v1beta"})
    return _client


PROMPT = """You are screening Bengali YouTube videos for clickbait. You get the video's thumbnail (image),
its title, its upload date, and the transcript of what is said in the video (YouTube auto-captions:
unpunctuated and with recognition errors).

Today's date is {today}. The video was uploaded on {release_date}. Many events in these videos happened after
your training data ends. Do NOT judge whether a claim is true from your own knowledge of the world: a claim
you have never heard of is not false for that reason. Judge only whether the title and thumbnail
honestly represent what the video (the transcript) actually contains.

A video is clickbait if its packaging - the title, the thumbnail, OR both - promises something the content
does not deliver. A video with an honest title but a misleading thumbnail (e.g. a shocking image, text or
claim that the video never covers) IS clickbait.

Rate each criterion low / medium / high (low = not present or only a faint hint):
A. False or misleading claim - the title/thumbnail states or shows something the video contradicts or never supports.
B. Curiosity gap - the main point is hidden to force a click, and the payoff is trivial or missing.
C. Exaggeration - superlatives or alarm that the content does not justify.
D. Bait-and-switch - the promised topic is only a passing mention, or appears only at the very end.

Satire is generally not clickbait when its comic intent is clear. A sensational headline that the video
fully backs up is not clickbait. Then give:
- thumbnail_misleading: 1 if the thumbnail on its own misrepresents the video, else 0
- label: 1 = clickbait, 0 = not clickbait
- p_clickbait: your probability (0-100) that it is clickbait
- reason: one or two sentences, citing what the transcript does or does not contain

Title: {title}

Transcript:
{transcript}"""

LEVEL = {"type": "string", "enum": ["low", "medium", "high"]}
SCHEMA = {
    "type": "object",
    "properties": {"a": LEVEL, "b": LEVEL, "c": LEVEL, "d": LEVEL,
                   "thumbnail_misleading": {"type": "integer", "description": "1 or 0"},
                   "label": {"type": "integer", "description": "1 = clickbait, 0 = not clickbait"},
                   "p_clickbait": {"type": "integer"},
                   "reason": {"type": "string"}},
    "required": ["a", "b", "c", "d", "thumbnail_misleading", "label", "p_clickbait", "reason"],
}


def screen(row, model: str, today: str) -> dict:
    from google.genai import types
    cache = OUT / f"{row.video_id}.json"
    if cache.exists():
        return json.loads(cache.read_text())
    transcript = str(row.transcript)
    if len(transcript) > MAX_TRANSCRIPT_CHARS:
        transcript = transcript[:MAX_TRANSCRIPT_CHARS] + "\n[... transcript truncated ...]"
    prompt = PROMPT.format(today=today, release_date=row.release_date, title=row.title, transcript=transcript)
    img = (ROOT / row.thumbnail_path).read_bytes()
    for attempt in range(4):
        try:
            resp = client().models.generate_content(
                model=model,
                contents=[types.Part.from_bytes(data=img, mime_type="image/jpeg"), prompt],
                config=types.GenerateContentConfig(temperature=0, response_mime_type="application/json",
                                                   response_schema=SCHEMA,
                                                   media_resolution="MEDIA_RESOLUTION_LOW"),
            )
            out = json.loads(resp.text)
            break
        except Exception:  # noqa: BLE001 - transient network/SSL/5xx errors: back off and retry
            if attempt == 3:
                raise
            time.sleep(5 * (attempt + 1))
    out |= {"video_id": row.video_id, "model": model, "version": VERSION, "screened_on": today,
            "transcript_chars_sent": len(transcript)}
    cache.write_text(json.dumps(out, ensure_ascii=False))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=0, help="fresh random sample size (default: the v1 videos)")
    ap.add_argument("--model", default="gemini-2.5-flash")
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    client()
    today = date.today().isoformat()
    d = pd.read_csv(DATA / "dataset.csv", usecols=["video_id", "title", "thumbnail_path", "channel", "category",
                                                    "format", "release_date", "transcript"])
    if args.n:
        d = d.sample(min(args.n, len(d)), random_state=2026)
    else:
        d = d[d.video_id.isin(pd.read_csv(DATA / "prescreen_v1.csv").video_id)]
    res, errors = [], 0
    with ThreadPoolExecutor(args.workers) as pool:
        futs = {pool.submit(screen, r, args.model, today): r for r in d.itertuples()}
        for i, f in enumerate(as_completed(futs), 1):
            try:
                res.append(f.result())
            except Exception as e:  # noqa: BLE001 - record and continue; re-run retries uncached ones
                errors += 1
                print(f"error {futs[f].video_id}: {type(e).__name__}: {str(e)[:120]}", flush=True)
            if i % 50 == 0:
                print(f"  {i}/{len(d)}", flush=True)
    if not res:
        sys.exit("nothing screened")

    r = pd.DataFrame(res).merge(d.drop(columns=["transcript"]), on="video_id")
    r.to_csv(DATA / f"prescreen_{VERSION}.csv", index=False, encoding="utf-8-sig")
    print(f"\n{len(r)} screened, {errors} errors. Clickbait rate: {r.label.mean():.1%}; "
          f"thumbnail misleading: {r.thumbnail_misleading.mean():.1%}")
    print("\nBy format:\n", r.groupby("format").label.agg(["mean", "size"]).round(3))
    print("\nBy category:\n", r.groupby("category").label.agg(["mean", "size"]).round(3).sort_values("mean"))
    v1 = pd.read_csv(DATA / "prescreen_v1.csv")[["video_id", "label"]].rename(columns={"label": "v1"})
    m = r.merge(v1, on="video_id")
    print("\nv1 (title+thumb) vs v2 (with transcript + dates):\n", pd.crosstab(m.v1, m.label, margins=True))


if __name__ == "__main__":
    main()
