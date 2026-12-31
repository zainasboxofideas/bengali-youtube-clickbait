"""Spoken-language check for a channel: Gemini listens to the first minute of its most recent
regular upload(s), straight from the YouTube URL (nothing is downloaded locally).

Used by discover_channels.py for channels whose titles are mostly Latin script, where neither
the title script nor YouTube's caption-language label is reliable.
"""
import json
import os

from dotenv import load_dotenv

from src.common import DATA, ROOT

CACHE = DATA / "cache" / "discovery"
MODEL = "gemini-2.5-flash"
PROMPT = ("What language is mainly spoken in this video? Reply with only the ISO 639-1 code "
          "(e.g. bn, hi, en, ur). If there is no speech, reply: none")
_client = None


def client():
    global _client
    if _client is None:
        from google import genai
        load_dotenv(ROOT / ".env")
        _client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    return _client


def video_language(video_id: str, seconds: int = 60) -> str:
    from google.genai import types
    resp = client().models.generate_content(
        model=MODEL,
        contents=types.Content(parts=[
            types.Part(file_data=types.FileData(file_uri=f"https://www.youtube.com/watch?v={video_id}"),
                       video_metadata=types.VideoMetadata(start_offset="0s", end_offset=f"{seconds}s")),
            types.Part(text=PROMPT)]),
        config=types.GenerateContentConfig(temperature=0, media_resolution="MEDIA_RESOLUTION_LOW"),
    )
    return (resp.text or "").strip().lower()[:5]


def channel_language(api, channel_id: str, n_videos: int = 2) -> list[str]:
    """Languages of the channel's n most recent regular uploads (cached)."""
    cache = CACHE / f"gemini_lang_{channel_id}.json"
    if cache.exists():
        return json.loads(cache.read_text())
    try:
        items = api.get("playlistItems", part="contentDetails", playlistId="UULF" + channel_id[2:],
                        maxResults=n_videos).get("items", [])
    except Exception:  # noqa: BLE001 - API error or network timeout: treat as unchecked, retried next run
        return ["err:listing"]
    langs = []
    for i in items:
        try:
            langs.append(video_language(i["contentDetails"]["videoId"]))
        except Exception as e:  # noqa: BLE001 - record and move on; cached as error
            langs.append(f"err:{type(e).__name__}")
    if not any(l.startswith("err") for l in langs):
        cache.write_text(json.dumps(langs))
    return langs
