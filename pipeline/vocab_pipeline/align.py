from __future__ import annotations

import difflib
import re
from pathlib import Path
from typing import Any

from . import config
from .clean import parse_vtt
from .playlist import PipelineError
from .util import format_timestamp, read_json, write_json

_TOKEN_RE = re.compile(r"[A-Za-z\u0600-\u06FF']+")
_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+|\n+")
MAX_CUE_WORDS = 15


def _tokens(text: str) -> list[str]:
    return [token.lower() for token in _TOKEN_RE.findall(text)]


def _sentences(text: str) -> list[str]:
    parts = [part.strip() for part in _SENTENCE_RE.split(text)]
    return [part for part in parts if part]


def _interpolate(times: list[float | None]) -> list[float]:
    known = [i for i, value in enumerate(times) if value is not None]
    if not known:
        raise PipelineError("could not align the two transcripts (no matching words)")
    first, last = known[0], known[-1]
    for i in range(first):
        times[i] = times[first]
    for i in range(last + 1, len(times)):
        times[i] = times[last]
    for left, right in zip(known, known[1:]):
        if right - left <= 1:
            continue
        start, end = times[left], times[right]
        assert start is not None and end is not None
        for offset in range(1, right - left):
            times[left + offset] = start + (end - start) * offset / (right - left)
    result = [float(value) for value in times if value is not None]
    for i in range(1, len(result)):
        result[i] = max(result[i], result[i - 1])
    return result


def align_transcript(video_id: str, vtt_path: Path) -> dict[str, Any]:
    """Build a transcript from a third-party VTT text, timed by the Whisper cues."""
    current = read_json(config.TRANSCRIPTS_DIR / f"{video_id}.json")
    if not current:
        raise PipelineError(f"no transcript for {video_id} - run `vocab transcribe` first")

    whisper_file = config.TRANSCRIPTS_DIR / f"{video_id}.whisper.json"
    if str(current.get("source", "")).startswith("whisper") and not whisper_file.exists():
        write_json(whisper_file, current)
    timing_doc = read_json(whisper_file)
    if not timing_doc:
        raise PipelineError(f"missing timing source {whisper_file.name}")

    if not vtt_path.exists():
        raise PipelineError(f"VTT file not found: {vtt_path}")

    timing: list[tuple[str, float]] = []
    for cue in timing_doc.get("cues") or []:
        for word in _tokens(cue["text"]):
            timing.append((word, float(cue["start"])))
    if not timing:
        raise PipelineError("timing transcript has no words")

    full_text = " ".join(cue.text for cue in parse_vtt(vtt_path))
    if not full_text.strip():
        raise PipelineError(f"VTT file has no text: {vtt_path}")

    wave_words: list[str] = []
    cue_of_word: list[int] = []
    cue_texts: dict[int, str] = {}
    for sentence in _sentences(full_text):
        spans = list(_TOKEN_RE.finditer(sentence))
        for start in range(0, len(spans), MAX_CUE_WORDS):
            group = spans[start : start + MAX_CUE_WORDS]
            cue_id = len(cue_texts)
            cue_texts[cue_id] = sentence[group[0].start() : group[-1].end()].strip()
            for span in group:
                wave_words.append(span.group().lower())
                cue_of_word.append(cue_id)
            if len(cue_texts) > 20000:
                raise PipelineError("VTT text is unexpectedly large")

    matcher = difflib.SequenceMatcher(
        None, wave_words, [word for word, _ in timing], autojunk=False
    )
    times: list[float | None] = [None] * len(wave_words)
    for block in matcher.get_matching_blocks():
        for offset in range(block.size):
            times[block.a + offset] = timing[block.b + offset][1]

    word_times = _interpolate(times)

    cue_times: dict[int, list[float]] = {}
    for index, cue_id in enumerate(cue_of_word):
        cue_times.setdefault(cue_id, []).append(word_times[index])

    cues = []
    for cue_id in sorted(cue_times, key=lambda cid: cue_times[cid][0]):
        starts = cue_times[cue_id]
        start = min(starts)
        end = max(max(starts), start + 0.5)
        cues.append({"start": round(start, 3), "end": round(end, 3), "text": cue_texts[cue_id]})

    write_json(
        config.TRANSCRIPTS_DIR / f"{video_id}.json",
        {
            "video_id": video_id,
            "title": current.get("title"),
            "index": current.get("index"),
            "source": "wave+whisper",
            "language": "mixed",
            "cues": cues,
        },
    )
    text = "\n".join(f"[{format_timestamp(cue['start'])}] {cue['text']}" for cue in cues)
    (config.TRANSCRIPTS_DIR / f"{video_id}.txt").write_text(text + "\n", encoding="utf-8")
    return {"video_id": video_id, "cues": len(cues), "words": len(wave_words)}
