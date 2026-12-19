from __future__ import annotations

from typing import Any

# Recommended values for `pos`; free-form strings are accepted too.
POS_VALUES = (
    "noun",
    "verb",
    "adjective",
    "adverb",
    "phrase",
    "idiom",
    "phrasal verb",
    "preposition",
    "conjunction",
    "pronoun",
    "interjection",
    "determiner",
    "number",
    "other",
)


def validate_extraction(doc: Any, expected_video_id: str | None = None) -> list[str]:
    """Validate one extraction file produced from an extract prompt.

    Returns a list of human-readable errors; an empty list means valid.
    """
    errors: list[str] = []
    if not isinstance(doc, dict):
        return ["extraction must be a JSON object"]

    video_id = doc.get("video_id")
    if not isinstance(video_id, str) or not video_id.strip():
        errors.append("video_id is required")
    elif expected_video_id and video_id != expected_video_id:
        errors.append(f"video_id {video_id!r} does not match expected {expected_video_id!r}")

    entries = doc.get("entries")
    if not isinstance(entries, list):
        return errors + ["entries must be a list"]

    for i, entry in enumerate(entries):
        where = f"entries[{i}]"
        if not isinstance(entry, dict):
            errors.append(f"{where} must be an object")
            continue
        word = entry.get("word")
        if not isinstance(word, str) or not word.strip():
            errors.append(f"{where}.word is required")
        pos = entry.get("pos")
        if not isinstance(pos, str) or not pos.strip():
            errors.append(f"{where}.pos is required")
        meaning_en = entry.get("meaning_en")
        if not isinstance(meaning_en, str) or not meaning_en.strip():
            errors.append(f"{where}.meaning_en is required")
        meaning_ar = entry.get("meaning_ar")
        if meaning_ar is not None and not isinstance(meaning_ar, str):
            errors.append(f"{where}.meaning_ar must be a string or null")
        examples = entry.get("examples")
        if not isinstance(examples, list) or not examples:
            errors.append(f"{where}.examples must be a non-empty list")
        else:
            for j, example in enumerate(examples):
                if (
                    not isinstance(example, dict)
                    or not isinstance(example.get("quote"), str)
                    or not example["quote"].strip()
                ):
                    errors.append(f"{where}.examples[{j}].quote is required")
    return errors
