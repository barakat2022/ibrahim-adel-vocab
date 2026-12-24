from __future__ import annotations

import difflib
import re
from typing import Any

from . import config
from .playlist import PipelineError, load_playlist
from .schema import validate_extraction
from .translate import example_id, load_translations
from .util import parse_timestamp, read_json, utc_now, write_json

_NON_WORD_RE = re.compile(r"[^a-z0-9]+")


def _normalize(text: str) -> str:
    return " ".join(_NON_WORD_RE.sub(" ", text.lower()).split())


def _stream(cues: list[dict[str, Any]]) -> list[tuple[str, float]]:
    """Flatten cues into a word stream, keeping each word's cue start time."""
    stream: list[tuple[str, float]] = []
    for cue in cues:
        for word in _normalize(cue["text"]).split():
            stream.append((word, cue["start"]))
    return stream


def _best_match(quote_words: list[str], stream: list[tuple[str, float]]) -> tuple[int, float] | None:
    """Return (matched words, start time) for the best alignment of the quote."""
    if not quote_words or not stream:
        return None
    stream_words = [word for word, _ in stream]
    matcher = difflib.SequenceMatcher(None, quote_words, stream_words, autojunk=False)
    match = matcher.find_longest_match(0, len(quote_words), 0, len(stream_words))
    if match.size == 0:
        return None
    return match.size, stream[match.b][1]


def _match_timestamp(quote: str, cues: list[dict[str, Any]], hint: int | None = None) -> int | None:
    """Find the start time of the quoted example in the transcript.

    YouTube auto captions repeat rolling windows, so we align the quote's words
    against the flattened word stream instead of trusting single cues.
    LLM-provided timestamps are treated as hints only; the transcript decides.
    """
    quote_words = _normalize(quote).split()
    if not quote_words or not cues:
        return None
    stream = _stream(cues)
    if len(quote_words) < 3:
        minimum = len(quote_words)
    else:
        minimum = max(3, int(len(quote_words) * 0.6))

    if hint is not None:
        nearby = [(word, start) for word, start in stream if abs(start - hint) <= 90]
        if nearby:
            found = _best_match(quote_words, nearby)
            if found and found[0] >= minimum:
                return int(found[1])

    found = _best_match(quote_words, stream)
    if found and found[0] >= minimum:
        return int(found[1])
    return None


def _new_word(lemma: str) -> dict[str, Any]:
    return {
        "lemma": lemma,
        "forms": [],
        "pos": [],
        "meaning_en": "",
        "meaning_ar": "",
        "examples": [],
        "videos": [],
        "frequency": 0,
        "status": "ok",
        "review_notes": [],
    }


def merge_words() -> dict[str, Any]:
    playlist = load_playlist()
    videos_by_id = {video["id"]: video for video in playlist["videos"]}
    translations = load_translations()
    paths = sorted(config.EXTRACTIONS_DIR.glob("*.json"))
    if not paths:
        raise PipelineError(
            "no extraction files in data/extractions - run `vocab extract`, fill the JSON, then merge"
        )

    words: dict[str, dict[str, Any]] = {}
    problems: list[str] = []
    files_used = 0
    for path in paths:
        doc = read_json(path)
        video_id = (doc or {}).get("video_id") or path.name.split(".")[0]
        errors = validate_extraction(doc, video_id)
        if errors:
            shown = "; ".join(errors[:5])
            if len(errors) > 5:
                shown += f" ... (+{len(errors) - 5} more)"
            problems.append(f"{path.name}: {shown}")
            continue
        files_used += 1

        transcript = read_json(config.TRANSCRIPTS_DIR / f"{video_id}.json") or {}
        cues = transcript.get("cues") or []
        video = videos_by_id.get(video_id) or {"id": video_id, "title": "", "index": None}

        for entry in doc["entries"]:
            lemma = (entry.get("lemma") or entry["word"]).strip().lower()
            word = words.setdefault(lemma, _new_word(lemma))

            form = entry["word"].strip()
            if form and form not in word["forms"]:
                word["forms"].append(form)

            pos = entry["pos"].strip()
            if pos and pos not in word["pos"]:
                word["pos"].append(pos)

            meaning_en = (entry.get("meaning_en") or "").strip()
            if meaning_en:
                if not word["meaning_en"]:
                    word["meaning_en"] = meaning_en
                elif _normalize(meaning_en) != _normalize(word["meaning_en"]):
                    note = f'different meaning: "{meaning_en}"'
                    if note not in word["review_notes"]:
                        word["review_notes"].append(note)

            meaning_ar = (entry.get("meaning_ar") or "").strip()
            if meaning_ar and not word["meaning_ar"]:
                word["meaning_ar"] = meaning_ar

            for example in entry["examples"]:
                quote = " ".join(example["quote"].split())
                hint_text = example.get("timestamp_hint")
                hint = parse_timestamp(hint_text) if isinstance(hint_text, str) else None
                timestamp = _match_timestamp(quote, cues, hint)

                existing = next(
                    (
                        item
                        for item in word["examples"]
                        if item["video_id"] == video_id
                        and _normalize(item["text_en"]) == _normalize(quote)
                    ),
                    None,
                )
                if existing:
                    if existing["timestamp"] is None and timestamp is not None:
                        existing["timestamp"] = timestamp
                    if not existing.get("text_ar"):
                        existing["text_ar"] = translations.get(example_id(quote))
                    continue

                word["examples"].append(
                    {
                        "text_en": quote,
                        "text_ar": example.get("text_ar") or translations.get(example_id(quote)),
                        "timestamp": timestamp,
                        "video_id": video_id,
                        "video_title": video.get("title") or "",
                        "video_index": video.get("index"),
                    }
                )

    for word in words.values():
        word["videos"] = sorted(
            {example["video_id"] for example in word["examples"]},
            key=lambda vid: videos_by_id.get(vid, {}).get("index") or 999,
        )
        word["frequency"] = len(word["examples"])
        if any(example["timestamp"] is None for example in word["examples"]):
            word["review_notes"].append("example without timestamp")
        word["status"] = "needs_review" if word["review_notes"] else "ok"
        word["examples"].sort(key=lambda e: (e["video_index"] or 999, e["timestamp"] or 0))

    ordered = sorted(words.values(), key=lambda word: word["lemma"])
    videos_out = []
    for video in playlist["videos"]:
        vid = video["id"]
        videos_out.append(
            {
                "id": vid,
                "index": video.get("index"),
                "title": video.get("title") or vid,
                "thumbnail": video.get("thumbnail")
                or f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
                "url": video.get("url") or f"https://www.youtube.com/watch?v={vid}",
                "duration": video.get("duration"),
                "words": sum(1 for word in ordered if vid in word["videos"]),
            }
        )
    doc_out = {
        "meta": {
            "playlist_title": playlist.get("playlist_title"),
            "playlist_url": playlist.get("source"),
            "generated_at": utc_now(),
            "videos": len(playlist["videos"]),
            "extraction_files": files_used,
            "words": len(ordered),
            "examples": sum(word["frequency"] for word in ordered),
        },
        "videos": videos_out,
        "words": ordered,
    }
    write_json(config.WORDS_FILE, doc_out)
    return {"doc": doc_out, "problems": problems}
