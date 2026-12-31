"""Frozen text embeddings for the supervised fusion baselines.

    ../.venv/bin/python bench/embed_text.py --encoder bge_m3 --field title [--device cuda] [--batch 32]

Encoders (Hugging Face Hub, frozen, no fine-tuning):
  bge_m3      BAAI/bge-m3, multilingual (incl. Bengali), up to 8,192 tokens; dense CLS embedding, L2-normalised.
  banglabert  csebuetnlp/banglabert (ELECTRA, 512 tokens); mean of the last hidden layer over tokens.
Fields:
  title       the video title.
  transcript  the full caption transcript with the benchmark's cap (first 70,000 + last 30,000 characters if longer
              than 100,000), split into windows of --window tokens; the video's embedding is the mean of its window
              embeddings (then L2-normalised for bge_m3).
Rows follow video_id in sorted order (the same order as bench/thumb_baselines.py). Output:
bench/results/text_features/{encoder}__{field}.npy, plus a .ids.txt file with the row order.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from transformers import AutoModel, AutoTokenizer

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "bench/results/text_features"
ENCODERS = {"bge_m3": ("BAAI/bge-m3", "cls"), "banglabert": ("csebuetnlp/banglabert", "mean")}
CAP, HEAD, TAIL = 100_000, 70_000, 30_000


def transcript(vid):
    t = (ROOT / f"data/transcripts/captions/{vid}.txt").read_text(encoding="utf-8").strip()
    return t[:HEAD] + " " + t[-TAIL:] if len(t) > CAP else t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--encoder", choices=list(ENCODERS), required=True)
    ap.add_argument("--field", choices=["title", "transcript"], required=True)
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--window", type=int, default=512, help="tokens per transcript window")
    ap.add_argument("--limit", type=int, default=None, help="first N videos only (smoke test)")
    a = ap.parse_args()

    hub_id, pool = ENCODERS[a.encoder]
    tok = AutoTokenizer.from_pretrained(hub_id)
    model = AutoModel.from_pretrained(hub_id).to(a.device).eval()
    if a.device == "cuda":
        model = model.half()
    maxlen = min(a.window if a.field == "transcript" else 128, tok.model_max_length)

    L = pd.read_csv(ROOT / "data/labeled/labeled_3x_2026-12-30.csv")[["video_id", "title"]]
    L = L.sort_values("video_id").reset_index(drop=True)
    if a.limit:
        L = L.head(a.limit)

    # each video -> list of text pieces; pieces are embedded in batches, then averaged per video
    pieces, owner = [], []
    for i, r in enumerate(L.itertuples()):
        if a.field == "title":
            pieces.append(str(r.title))
            owner.append(i)
        else:
            ids = tok(transcript(r.video_id), add_special_tokens=False)["input_ids"]
            step = maxlen - 2
            for s in range(0, max(1, len(ids)), step):
                pieces.append(tok.decode(ids[s:s + step]))
                owner.append(i)
    print(f"{a.encoder} {a.field}: {len(L)} videos, {len(pieces)} pieces, device {a.device}", flush=True)

    order = np.argsort([len(p) for p in pieces])  # batch similar lengths together
    E = np.zeros((len(pieces), model.config.hidden_size), dtype=np.float32)
    with torch.inference_mode():
        for b in range(0, len(order), a.batch):
            idx = order[b:b + a.batch]
            enc = tok([pieces[j] for j in idx], padding=True, truncation=True, max_length=maxlen,
                      return_tensors="pt").to(a.device)
            h = model(**enc).last_hidden_state.float()
            if pool == "cls":
                e = h[:, 0]
            else:
                m = enc["attention_mask"].unsqueeze(-1).float()
                e = (h * m).sum(1) / m.sum(1)
            E[idx] = e.cpu().numpy()
            if (b // a.batch) % 50 == 0:
                print(f"  {b}/{len(pieces)}", flush=True)

    owner = np.array(owner)
    X = np.stack([E[owner == i].mean(0) for i in range(len(L))])
    if pool == "cls":
        X /= np.linalg.norm(X, axis=1, keepdims=True)
    out = OUT / "smoke" if a.limit else OUT   # smoke tests never land next to the full feature files
    out.mkdir(parents=True, exist_ok=True)
    stem = f"{a.encoder}__{a.field}" + (f"__first{a.limit}" if a.limit else "")
    np.save(out / f"{stem}.npy", X)
    (out / f"{stem}.ids.txt").write_text("\n".join(L.video_id) + "\n")
    print(f"saved {OUT / stem}.npy {X.shape}")


if __name__ == "__main__":
    main()
