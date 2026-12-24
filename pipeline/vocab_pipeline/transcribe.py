from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from . import config
from .playlist import PipelineError, select_videos
from .util import format_timestamp, write_json

WHISPER_MODEL = os.environ.get("VOCAB_WHISPER_MODEL", "small")


def _load_model():
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise PipelineError(
            "faster-whisper is not installed - install it globally with "
            "`pip install --user faster-whisper` and register it in global-tools.md"
        ) from exc
    return WhisperModel(WHISPER_MODEL, device="cpu", compute_type="int8")


def find_audio(video_id: str) -> Path | None:
    matches = sorted(
        path
        for path in config.AUDIO_DIR.glob(f"{video_id}.*")
        if path.suffix.lower() in {".m4a", ".webm", ".mp3", ".wav", ".mp4", ".opus"}
    )
    return matches[0] if matches else None


def transcribe_video(video: dict[str, Any], model: Any, force: bool = False) -> str:
    video_id = video["id"]
    out_json = config.TRANSCRIPTS_DIR / f"{video_id}.json"
    if out_json.exists() and not force:
        return "cached"

    audio = find_audio(video_id)
    if not audio:
        return "missing audio"

    segments, info = model.transcribe(
        str(audio), language=None, beam_size=5, vad_filter=True
    )
    cues = [
        {"start": round(segment.start, 3), "end": round(segment.end, 3), "text": segment.text.strip()}
        for segment in segments
        if segment.text.strip()
    ]
    if not cues:
        return "empty"

    write_json(
        out_json,
        {
            "video_id": video_id,
            "title": video.get("title"),
            "index": video.get("index"),
            "source": f"whisper:{WHISPER_MODEL}",
            "language": info.language,
            "language_probability": round(info.language_probability, 3),
            "cues": cues,
        },
    )
    text = "\n".join(f"[{format_timestamp(cue['start'])}] {cue['text']}" for cue in cues)
    (config.TRANSCRIPTS_DIR / f"{video_id}.txt").write_text(text + "\n", encoding="utf-8")
    return "ok"


def transcribe_videos(
    limit: int | None = None, video_id: str | None = None, force: bool = False
) -> dict[str, str]:
    videos = select_videos(limit=limit, video_id=video_id)
    model = _load_model()
    status: dict[str, str] = {}
    for video in videos:
        print(f"  transcribing {video['id']} ...", flush=True)
        status[video["id"]] = transcribe_video(video, model, force=force)
    return status
