from __future__ import annotations

import html
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import config
from .util import format_timestamp, write_json

TIMING_RE = re.compile(
    r"(\d{1,2}:\d{2}(?::\d{2})?[.,]\d{3})\s*-->\s*(\d{1,2}:\d{2}(?::\d{2})?[.,]\d{3})"
)
TAG_RE = re.compile(r"<[^>]+>")
NOISE_RE = re.compile(
    r"^\[(?:music|applause|laughter|inaudible|silence|sound effects?)[^\]]*\]$", re.IGNORECASE
)
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?؟…])\s+")


@dataclass
class Cue:
    start: float
    end: float
    text: str


def _seconds(value: str) -> float:
    parts = [float(p) for p in value.replace(",", ".").split(":")]
    while len(parts) < 3:
        parts.insert(0, 0.0)
    return parts[0] * 3600 + parts[1] * 60 + parts[2]


def parse_vtt(path: Path) -> list[Cue]:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    cues: list[Cue] = []
    timing: tuple[float, float] | None = None
    buffer: list[str] = []

    def flush() -> None:
        nonlocal timing, buffer
        if timing and buffer:
            text = " ".join(buffer)
            text = TAG_RE.sub("", text)
            text = html.unescape(text)
            text = re.sub(r"\s+", " ", text).strip()
            # ASR often emits the same word twice in a row ("angry angry").
            text = re.sub(r"\b(\w+)( \1\b)+", r"\1", text, flags=re.IGNORECASE)
            if text:
                cues.append(Cue(timing[0], timing[1], text))
        timing = None
        buffer = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            flush()
            continue
        match = TIMING_RE.search(stripped)
        if match and "-->" in stripped:
            flush()
            timing = (_seconds(match.group(1)), _seconds(match.group(2)))
            continue
        if timing is None:
            # header, NOTE, STYLE or cue identifier lines
            continue
        buffer.append(stripped)
    flush()
    return cues


def dedupe_cues(cues: list[Cue]) -> list[Cue]:
    """Collapse YouTube's rolling-window captions into single growing cues."""
    out: list[Cue] = []
    for cue in cues:
        if out:
            prev = out[-1]
            if cue.start - prev.end <= 2:
                if cue.text == prev.text:
                    out[-1] = Cue(prev.start, cue.end, prev.text)
                    continue
                if cue.text.startswith(prev.text):
                    out[-1] = Cue(prev.start, cue.end, cue.text)
                    continue
                if prev.text.endswith(cue.text):
                    continue
        out.append(cue)
    return out


def split_sentences(text: str) -> list[str]:
    parts = [part.strip() for part in SENTENCE_SPLIT_RE.split(text)]
    merged: list[str] = []
    for part in parts:
        if not part:
            continue
        if merged and len(part) <= 2:
            merged[-1] = f"{merged[-1]} {part}"
        else:
            merged.append(part)
    return merged


def wave_cues(path: Path) -> list[Cue]:
    """Split wave.co's coarse paragraph cues into sentence cues.

    Timestamps are distributed inside each paragraph by sentence length
    (a uniform-speech estimate), because wave's free tool only gives
    paragraph-level times.
    """
    out: list[Cue] = []
    for cue in parse_vtt(path):
        sentences = split_sentences(cue.text)
        if not sentences:
            continue
        weights = [max(len(sentence), 1) for sentence in sentences]
        total = sum(weights)
        span = max(cue.end - cue.start, 0.0)
        cursor = cue.start
        for sentence, weight in zip(sentences, weights):
            duration = span * weight / total
            out.append(Cue(cursor, cursor + duration, sentence))
            cursor += duration
    return out


def clean_video(video: dict[str, Any], force: bool = False) -> str:
    video_id = video["id"]
    out_json = config.TRANSCRIPTS_DIR / f"{video_id}.json"
    if out_json.exists() and not force:
        return "cached"

    wave_vtt = config.RAW_DIR / f"{video_id}.wave.vtt"
    vtts = sorted(config.RAW_DIR.glob(f"{video_id}.*.vtt"))
    if not vtts:
        return "missing"

    if wave_vtt.exists():
        source = wave_vtt
        cues = wave_cues(wave_vtt)
    else:
        source = vtts[0]
        cues = dedupe_cues(parse_vtt(source))
    cues = [cue for cue in cues if not NOISE_RE.match(cue.text)]
    if not cues:
        return "empty"

    write_json(
        out_json,
        {
            "video_id": video_id,
            "title": video.get("title"),
            "index": video.get("index"),
            "source": source.name,
            "timing": "estimated" if source == wave_vtt else "caption",
            "cues": [
                {"start": round(cue.start, 3), "end": round(cue.end, 3), "text": cue.text}
                for cue in cues
            ],
        },
    )
    text = "\n".join(f"[{format_timestamp(cue.start)}] {cue.text}" for cue in cues)
    (config.TRANSCRIPTS_DIR / f"{video_id}.txt").write_text(text + "\n", encoding="utf-8")
    return "ok"


def clean_videos(videos: list[dict[str, Any]], force: bool = False) -> dict[str, str]:
    return {video["id"]: clean_video(video, force=force) for video in videos}
