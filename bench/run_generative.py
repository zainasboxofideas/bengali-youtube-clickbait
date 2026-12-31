"""Run generative multimodal LLMs (OpenRouter chat completions) on the benchmark, rubric v1.1.

    ../.venv/bin/python bench/run_generative.py --models anthropic/claude-haiku-5.5 ... --split pilot|train|test

Same inputs and the same frozen question wording as bench/run_decisions.py (imported from it), so decision and
generative models differ only in how the answer is returned:
  direct  the DIRECT clickbait question with its true/false criteria; the model returns a probability 0-100
  rubric  the 10 RUBRIC feature questions; the model returns a probability 0-100 for each
Answers are JSON. Temperature 0; reasoning effort "low" for every model that supports reasoning (recorded in usage).

Splits:
  test   fold 5, the official test set
  train  250 videos from folds 1-4 (stratified by label, seed 2026): training rows for the rubric classifier and
         for tuning the direct task's decision cutoff.
         The decision-model learning curve shows 250 training rows reach within 0.01 macro-F1 of ~4,000.
  pilot  the first 50 videos of the train sample, used only to check parsing and measure cost.
Responses are cached one JSON line per (model, task, video) in bench/results/generative/; reruns skip cached videos.
"""
import argparse
import json
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd
import requests
from dotenv import dotenv_values

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_decisions import DIRECT, RUBRIC, RUBRIC_VERSION, state  # noqa: E402  frozen wording and inputs

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "bench/results/generative"
URL = "https://openrouter.ai/api/v1/chat/completions"
TRAIN_SAMPLE = ROOT / "data/splits/generative_train_v1.csv"

d = DIRECT["clickbait"]
PROMPTS = {
    "direct": (
        d["instructions"] + "\n\n"
        f"Yes means: {d['criteria']['true']}\nNo means: {d['criteria']['false']}\n\n"
        "Give the probability (an integer from 0 to 100) that the answer is yes. Reply with only this JSON object "
        'and nothing else: {"clickbait": <0-100>}'),
    "rubric": (
        "Answer each of the following questions about this video. For each, give the probability (an integer from "
        "0 to 100) that the answer is yes.\n\n"
        + "\n".join(f"{k}: {q['instructions']}" for k, q in RUBRIC.items())
        + "\n\nReply with only this JSON object and nothing else: {"
        + ", ".join(f'"{k}": <0-100>' for k in RUBRIC) + "}"),
}
KEYS = {"direct": ["clickbait"], "rubric": list(RUBRIC)}


def train_sample():
    if not TRAIN_SAMPLE.exists():
        L = pd.read_csv(ROOT / "data/labeled/labeled_3x_2026-12-30.csv")[["video_id", "label"]]
        F = pd.read_csv(ROOT / "data/splits/folds_v1.csv")[["video_id", "fold"]]
        V = L.merge(F, on="video_id")
        V = V[V.fold != 5]
        S = pd.concat([g.sample(round(250 * len(g) / len(V)), random_state=2026) for _, g in V.groupby("label")])
        S.sample(frac=1, random_state=2026)[["video_id", "fold", "label"]].to_csv(TRAIN_SAMPLE, index=False)
    return pd.read_csv(TRAIN_SAMPLE).video_id.tolist()


def messages(row, task):
    parts = []
    for p in state(row):
        parts.append({"type": "text", "text": p} if isinstance(p, str) else p)
    parts.append({"type": "text", "text": PROMPTS[task]})
    return [{"role": "user", "content": parts}]


def parse(text, task):
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        return None
    try:
        j = json.loads(m.group(0))
        out = {k: float(j[k]) / 100 for k in KEYS[task]}
    except (ValueError, KeyError, TypeError):
        return None
    return out if all(0 <= v <= 1 for v in out.values()) else None


