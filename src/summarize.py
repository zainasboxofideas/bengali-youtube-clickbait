"""Bengali AI summaries of each video's transcript, shown to labelers next to the full transcript.

Design (see docs/DECISIONS.md, 2026-12-02):
- The model sees ONLY the transcript: no title, thumbnail, channel or tags. The summary therefore describes
  the content independently of the packaging, and cannot echo or judge the title's claims.
- Neutral and descriptive: no opinion on quality, truth, or clickbait.
- One paragraph, at most 200 words as stated in the prompt (no post-filtering; long videos can run to ~300), in Bengali, strictly in the order things are said in the video
  (chronological), so labelers can see when a topic only appears at the end.

    python src/summarize.py --limit 5          # try a few
    python src/summarize.py                    # all of data/dataset.csv (resumable)
Output: data/summaries/<video_id>.txt
"""
import argparse
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.common import DATA, ROOT  # noqa: E402

OUT = DATA / "summaries"
MODEL = "gemini-2.5-flash"
MAX_TRANSCRIPT_CHARS = 50_000      # ~ the first hour of speech; 192 of 7,721 videos are longer
MAX_WORDS = 200   # stated in the prompt only; the model overshoots on long videos (median 189, 90% ≤ 272), accepted by the PI
_client = None

PROMPT = """নিচে একটি বাংলা ইউটিউব ভিডিওর স্বয়ংক্রিয় প্রতিলিপি (YouTube auto-captions) দেওয়া হলো। এতে যতিচিহ্ন নেই
এবং কিছু শব্দ ভুলভাবে লেখা থাকতে পারে।

Write a summary of what is actually said in this video, IN BENGALI (বাংলা), for a reader who will not read the
transcript. Rules:
- ONE single paragraph of at most {max_words} words (aim for {target} or fewer); shorter is fine for short videos.
  Plain, simple Bengali.
  No headings, no bullet points, no separate sections.
- Keep strict chronological order: describe things in the same order they are said in the video.
- Be strictly neutral and descriptive: do NOT judge the video's quality, truthfulness, or whether it is
  clickbait, and do not add facts that are not in the transcript.
- Mention concrete specifics that are said (names, numbers, places, claims, products, prices, offers).
- If a large part is music, silence, unclear speech, or an advertisement/promotion, say so briefly.
- If the transcript is cut off ("[... transcript truncated ...]"), say that the summary covers only the first part.
- Output only the summary text, no heading.

প্রতিলিপি:
{transcript}"""


def client():
    global _client
    if _client is None:
        from google import genai
        load_dotenv(ROOT / ".env")
        _client = genai.Client(api_key=os.environ["GEMINI_API_KEY"], http_options={"api_version": "v1beta"})
    return _client


def summarize(video_id: str, transcript: str) -> str:
    from google.genai import types
    path = OUT / f"{video_id}.txt"
    if path.exists():
        return path.read_text(encoding="utf-8")
    if len(transcript) > MAX_TRANSCRIPT_CHARS:
        transcript = transcript[:MAX_TRANSCRIPT_CHARS] + "\n[... transcript truncated ...]"
    for attempt in range(4):
        try:
            resp = client().models.generate_content(
                model=MODEL, contents=PROMPT.format(max_words=MAX_WORDS, target=MAX_WORDS - 30, transcript=transcript),
                config=types.GenerateContentConfig(temperature=0.2, max_output_tokens=4096))
            text = (resp.text or "").strip()
            if not text:
                raise ValueError("empty response")
            break
        except Exception:  # noqa: BLE001 - transient network/5xx/empty: back off and retry
            if attempt == 3:
                raise
            time.sleep(5 * (attempt + 1))
    path.write_text(text, encoding="utf-8")
    return text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    client()
    d = pd.read_csv(DATA / "dataset.csv", usecols=["video_id", "transcript"])
    todo = d[~d.video_id.map(lambda v: (OUT / f"{v}.txt").exists())]
    if args.limit:
        todo = todo.sample(min(args.limit, len(todo)), random_state=7)
    print(f"{len(todo)} to summarize", flush=True)
    errors = 0
    with ThreadPoolExecutor(args.workers) as pool:
        futs = {pool.submit(summarize, r.video_id, r.transcript): r.video_id for r in todo.itertuples()}
        for i, f in enumerate(as_completed(futs), 1):
            try:
                f.result()
            except Exception as e:  # noqa: BLE001 - logged; re-run retries
                errors += 1
                print(f"error {futs[f]}: {type(e).__name__}: {str(e)[:120]}", flush=True)
            if i % 100 == 0:
                print(f"  {i}/{len(todo)}", flush=True)
    words = [len((OUT / f"{v}.txt").read_text(encoding="utf-8").split()) for v in d.video_id
             if (OUT / f"{v}.txt").exists()]
    print(f"done; {errors} errors; {len(words)} summaries; words median {sorted(words)[len(words)//2]}, "
          f"max {max(words)}, over {MAX_WORDS}: {sum(w > MAX_WORDS for w in words)}")


if __name__ == "__main__":
    main()
