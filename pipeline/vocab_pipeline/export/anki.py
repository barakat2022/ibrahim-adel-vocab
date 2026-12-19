from __future__ import annotations

from pathlib import Path

from .. import config
from ..playlist import PipelineError
from ..util import format_timestamp, read_json


def _field(value: str) -> str:
    """Flatten a value so it cannot break the TSV row."""
    return " ".join(str(value).split())


def export_anki() -> Path:
    doc = read_json(config.WORDS_FILE)
    if not doc:
        raise PipelineError("data/words.json is missing - run `vocab merge` first")

    rows: list[str] = []
    for word in doc["words"]:
        meaning_en = _field(word.get("meaning_en") or "")
        meaning_ar = _field(word.get("meaning_ar") or "")
        pos = _field(", ".join(word.get("pos") or []))
        for example in word["examples"]:
            front = f"{word['lemma']}"
            if pos:
                front += f" <i>({pos})</i>"
            front += f"<br>{_field(example['text_en'])}"

            back: list[str] = []
            if meaning_ar:
                back.append(f"<b>{meaning_ar}</b>")
            if meaning_en:
                back.append(meaning_en)
            if example.get("text_ar"):
                back.append(f"<i>{_field(example['text_ar'])}</i>")
            if example.get("video_title"):
                back.append(_field(example["video_title"]))
            if example.get("timestamp") is not None:
                seconds = int(example["timestamp"])
                url = f"https://youtu.be/{example['video_id']}?t={seconds}"
                back.append(f'<a href="{url}">{format_timestamp(seconds)}</a>')
            rows.append(front + "\t" + "<br>".join(back))

    path = config.ANKI_DIR / "ibrahim-adel-vocab.tsv"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return path
