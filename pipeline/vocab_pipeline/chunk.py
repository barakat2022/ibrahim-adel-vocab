from __future__ import annotations

from typing import Any

from . import config
from .util import format_timestamp


def _make_chunk(cues: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "start": cues[0]["start"],
        "end": cues[-1]["end"],
        "cues": cues,
        "text": "\n".join(f"[{format_timestamp(cue['start'])}] {cue['text']}" for cue in cues),
    }


def chunk_transcript(
    transcript: dict[str, Any], max_chars: int = config.CHUNK_MAX_CHARS
) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    current: list[dict[str, Any]] = []
    size = 0
    for cue in transcript.get("cues") or []:
        line_size = len(cue["text"]) + 16
        if current and size + line_size > max_chars:
            chunks.append(_make_chunk(current))
            current = []
            size = 0
        current.append(cue)
        size += line_size
    if current:
        chunks.append(_make_chunk(current))
    return chunks