def call(session, key, model, row, task):
    body = {"model": model, "messages": messages(row, task), "temperature": 0, "max_tokens": 4000,
            "reasoning": {"effort": "low"}, "usage": {"include": True}}
    err, spent = None, 0.0
    attempt, waits = 0, 0
    while attempt < 6:
        try:
            r = session.post(URL, headers={"Authorization": f"Bearer {key}"}, json=body, timeout=300)
            if r.ok:
                j = r.json()
                if "choices" not in j:
                    err = f"no choices: {json.dumps(j)[:300]}"
                else:
                    u = j.get("usage") or {}
                    spent += u.get("cost") or 0
                    text = j["choices"][0]["message"].get("content") or ""
                    ans = parse(text, task)
                    rec = {"video_id": row.video_id, "model": model, "task": task, "rubric": RUBRIC_VERSION,
                           "usage": u, "cost_total": spent, "served_model": j.get("model"),
                           "provider": j.get("provider"), "finish_reason": j["choices"][0].get("finish_reason"),
                           "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
                    if ans is not None:
                        return {**rec, "answers": ans, "text": text[:2000]}
                    err = f"unparseable: {text[:300]!r}"
                    if attempt >= 1:  # one retry for an unparseable answer, then give up
                        return {**rec, "error": err}
            else:
                err = f"{r.status_code}: {r.text[:300]}"
                if r.status_code == 402 and waits < 40:  # out of credit (any wording): wait for a top-up
                    waits += 1
                    time.sleep(90)
                    continue
                if r.status_code in (400, 401, 402, 403, 413, 422) and "moderation" not in r.text:
                    break
        except requests.RequestException as e:
            err = repr(e)[:300]
        time.sleep(min(60, 2 ** attempt))
        attempt += 1
    return {"video_id": row.video_id, "model": model, "task": task, "rubric": RUBRIC_VERSION, "error": err,
            "cost_total": spent, "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", required=True)
    ap.add_argument("--tasks", nargs="+", default=["direct", "rubric"])
    ap.add_argument("--split", choices=["pilot", "train", "test"], required=True)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--budget", type=float, required=True, help="stop when this run's spend passes this many $")
    a = ap.parse_args()

    key = dotenv_values(ROOT / ".env")["OPENROUTER_API_KEY"]
    L = pd.read_csv(ROOT / "data/labeled/labeled_3x_2026-12-30.csv")[["video_id", "title"]].set_index("video_id")
    if a.split == "test":
        F = pd.read_csv(ROOT / "data/splits/folds_v1.csv")
        ids = sorted(F[F.fold == 5].video_id)
    else:
        ids = train_sample()[:50] if a.split == "pilot" else train_sample()
    V = L.loc[ids].reset_index()
    OUT.mkdir(parents=True, exist_ok=True)

    spent, lock, stop = [0.0], threading.Lock(), threading.Event()
    jobs = []
    for m in a.models:
        for t in a.tasks:
            path = OUT / f"{m.replace('/', '__').replace(':', '_')}__{t}.jsonl"
            done = set()
            if path.exists():
                done = {json.loads(ln)["video_id"] for ln in path.open() if '"error"' not in ln}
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
                rec = f.result()   # requests already in flight still finish and are written
                with lock:
                    fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    fh.flush()
                    spent[0] += rec.get("cost_total") or 0
                    if spent[0] > a.budget and not stop.is_set():
                        stop.set()
                        print(f"BUDGET {a.budget} reached; stopping", flush=True)
                n += 1
                err += "error" in rec
                if stop.is_set():
                    for g in futs:
                        g.cancel()
                if n % 100 == 0:
                    print(f"{m} {t}: {n}/{len(todo)} done, {err} errors, total spent ${spent[0]:.2f}", flush=True)
        print(f"FINISHED {m} {t}: {n} done, {err} errors", flush=True)

    with ThreadPoolExecutor(max(1, len(jobs))) as ex:
        list(ex.map(lambda j: run_job(*j), jobs))
    print(f"total spent this run: ${spent[0]:.4f}")


if __name__ == "__main__":
    main()
