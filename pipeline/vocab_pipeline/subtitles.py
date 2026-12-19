from __future__ import annotations

from pathlib import Path
from typing import Any

from . import config
from .playlist import PipelineError, run_capture, yt_dlp


def _existing_vtt(video_id: str) -> list[Path]:
    return sorted(config.RAW_DIR.glob(f"{video_id}.*.vtt"))


def _download(video: dict[str, Any], auto: bool) -> None:
    args = [
        yt_dlp(),
        "--no-playlist",
        "--skip-download",
        "--sleep-subtitles", "3",
        "--sub-format",
        "vtt",
        "--convert-subs",
        "vtt",
        "--sub-langs",
        ",".join(config.SUBTITLE_LANGS),
        "--write-auto-subs" if auto else "--write-subs",
        "-o",
        str(config.RAW_DIR / "%(id)s"),
        f"https://www.youtube.com/watch?v={video['id']}",
    ]
    try:
        run_capture(args)
    except PipelineError:
        # yt-dlp can fail on videos without the requested subtitle track;
        # the caller checks what actually landed on disk.
        pass


def ensure_subs(videos: list[dict[str, Any]], force: bool = False) -> dict[str, str]:
    """Download the best available English subtitles for each video.

    Priority: manual subtitles -> auto captions. Returns a status per video id:
    "cached", "subs" or "missing".
    """
    config.ensure_dirs()
    status: dict[str, str] = {}
    for video in videos:
        video_id = video["id"]
        transcript = config.TRANSCRIPTS_DIR / f"{video_id}.json"
        if transcript.exists() and not force:
            status[video_id] = "cached"
            continue

        existing = _existing_vtt(video_id)
        if force:
            for path in existing:
                path.unlink()
            existing = []

        if not existing:
            _download(video, auto=False)
            existing = _existing_vtt(video_id)
        if not existing:
            _download(video, auto=True)
            existing = _existing_vtt(video_id)

        status[video_id] = "subs" if existing else "missing"
    return status
