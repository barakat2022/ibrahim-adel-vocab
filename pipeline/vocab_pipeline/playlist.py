from __future__ import annotations

import json
import shutil
import subprocess
from typing import Any

from . import config
from .util import read_json, utc_now, write_json


class PipelineError(RuntimeError):
    """A recoverable pipeline failure with a user-facing message."""


def yt_dlp() -> str:
    exe = shutil.which("yt-dlp")
    if not exe:
        raise PipelineError("yt-dlp is not on PATH")
    return exe


def run_capture(args: list[str]) -> bytes:
    proc = subprocess.run(args, capture_output=True)
    if proc.returncode != 0:
        stderr = proc.stderr.decode("utf-8", errors="replace").strip()
        raise PipelineError(f"command failed ({proc.returncode}): {' '.join(args)}\n{stderr}")
    return proc.stdout


def fetch_playlist(url: str | None = None, limit: int | None = None) -> dict[str, Any]:
    url = url or config.PLAYLIST_URL
    config.ensure_dirs()
    args = [yt_dlp(), "--flat-playlist", "-J"]
    if limit:
        args += ["--playlist-end", str(limit)]
    args.append(url)

    raw = json.loads(run_capture(args).decode("utf-8", errors="replace"))
    videos: list[dict[str, Any]] = []
    for index, entry in enumerate(raw.get("entries") or [], start=1):
        if not entry:
            continue
        thumbnails = entry.get("thumbnails") or []
        videos.append(
            {
                "index": index,
                "id": entry.get("id"),
                "title": (entry.get("title") or "").strip(),
                "duration": entry.get("duration"),
                "url": entry.get("url") or f"https://www.youtube.com/watch?v={entry.get('id')}",
                "thumbnail": thumbnails[-1].get("url") if thumbnails else None,
            }
        )

    doc = {
        "source": url,
        "playlist_title": raw.get("title") or "",
        "fetched_at": utc_now(),
        "count": len(videos),
        "videos": videos,
    }
    write_json(config.PLAYLIST_FILE, doc)
    return doc


def load_playlist() -> dict[str, Any]:
    doc = read_json(config.PLAYLIST_FILE)
    if not doc:
        raise PipelineError("data/playlist.json is missing - run `vocab playlist` first")
    return doc


def select_videos(limit: int | None = None, video_id: str | None = None) -> list[dict[str, Any]]:
    videos = load_playlist()["videos"]
    if video_id:
        videos = [v for v in videos if v["id"] == video_id]
        if not videos:
            raise PipelineError(f"video {video_id!r} is not in the playlist")
    if limit:
        videos = videos[:limit]
    return videos
