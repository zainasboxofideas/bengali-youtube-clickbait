"""Run decision models (OpenRouter /v1/decisions) on the benchmark, rubric v1.1.

    ../.venv/bin/python bench/run_decisions.py --models typesafe/jev-1.16 ... --tasks direct rubric [--limit N]

Two tasks, sent as separate requests so neither influences the other:
  direct  one noul question: is this video clickbait?
  rubric  the 10 rubric features of docs/BENCHMARK_RUBRIC.md v1.1, one noul question each, in one request
Inputs (state): title, thumbnail image, full transcript (head 70,000 + tail 30,000 characters if longer than
100,000). Responses are cached one JSON line per (model, task, video) in bench/results/decisions/; reruns skip
cached videos, so the script can be stopped and resumed. Costs come from usage.cost.
"""
import argparse
import base64
import json
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd
import requests
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "bench/results/decisions"
URL = "https://openrouter.ai/api/v1/decisions"
RUBRIC_VERSION = "v1.1"
CAP, HEAD, TAIL = 100_000, 70_000, 30_000
# Fallback (DECISIONS.md 2026-12-30): if a model rejects the request as over its input limit, retry once with a
# shorter transcript. Bengali is ~3 UTF-8 bytes/char, so 100k chars (~300 kB) exceeds e.g. Liquid's 250 kB text limit.
SHORT_CAP, SHORT_HEAD, SHORT_TAIL = 50_000, 35_000, 15_000
LENGTH_ERRORS = ("over the model's input limit", "the limit for the state plus all questions")

DIRECT = {
    "clickbait": {
        "type": "noul",
        "instructions": (
            "Decide whether this YouTube video is clickbait. A video is clickbait when its title or thumbnail is "
            "built to get a click by hiding, exaggerating or misrepresenting what the video contains, so the video "
            "does not deliver what the title or thumbnail promises. The test is the gap between promise and "
            "delivery: a dramatic title that is accurate is not clickbait. The thumbnail counts on its own: an "
            "honest title with a misleading thumbnail is clickbait. Check the THUMBNAIL against the TRANSCRIPT (are "
            "the people, objects or events it shows missing from the video or only a minor part of it; does the "
            "video fail to deliver the outcome it promises; is the image fake or out of context; does text written "
            "on it claim or exaggerate beyond what the video supports) and the TITLE against the TRANSCRIPT (a claim "
            "the video contradicts or never supports; the main point held back and then little or nothing "
            "delivered; alarm or superlatives the video does not justify; the promised topic only in passing, at "
            "the very end, or replaced). Sensational style alone (urgency words, capitals, emoji, arrows, shocked "
            "faces, light hype) is not clickbait when the content matches. Clear satire or comedy is not clickbait "
            "unless a viewer would take a news-style claim as real. Ask: would a typical viewer who clicked feel "
            "fooled? A small doubt is not enough."),
        "criteria": {
            "true": ("Clickbait: a typical viewer who clicked would feel fooled, because the title or thumbnail "
                     "misrepresents, exaggerates or hides what the video delivers."),
            "false": ("Not clickbait: the title and thumbnail give a fair idea of what the video contains, even if "
                      "they are emotional or dramatic."),
        },
    }
}

T, TT, TI = "Compare the THUMBNAIL with the TRANSCRIPT. ", "Look at the THUMBNAIL. ", "Compare the TITLE with the TRANSCRIPT. "
RUBRIC = {k: {"type": "noul", "instructions": v} for k, v in {
    "thumbnail_content_absent": T + "Are the people, objects or events shown in the thumbnail missing from the video, "
                                    "or only a minor part of it?",
    "thumbnail_promise_unmet": T + "Does the video fail to deliver the outcome the thumbnail promises?",
    "thumbnail_image_fake": TT + "Is the thumbnail image fake or out of context (an old photo shown as new, or an "
                                 "edited image presented as real)?",
    "thumbnail_text_misleading": "Compare text written on the THUMBNAIL with the TRANSCRIPT. Does the thumbnail text "
                                 "state or imply something the video contradicts, never supports, or exaggerates? If "
                                 "the thumbnail has no text, the answer is no.",
    "title_false_claim": TI + "Does the title state something the video contradicts or never supports?",
    "title_withheld_payoff": TI + "Does the title hold back the main point to force a click, and the video then gives "
                                  "little or nothing? A question title that the video answers does not count.",
    "title_overhyped": TI + "Does the title use alarm or superlatives that the video does not justify, stated as fact?",
    "title_bait_and_switch": TI + "Is the topic the title promises only mentioned in passing, left to the very end, or "
                                  "replaced by something else (often an advertisement)?",
    "sensational_style": "Look at the TITLE and THUMBNAIL only. Do they use a sensational style (urgency words, ALL "
                         "CAPS, emoji, arrows or circles, shocked faces, light hype), regardless of whether the "
                         "content matches?",
    "satire_or_comedy": "Is the video clearly comedy or satire, recognisable as such from its title, thumbnail or "
                        "content?",
}.items()}
TASKS = {"direct": DIRECT, "rubric": RUBRIC}


