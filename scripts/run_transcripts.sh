#!/bin/bash
# Resumable caption fetch -> data/dataset.csv (videos meeting the inclusion rule; see docs/DECISIONS.md).
# Safe to re-run after a reboot/sleep (already-fetched videos are skipped). Usage: nohup scripts/run_transcripts.sh &
cd "$(dirname "$0")/.."
PY=../.venv/bin/python
log() { echo "[$(date +%H:%M)] $*" >> data_chain.log; }
log "chain (re)started"
# if a caption job is already running (e.g. started before this script), wait for it instead of racing it
while pgrep -f "src/transcribe.py --source captions" > /dev/null; do sleep 60; done
$PY src/transcribe.py --source captions >> data_captions_shorts.log 2>&1 || { log "captions step failed"; exit 1; }
$PY -c "import sys; sys.path.insert(0, '.'); import pandas as pd; from src.transcribe import export_dataset; export_dataset(pd.read_csv('data/videos.csv'))" >> data_chain.log 2>&1
log "done"
