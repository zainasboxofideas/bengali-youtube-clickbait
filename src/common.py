import re
import time
from pathlib import Path

import yt_dlp

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CONFIG = ROOT / "config"

BENGALI = re.compile(r"[ঀ-৿]")
LATIN = re.compile(r"[A-Za-z]")


def bengali_ratio(texts: list[str]) -> float:
    """Share of letters (Bengali + Latin) that are Bengali script, over all texts."""
    s = " ".join(t or "" for t in texts)
    b, l = len(BENGALI.findall(s)), len(LATIN.findall(s))
    return b / (b + l) if b + l else 0.0


MIN_TRANSCRIPT_WORDS = 20     # inclusion rule (docs/DECISIONS.md): >= 20 words of captions ...
MIN_TRANSCRIPT_BENGALI = 0.5  # ... and mostly Bengali script
_TAG = re.compile(r"\[[^\]\n]{1,30}\]")   # [মিউজিক], [হাসি], ...


def transcript_words(text: str | None) -> int:
    """Words in a transcript, not counting bracketed sound tags like [মিউজিক]."""
    return len(_TAG.sub(" ", text).split()) if isinstance(text, str) else 0


def exclusion_reason(text: str | None) -> str | None:
    """None if the transcript meets the inclusion rule, else why it doesn't."""
    if not isinstance(text, str) or text.strip() in ("", "[UNAVAILABLE]", "[NO_SPEECH]"):
        return "no_captions"
    if transcript_words(text) < MIN_TRANSCRIPT_WORDS:
        return "too_short"
    if bengali_ratio([text]) < MIN_TRANSCRIPT_BENGALI:
        return "not_bengali_script"
    return None


def ydl(**opts) -> yt_dlp.YoutubeDL:
    base = {"quiet": True, "no_warnings": True, "skip_download": True, "ignoreerrors": True, "noprogress": True}
    base.update(opts)
    return yt_dlp.YoutubeDL(base)


def polite_sleep(sec: float = 1.0):
    time.sleep(sec)


def other_script_ratio(text: str) -> float:
    """Share of letters in a script other than Bengali or Latin (Devanagari, Odia, Arabic, ...)."""
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return 0.0
    other = sum(1 for c in letters if not (BENGALI.match(c) or LATIN.match(c)))
    return other / len(letters)
