#!/bin/bash
# Rebalancing (2026-12-11): after new videos are scraped into data/videos.jsonl, fetch captions, rebuild
# data/dataset.csv (inclusion rule), summarize, and Gemini-screen every new dataset video. All steps are
# resumable and skip finished videos. Usage: nohup scripts/run_rebalance_chain.sh &
cd "$(dirname "$0")/.."
PY=../.venv/bin/python
LOG=data_rebalance_chain.log
log() { echo "[$(date '+%m-%d %H:%M')] $*" >> $LOG; }
log "chain started"
while pgrep -f "src/scrape_videos.py" > /dev/null; do sleep 60; done
log "scrapes done; captions"
$PY src/transcribe.py --source captions >> $LOG 2>&1 || { log "captions failed"; exit 1; }
$PY -c "import sys; sys.path.insert(0, '.'); import pandas as pd; from src.transcribe import export_dataset; export_dataset(pd.read_csv('data/videos.csv'))" >> $LOG 2>&1
log "summaries"
$PY src/summarize.py --workers 6 >> $LOG 2>&1
log "gemini prescreen"
$PY scripts/prescreen_extra.py --n 100000 --workers 10 >> $LOG 2>&1
log "done"
