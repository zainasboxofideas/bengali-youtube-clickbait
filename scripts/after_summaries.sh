#!/bin/bash
# Wait for the summary job (PID $1) to finish, then load summaries into the real labeling DB.
cd "$(dirname "$0")/.."
while kill -0 "$1" 2>/dev/null; do sleep 30; done
../.venv/bin/python src/summarize.py --workers 4 >> data_summaries.log 2>&1   # retry any failures
../.venv/bin/python labeling_site/import_items.py >> data_summaries.log 2>&1
echo "[$(date +%H:%M)] summaries loaded into labeling site" >> data_summaries.log
