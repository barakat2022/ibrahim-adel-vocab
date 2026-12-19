from __future__ import annotations

import hashlib
import re
from typing import Any

from . import config
from .playlist import PipelineError
from .util import read_json, write_json

TODO_FILE = config.TRANSLATIONS_DIR / "todo.json"
TRANSLATIONS_FILE = config.TRANSLATIONS_DIR / "ar.json"

_NON_WORD_RE = re.compile(r"[^a-z0-9 ]+")


def normalize(text: str) -> str:
    return " ".join(_NON_WORD_RE.sub(" ", text.lower()).split())


def example_id(text_en: str) -> str:
    """Stable id for an example sentence, used to key its translation."""
    return hashlib.sha1(normalize(text_en).encode("utf-8")).hexdigest()[:10]


def load_translations() -> dict[str, str]:
    data = read_json(TRANSLATIONS_FILE, {}) or {}
    return {key: value for key, value in data.items() if isinstance(value, str) and value.strip()}


def prepare_todo() -> dict[str, Any]:
    """Write the list of example sentences that still need an Arabic translation."""
    doc = read_json(config.WORDS_FILE)
    if not doc:
        raise PipelineError("data/words.json is missing - run `vocab merge` first")
    translations = load_translations()
    seen: dict[str, dict[str, Any]] = {}
    for word in doc["words"]:
        for example in word["examples"]:
            key = example_id(example["text_en"])
            if key in translations or key in seen:
                continue
            seen[key] = {
                "id": key,
                "text_en": example["text_en"],
                "video_id": example["video_id"],
                "words": [word["lemma"]],
            }
    todo = {"count": len(seen), "items": list(seen.values())}
    write_json(TODO_FILE, todo)
    return todo
