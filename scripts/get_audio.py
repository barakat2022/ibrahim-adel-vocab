from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
AUDIO_DIR = ROOT / "data" / "audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)


def meta(video_id: str) -> dict:
    url = f"https://www.youtube.com/watch?v={video_id}"
    for extra in ([], ["--extractor-args", "youtube:player_client=web_safari"]):
        proc = subprocess.run(
            ["yt-dlp", "-J", "--skip-download", *extra, url], capture_output=True, timeout=180
        )
        if proc.returncode == 0:
            try:
                return json.loads(proc.stdout.decode("utf-8", errors="replace"))
            except Exception:
                continue
    return {}


def pick_audio(doc: dict) -> list[str]:
    formats = doc.get("formats") or []
    audio = [f for f in formats if f.get("vcodec") == "none" and f.get("ext") in ("m4a", "webm")]
    original = [
        f
        for f in audio
        if (f.get("language") or "").lower().startswith("en")
        and "original" in (f.get("format_note") or "").lower()
    ]
    pool = original or audio
    # prefer m4a, then highest abr, skip storyboards
    pool.sort(key=lambda f: (f.get("ext") == "m4a", f.get("abr") or 0), reverse=True)
    ids = []
    for f in pool:
        if f.get("format_id") and f["format_id"] not in ids:
            ids.append(f["format_id"])
    return ids[:4]


def download(video_id: str) -> str:
    existing = list(AUDIO_DIR.glob(f"{video_id}.*"))
    if existing:
        return f"cached {existing[0].name}"
    doc = meta(video_id)
    if not doc:
        return "no metadata"
    for fmt in pick_audio(doc):
        url = f"https://www.youtube.com/watch?v={video_id}"
        proc = subprocess.run(
            ["yt-dlp", "--no-playlist", "-f", fmt, "-o", str(AUDIO_DIR / "%(id)s.%(ext)s"), url],
            capture_output=True,
            timeout=600,
        )
        files = list(AUDIO_DIR.glob(f"{video_id}.*"))
        if proc.returncode == 0 and files:
            return f"ok {fmt} -> {files[0].name} ({files[0].stat().st_size})"
    err = proc.stderr.decode("utf-8", errors="replace").strip().splitlines()
    return "failed: " + (err[-1] if err else "unknown")


if __name__ == "__main__":
    for vid in sys.argv[1:]:
        print(vid, "->", download(vid), flush=True)
