"""Rebalancing loop (PI, 2026-12-11): scrape -> captions -> summaries -> Gemini prescreen -> expand the most
clickbait-prone channels, until the pool holds enough Gemini-flagged clickbait.

Starter target (PI): 5,000 videos with >= 50% Gemini clickbait (2,500 + 2,500), so that Claude, agreeing with
roughly half to a quarter of Gemini's flags, leaves >= 25% agreed clickbait. A channel counts for at most
CAP_SHARE of the clickbait class (PI: 5%), i.e. 125 of 2,500 Gemini flags.

    setsid nohup ../.venv/bin/python scripts/rebalance_loop.py > /dev/null 2>&1 < /dev/null &

Idempotent and resumable: every step skips finished videos, so the loop can be killed and restarted at any
point. Log: data_rebalance_loop.log (lines starting with STATUS/ROUND/WARN/ERROR/DONE are for the monitor);
state: data/rebalance_status.json.
"""
import datetime as dt
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
PY = str(ROOT.parent / ".venv" / "bin" / "python")
LOG = ROOT / "data_rebalance_loop.log"
STATUS = DATA / "rebalance_status.json"

TARGET_CB = 2500            # Gemini-flagged clickbait, counted with the per-channel cap
TARGET_NB = 2500
CAP = int(0.05 * TARGET_CB)  # 125 per channel
MIN_SCREENED = 15            # channel needs this many screened videos before its rate is trusted
MIN_RATE = {"politics_talkshow": 0.15}   # political channels matter (PI): a slightly lower bar
DEFAULT_MIN_RATE = 0.20
MAX_EXTRA = 75               # most new videos per channel per round (spreads expansion over more channels)
WINDOW_DAYS = 1095           # expansions sample from the channel's last 3 years
CAPTION_WORKERS = 2
MARGIN = 1.5                 # expansion aims at 1.5x the remaining deficit (caption losses, rate noise)


def log(msg: str):
    line = f"[{dt.datetime.now():%m-%d %H:%M}] {msg}"
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def run(args: list[str], logfile: str) -> tuple[int, str]:
    """Run a pipeline step, appending its output to logfile; return (exit code, output)."""
    p = subprocess.run([PY, *args], cwd=ROOT, capture_output=True, text=True)
    out = p.stdout + p.stderr
    with (ROOT / logfile).open("a", encoding="utf-8") as f:
        f.write(out)
    return p.returncode, out


def wait_for_scrapers():
    while subprocess.run(["pgrep", "-f", "src/scrape_videos.py"], capture_output=True).returncode == 0:
        time.sleep(60)


def sleep_until_quota_reset():
    """YouTube API quota resets at midnight Pacific; wait until 00:15 Pacific."""
    try:
        from zoneinfo import ZoneInfo
        now = dt.datetime.now(ZoneInfo("America/Los_Angeles"))
    except Exception:  # noqa: BLE001
        now = dt.datetime.now()
    nxt = (now + dt.timedelta(days=1)).replace(hour=0, minute=15, second=0, microsecond=0)
    secs = (nxt - now).total_seconds()
    log(f"WARN YouTube quota exhausted; sleeping {secs / 3600:.1f} h until it resets")
    time.sleep(secs)


def process_new():
    """Captions (+ dataset.csv rebuild), summaries, Gemini prescreen for every video not done yet."""
    code, out = run(["src/transcribe.py", "--source", "captions", "--caption-workers", str(CAPTION_WORKERS)],
                    "data_rebalance_chain.log")
    m = re.search(r"(\d+) videos to transcribe", out)
    errs = out.count(": ERROR ")
    tried = int(m.group(1)) if m else 0
    log(f"captions: {tried} tried, {errs} errors, exit {code}")
    if tried and errs > 0.3 * tried:
        log(f"WARN many caption errors ({errs}/{tried}); possible YouTube bot-block, pausing 1 h")
        time.sleep(3600)
    code, out = run(["src/summarize.py", "--workers", "6"], "data_rebalance_chain.log")
    log(f"summaries: exit {code} ({(re.search(r'(\d+) to summarize', out) or [None, '?'])[1]} to do)")
    code, out = run(["scripts/prescreen_extra.py", "--n", "1000000", "--workers", "10"], "data_rebalance_chain.log")
    tail = out.strip().splitlines()[-1] if out.strip() else ""
    log(f"gemini prescreen: exit {code}; {tail[:160]}")
    if code != 0:
        log("ERROR gemini prescreen failed; see data_rebalance_chain.log")


