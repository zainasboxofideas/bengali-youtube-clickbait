"""Step 3: transcribe scraped videos into Bengali text.

Two sources, stored side by side so they can be compared:
  --source captions  YouTube's Bengali auto-captions (free, no key; quality varies)
  --source gemini    download audio (first --max-minutes), transcribe with Gemini
                     (needs GEMINI_API_KEY in .env or the environment)

    python src/transcribe.py --source captions
    python src/transcribe.py --source gemini --max-minutes 10 --limit 20

Output: data/transcripts/<source>/<video_id>.txt (resumable), then data/dataset.csv =
videos.csv with `transcript` filled from the chosen source.
"""
import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.common import DATA, ROOT, exclusion_reason, polite_sleep, transcript_words, ydl  # noqa: E402

PROMPT = (
    "Transcribe the speech in this audio verbatim in Bengali script. "
    "Do not translate, summarise, or add timestamps or speaker labels. "
    "Keep English words that are spoken in English as they are. "
    "If there is no speech (only music), return exactly: [NO_SPEECH]"
)


def from_captions(video_id: str) -> str | None:
    with tempfile.TemporaryDirectory() as tmp:
        with ydl(writeautomaticsub=True, writesubtitles=True, subtitleslangs=["bn-orig", "bn"],
                 subtitlesformat="json3", outtmpl=f"{tmp}/%(id)s.%(ext)s") as y:
            y.download([f"https://www.youtube.com/watch?v={video_id}"])
        files = sorted(Path(tmp).glob("*.json3"), key=lambda p: "bn-orig" not in p.name)
        if not files:
            return None
        events = json.loads(files[0].read_text(encoding="utf-8")).get("events", [])
        text = "".join(s.get("utf8", "") for e in events for s in e.get("segs") or [])
        return re.sub(r"\s+", " ", text).strip() or None


def from_gemini(video_id: str, client, model: str, max_minutes: int) -> str | None:
    """Gemini transcribes straight from the YouTube URL (Google fetches the video; nothing is
    downloaded here, so no yt-dlp rate limits). Only the first `max_minutes` are processed."""
    from google.genai import types

    resp = client.models.generate_content(
        model=model,
        contents=types.Content(parts=[
            types.Part(file_data=types.FileData(file_uri=f"https://www.youtube.com/watch?v={video_id}"),
                       video_metadata=types.VideoMetadata(start_offset="0s", end_offset=f"{max_minutes * 60}s")),
            types.Part(text=PROMPT)]),
        config=types.GenerateContentConfig(temperature=0.0, media_resolution="MEDIA_RESOLUTION_LOW"),
    )
    return (resp.text or "").strip() or None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", choices=["captions", "gemini"], required=True)
    ap.add_argument("--model", default="gemini-2.5-flash")
    ap.add_argument("--max-minutes", type=int, default=10)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--workers", type=int, default=4, help="parallel Gemini requests")
    ap.add_argument("--caption-workers", type=int, default=1,
                    help="parallel caption fetches (each still pauses 2 s between videos)")
    args = ap.parse_args()

    out_dir = DATA / "transcripts" / args.source
    out_dir.mkdir(parents=True, exist_ok=True)
    videos = pd.read_csv(DATA / "videos.csv")

    client = None
    if args.source == "gemini":
        from google import genai
        load_dotenv(ROOT / ".env")
        if not os.environ.get("GEMINI_API_KEY"):
            sys.exit("GEMINI_API_KEY not set (put it in clickbait-dataset/.env)")
        client = genai.Client()

    if args.source == "captions":
        todo = [v for v in videos.video_id if not (out_dir / f"{v}.txt").exists()]
    else:  # Gemini is the fallback: only videos whose captions came back unavailable
        cap = DATA / "transcripts" / "captions"
        todo = [v for v in videos.video_id if not (out_dir / f"{v}.txt").exists() and (cap / f"{v}.txt").exists()
                and (cap / f"{v}.txt").read_text(encoding="utf-8").strip() == "[UNAVAILABLE]"]
    todo = todo[: args.limit]
    print(f"{len(todo)} videos to transcribe via {args.source}", flush=True)

    def work(vid):
        try:
            text = from_captions(vid) if args.source == "captions" else from_gemini(vid, client, args.model, args.max_minutes)
        except Exception as e:  # keep going; failures are retried on the next run
            print(f"  {vid}: ERROR {type(e).__name__}: {str(e)[:200]}", flush=True)
            return
        (out_dir / f"{vid}.txt").write_text(text or "[UNAVAILABLE]", encoding="utf-8")

    if args.source == "captions" and args.caption_workers > 1:
        from concurrent.futures import ThreadPoolExecutor

        def paced(vid):
            work(vid)
            polite_sleep(2.0)
        with ThreadPoolExecutor(max_workers=args.caption_workers) as ex:
            for i, _ in enumerate(ex.map(paced, todo), 1):
                if i % 10 == 0 or i == len(todo):
                    print(f"  {i}/{len(todo)}", flush=True)
    elif args.source == "captions":
        for i, vid in enumerate(todo, 1):
            work(vid)
            if i % 10 == 0 or i == len(todo):
                print(f"  {i}/{len(todo)}", flush=True)
            polite_sleep(2.0)  # slow on purpose: avoid YouTube bot-blocks
    else:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            for i, _ in enumerate(ex.map(work, todo), 1):
                if i % 10 == 0 or i == len(todo):
                    print(f"  {i}/{len(todo)}", flush=True)

    export_dataset(videos)


def export_dataset(videos: pd.DataFrame):
    """data/dataset.csv: videos whose YouTube captions meet the inclusion rule (src.common.exclusion_reason).
    Excluded videos go to data/dataset_excluded.csv with the reason, for the paper's accounting."""
    def read(v):
        p = DATA / "transcripts" / "captions" / f"{v}.txt"
        return p.read_text(encoding="utf-8").strip() if p.exists() else None

    text = videos.video_id.map(read)
    reason = text.map(exclusion_reason)
    pending = text.isna()
    reason[pending] = "not_checked_yet"
    keep = reason.isna()
    out = videos.assign(transcript=text, transcript_source="captions", transcript_words=text.map(transcript_words))
    out[keep].to_csv(DATA / "dataset.csv", index=False, encoding="utf-8-sig")
    out[~keep].drop(columns=["transcript"]).assign(reason=reason[~keep]).to_csv(
        DATA / "dataset_excluded.csv", index=False, encoding="utf-8-sig")
    print(f"wrote {DATA / 'dataset.csv'}: kept {keep.sum()}/{len(videos)}; "
          f"by format {out[keep].format.value_counts().to_dict()}; excluded {reason[~keep].value_counts().to_dict()}")

if __name__ == "__main__":
    main()