def transcript(vid, short=False):
    cap, head, tail = (SHORT_CAP, SHORT_HEAD, SHORT_TAIL) if short else (CAP, HEAD, TAIL)
    t = (ROOT / f"data/transcripts/captions/{vid}.txt").read_text(encoding="utf-8").strip()
    if len(t) > cap:
        t = t[:head] + " [… middle of transcript omitted …] " + t[-tail:]
    return t


def state(row, short=False):
    img = base64.b64encode((ROOT / f"data/thumbnails/{row.video_id}.jpg").read_bytes()).decode()
    return [
        f"TITLE: {row.title}",
        "THUMBNAIL (image; may contain Bengali text):",
        {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + img}},
        "TRANSCRIPT (YouTube Bengali auto-captions: no punctuation, may contain recognition errors): "
        + transcript(row.video_id, short),
    ]


def call(session, key, model, row, task):
    body = {"model": model, "state": state(row), "questions": TASKS[task]}
    err, short = None, False
    for attempt in range(6):
        try:
            r = session.post(URL, headers={"Authorization": f"Bearer {key}"}, json=body, timeout=180)
            if r.ok:
                j = r.json()
                ans = {q: a.get("noul") for q, a in j.get("answers", {}).items()}
                return {"video_id": row.video_id, "model": model, "task": task, "rubric": RUBRIC_VERSION,
                        "answers": ans, "raw": j.get("answers"), "usage": j.get("usage"),
                        "served_model": j.get("model"), "provider": j.get("provider"), "truncated": j.get("truncated"),
                        "transcript_fallback": short, "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
            err = f"{r.status_code}: {r.text[:300]}"
            if not short and any(e in r.text for e in LENGTH_ERRORS):
                short = True
                body["state"] = state(row, short=True)
                continue
            if r.status_code in (400, 401, 402, 403, 413) and "moderation" not in r.text:
                break  # not retryable (the OpenAI image-moderation 400 is intermittent, so it is retried)
        except requests.RequestException as e:
            err = repr(e)[:300]
        time.sleep(min(60, 2 ** attempt))
    return {"video_id": row.video_id, "model": model, "task": task, "rubric": RUBRIC_VERSION, "error": err,
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", required=True)
    ap.add_argument("--tasks", nargs="+", default=["direct", "rubric"])
    ap.add_argument("--limit", type=int, default=None, help="first N videos (by fold, then video_id)")
    ap.add_argument("--workers", type=int, default=6, help="concurrent requests per model")
    ap.add_argument("--budget", type=float, default=60.0, help="stop when this run's spend passes this many $")
    a = ap.parse_args()

    key = dotenv_values(ROOT / ".env")["OPENROUTER_API_KEY"]
    L = pd.read_csv(ROOT / "data/labeled/labeled_3x_2026-12-30.csv")[["video_id", "title"]]
    F = pd.read_csv(ROOT / "data/splits/folds_v1.csv")[["video_id", "fold"]]
    V = L.merge(F, on="video_id").sort_values(["fold", "video_id"])
    # fold 5 first, so the official test set finishes earliest
    V = pd.concat([V[V.fold == 5], V[V.fold != 5]])
    if a.limit:
        V = V.head(a.limit)
    OUT.mkdir(parents=True, exist_ok=True)

    spent, lock, stop = [0.0], threading.Lock(), threading.Event()
    jobs = []
    for m in a.models:
        for t in a.tasks:
            path = OUT / f"{m.replace('/', '__')}__{t}.jsonl"
            done = set()
            if path.exists():
                for ln in path.open():
                    d = json.loads(ln)
                    if "error" not in d:
                        done.add(d["video_id"])
            todo = [r for r in V.itertuples() if r.video_id not in done]
            jobs.append((m, t, path, todo))
            print(f"{m} {t}: {len(done)} cached, {len(todo)} to run", flush=True)

    def run_job(m, t, path, todo):
        s = requests.Session()
        n = err = 0
        with ThreadPoolExecutor(a.workers) as ex, path.open("a") as fh:
            futs = [ex.submit(call, s, key, m, r, t) for r in todo]
            for f in as_completed(futs):
                if f.cancelled():   # not started before the budget stop; nothing was paid for
                    continue
                d = f.result()   # requests already in flight still finish and are written
                with lock:
                    fh.write(json.dumps(d, ensure_ascii=False) + "\n")
                    fh.flush()
                    spent[0] += ((d.get("usage") or {}).get("cost") or 0)
                    if spent[0] > a.budget and not stop.is_set():
                        stop.set()
                        print(f"BUDGET {a.budget} reached; stopping", flush=True)
                n += 1
                err += "error" in d
                if stop.is_set():
                    for g in futs:
                        g.cancel()
                if n % 250 == 0:
                    print(f"{m} {t}: {n}/{len(todo)} done, {err} errors, total spent ${spent[0]:.2f}", flush=True)
        print(f"FINISHED {m} {t}: {n} done, {err} errors", flush=True)

    with ThreadPoolExecutor(len(jobs)) as ex:
        list(ex.map(lambda j: run_job(*j), jobs))
    print(f"total spent this run: ${spent[0]:.4f}")


if __name__ == "__main__":
    main()
