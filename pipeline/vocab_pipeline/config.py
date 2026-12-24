from __future__ import annotations

import os
from pathlib import Path

PIPELINE_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = PIPELINE_DIR.parent

DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
AUDIO_DIR = DATA_DIR / "audio"
TRANSCRIPTS_DIR = DATA_DIR / "transcripts"
EXTRACTIONS_DIR = DATA_DIR / "extractions"
PROMPTS_DIR = DATA_DIR / "prompts"
REVIEW_DIR = DATA_DIR / "review"
TRANSLATIONS_DIR = DATA_DIR / "translations"
WAVE_API_DIR = DATA_DIR / "wave_api"
PLAYLIST_FILE = DATA_DIR / "playlist.json"
WORDS_FILE = DATA_DIR / "words.json"

WAVE_API_BASE = "https://api.transcribe.wave.co"

EXPORTS_DIR = PROJECT_ROOT / "exports"
PDF_DIR = EXPORTS_DIR / "pdf"
ANKI_DIR = EXPORTS_DIR / "anki"

DASHBOARD_DIR = PROJECT_ROOT / "dashboard"
DASHBOARD_DATA_DIR = DASHBOARD_DIR / "public" / "data"

PROMPTS_SRC_DIR = PIPELINE_DIR / "prompts"

PLAYLIST_URL = os.environ.get(
    "VOCAB_PLAYLIST_URL",
    "https://www.youtube.com/playlist?list=PLp22-4PivYmIFAnru_L7fnMhSV5YffLTZ",
)

# Subtitle language preference, best first.
SUBTITLE_LANGS = ("en", "en-orig", "en-US", "en-GB")

CHUNK_MAX_CHARS = 6000

DIRECTORIES = (
    DATA_DIR,
    RAW_DIR,
    AUDIO_DIR,
    TRANSCRIPTS_DIR,
    EXTRACTIONS_DIR,
    PROMPTS_DIR,
    REVIEW_DIR,
    TRANSLATIONS_DIR,
    WAVE_API_DIR,
    PDF_DIR,
    ANKI_DIR,
)


def ensure_dirs() -> None:
    for directory in DIRECTORIES:
        directory.mkdir(parents=True, exist_ok=True)