def channel_stats() -> pd.DataFrame:
    v = pd.read_csv(DATA / "videos.csv", usecols=["video_id", "channel", "category", "metadata"])
    v["channel_id"] = v.metadata.map(lambda m: json.loads(m).get("channel_id") if isinstance(m, str) else None)
    ds = set(pd.read_csv(DATA / "dataset.csv", usecols=["video_id"]).video_id)
    g = {}
    for p in (DATA / "prescreen_v2").glob("*.json"):
        try:
            g[p.stem] = json.loads(p.read_text())["label"]
        except Exception:  # noqa: BLE001
            pass
    v["in_ds"] = v.video_id.isin(ds)
    v["gem"] = v.video_id.map(g)
    s = v.groupby("channel_id").agg(channel=("channel", "first"), category=("category", "first"),
                                    scraped=("video_id", "size"), in_ds=("in_ds", "sum"),
                                    screened=("gem", "count"), cb=("gem", "sum"))
    s["rate"] = s.cb / s.screened.where(s.screened > 0)
    s["capped_cb"] = s.cb.clip(upper=CAP)
    s["nb"] = s.screened - s.cb
    return s


def available_uploads(cid: str) -> int | None:
    p = DATA / "cache" / "uploads" / f"{cid}_last{WINDOW_DAYS}d.json"
    return len(json.loads(p.read_text())["items"]) if p.exists() else None


def expand(s: pd.DataFrame, rnd: int, deficit: int) -> int:
    """Scrape more videos from channels whose Gemini rate clears the bar and that are under the cap: highest rate
    first, only until the expected new flags cover MARGIN x the deficit (so a round doesn't overshoot)."""
    thr = s.category.map(MIN_RATE).fillna(DEFAULT_MIN_RATE)
    c = s[(s.screened >= MIN_SCREENED) & (s.rate >= thr) & (s.cb < CAP)].sort_values("rate", ascending=False)
    rows, expected = [], 0.0
    for cid, r in c.iterrows():
        if expected >= MARGIN * deficit:
            break
        avail = available_uploads(cid)
        if avail is not None and r.scraped >= avail:
            continue  # nothing left in the 3-year window
        keep = max(r.in_ds / r.scraped, 0.3)       # share of scraped videos that pass the caption rule
        need = (MARGIN * deficit - expected) / (r.rate * keep)       # videos to cover the rest of the deficit
        extra = int(min(MAX_EXTRA, (CAP - r.cb) / (r.rate * keep), max(50, need)))
        expected += min(extra * r.rate * keep, CAP - r.cb)
        n = int(-(-(r.scraped + extra) // 50) * 50)   # round up to 50 so channels share scrape runs
        rows.append({"channel_id": cid, "channel": r.channel, "category": r.category, "n": n})
    if not rows:
        return 0
    todo = pd.DataFrame(rows)
    log(f"ROUND {rnd}: deficit {deficit}, expecting ~{expected:.0f} new flags from {len(todo)} channels ("
        + ", ".join(f"{k} {v}" for k, v in todo.category.value_counts().items()) + ")")
    for n, grp in todo.groupby("n"):
        f = DATA / "cache" / f"rebalance_expand_r{rnd}_n{n}.csv"
        grp[["channel_id", "channel", "category"]].to_csv(f, index=False)
        while True:
            code, out = run(["src/scrape_videos.py", "--channels", str(f), "--videos-per-channel", str(n),
                             "--window-days", str(WINDOW_DAYS), "--batch", f"rebalance_expand{rnd}"],
                            "data_rebalance_scrape_expand.log")
            if "QuotaExceeded" in out or "quota exhausted" in out:
                sleep_until_quota_reset()
                continue
            if code != 0:
                log(f"ERROR scrape round {rnd} n={n} exit {code}: {out.strip().splitlines()[-1][:160] if out.strip() else ''}")
            break
    return len(todo)


def main():
    log("loop started")
    rnd = 0
    while True:
        wait_for_scrapers()
        process_new()
        s = channel_stats()
        capped, nb = int(s.capped_cb.sum()), int(s.nb.sum())
        state = {"time": dt.datetime.now().isoformat(timespec="seconds"), "round": rnd,
                 "videos_scraped": int(s.scraped.sum()), "in_dataset": int(s.in_ds.sum()),
                 "screened": int(s.screened.sum()), "gemini_cb": int(s.cb.sum()),
                 "gemini_cb_capped": capped, "gemini_nb": nb, "target_cb": TARGET_CB, "cap": CAP,
                 "channels_at_cap": int((s.cb >= CAP).sum())}
        STATUS.write_text(json.dumps(state, indent=1))
        log(f"STATUS round {rnd}: scraped {state['videos_scraped']}, dataset {state['in_dataset']}, screened "
            f"{state['screened']}, Gemini clickbait {state['gemini_cb']} (capped {capped}/{TARGET_CB}), "
            f"not clickbait {nb}, channels at cap {state['channels_at_cap']}")
        if capped >= TARGET_CB and nb >= TARGET_NB:
            log("DONE starter target reached")
            return
        rnd += 1
        if expand(s, rnd, max(TARGET_CB - capped, 0) or 100) == 0:
            log("DONE no channel left to expand: new channel discovery needed (stopping)")
            return


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # noqa: BLE001
        log(f"ERROR loop crashed: {type(e).__name__}: {e}")
        raise
