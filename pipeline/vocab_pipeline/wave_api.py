from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

from . import config
from .playlist import PipelineError, run_capture, yt_dlp
from .util import format_timestamp, read_json, write_json

SENTENCE_END = (".", "!", "?", "؟", "…", "۔")
NO_SPACE_BEFORE = set(".,!?؟؛:;…%")
MAX_WORDS_PER_CUE = 24
AUDIO_SUFFIXES = {".m4a", ".webm", ".mp3", ".wav", ".mp4", ".opus"}


def load_api_key() -> str:
    key = os.environ.get("WAVE_API_KEY")
    if key and key.strip():
        return key.strip()
    env_file = config.PIPELINE_DIR / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if line.startswith("WAVE_API_KEY="):
                value = line.split("=", 1)[1].strip()
                if value:
                    return value
    raise PipelineError(
        "WAVE_API_KEY is not set - put it in pipeline/.env as WAVE_API_KEY=wt_live_..."
    )


def find_audio(video_id: str) -> Path | None:
    matches = sorted(
        path for path in config.AUDIO_DIR.glob(f"{video_id}.*") if path.suffix.lower() in AUDIO_SUFFIXES
    )
    return matches[0] if matches else None


def download_audio(video: dict[str, Any], force: bool = False) -> str:
    video_id = video["id"]
    if find_audio(video_id) and not force:
        return "cached"
    url = f"https://www.youtube.com/watch?v={video_id}"
    for fmt in ("140/139", "139/140", "bestaudio"):
        try:
            run_capture(
                [
                    yt_dlp(),
                    "--no-playlist",
                    "-f",
                    fmt,
                    "-o",
                    str(config.AUDIO_DIR / "%(id)s.%(ext)s"),
                    url,
                ]
            )
        except PipelineError:
            continue
        if find_audio(video_id):
            return "ok"
    return "missing"


def download_audios(videos: list[dict[str, Any]], force: bool = False) -> dict[str, str]:
    config.ensure_dirs()
    return {video["id"]: download_audio(video, force=force) for video in videos}


def _join_words(tokens: list[str]) -> str:
    text = ""
    for token in tokens:
        if not token:
            continue
        if not text:
            text = token
        elif token[0] in NO_SPACE_BEFORE:
            text += token
        elif text[-1] in "([{\"'":
            text += token
        else:
            text += " " + token
    return text


def cues_from_words(words: list[dict[str, Any]]) -> list[dict[str, Any]] | None:
    """Group word-level timestamps into sentence-level cues (times in ms)."""
    clean = [
        (str(item.get("word") or "").strip(), float(item.get("start") or 0), float(item.get("end") or 0))
        for item in words
        if str(item.get("word") or "").strip()
    ]
    if not clean:
        return None

    cues: list[dict[str, Any]] = []
    buffer: list[str] = []
    start = clean[0][1]
    for token, w_start, w_end in clean:
        if not buffer:
            start = w_start
        buffer.append(token)
        ends_sentence = token.endswith(SENTENCE_END)
        if ends_sentence or len(buffer) >= MAX_WORDS_PER_CUE:
            cues.append({"start": round(start / 1000, 3), "end": round(w_end / 1000, 3), "text": _join_words(buffer)})
            buffer = []
    if buffer:
        cues.append({"start": round(start / 1000, 3), "end": round(clean[-1][2] / 1000, 3), "text": _join_words(buffer)})
    return cues


def cues_from_utterances(utterances: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cues = []
    for item in utterances or []:
        text = " ".join(str(item.get("text") or "").split())
        if not text:
            continue
        cues.append(
            {
                "start": round(float(item.get("start") or 0) / 1000, 3),
                "end": round(float(item.get("end") or 0) / 1000, 3),
                "text": text,
            }
        )
    return cues


def _requests():
    try:
        import requests
    except ImportError as exc:
        raise PipelineError("requests is not installed - pip install --user requests") from exc
    return requests


def _content_type(audio_path: Path) -> str:
    return {
        ".m4a": "audio/mp4",
        ".mp4": "audio/mp4",
        ".webm": "audio/webm",
        ".mp3": "audio/mpeg",
        ".wav": "audio/wav",
        ".opus": "audio/ogg",
    }.get(audio_path.suffix.lower(), "application/octet-stream")


def upload_audio(audio_path: Path) -> str:
    """Stage a local file through the presigned R2 upload and return its audio_url."""
    requests = _requests()
    key = load_api_key()
    content_type = _content_type(audio_path)
    response = requests.post(
        f"{config.WAVE_API_BASE}/v1/uploads",
        headers={"Authorization": f"Bearer {key}"},
        json={"filename": audio_path.name, "content_type": content_type},
        timeout=120,
    )
    if response.status_code not in (200, 201):
        raise PipelineError(f"Wave upload ticket HTTP {response.status_code}: {response.text[:300]}")
    ticket = response.json()
    upload_url = ticket.get("upload_url")
    audio_url = ticket.get("audio_url")
    if not upload_url or not audio_url:
        raise PipelineError(f"Wave upload ticket missing fields: {ticket}")
    with audio_path.open("rb") as handle:
        put = requests.put(upload_url, data=handle, headers={"Content-Type": content_type}, timeout=600)
    if put.status_code not in (200, 201, 204):
        raise PipelineError(f"Wave upload PUT HTTP {put.status_code}: {put.text[:200]}")
    return audio_url


DIRECT_UPLOAD_LIMIT = 3_500_000


def call_transcribe(audio_path: Path, language: str = "auto", include_words: bool = True) -> dict[str, Any]:
    """Send one local audio file to Wave Transcribe.

    Small files go as direct multipart; larger ones are staged through the
    presigned R2 upload (the direct multipart endpoint caps at 4 MB).
    """
    requests = _requests()
    key = load_api_key()
    url = f"{config.WAVE_API_BASE}/v1/transcribe"
    options: dict[str, Any] = {
        "language": language,
        "diarize": False,
        "include_words": include_words,
        "response_format": "json",
    }
    try:
        if audio_path.stat().st_size <= DIRECT_UPLOAD_LIMIT:
            form = {
                "language": options["language"],
                "diarize": "false",
                "include_words": "true" if include_words else "false",
                "response_format": "json",
            }
            with audio_path.open("rb") as handle:
                response = requests.post(
                    url,
                    headers={"Authorization": f"Bearer {key}"},
                    data=form,
                    files={"file": (audio_path.name, handle, _content_type(audio_path))},
                    timeout=900,
                )
        else:
            audio_url = upload_audio(audio_path)
            response = requests.post(
                url,
                headers={"Authorization": f"Bearer {key}"},
                json={"audio_url": audio_url, **options},
                timeout=900,
            )
    except PipelineError:
        raise
    except Exception as exc:  # noqa: BLE001 - network errors become pipeline errors
        raise PipelineError(f"Wave API request failed: {exc}") from exc
    if response.status_code != 200:
        try:
            detail = response.json()
        except Exception:  # noqa: BLE001
            detail = response.text[:300]
        raise PipelineError(f"Wave API HTTP {response.status_code}: {detail}")
    return response.json()


def get_account() -> dict[str, Any]:
    requests = _requests()
    key = load_api_key()
    response = requests.get(
        f"{config.WAVE_API_BASE}/v1/account",
        headers={"Authorization": f"Bearer {key}"},
        timeout=60,
    )
    if response.status_code != 200:
        raise PipelineError(f"Wave API HTTP {response.status_code}: {response.text[:300]}")
    return response.json()


def _source_name(video_id: str) -> str:
    return config.WAVE_API_DIR / f"{video_id}.json"


def wave_api_transcribe_video(
    video: dict[str, Any], language: str = "auto", force: bool = False
) -> str:
    video_id = video["id"]
    transcript_path = config.TRANSCRIPTS_DIR / f"{video_id}.json"
    raw_path = _source_name(video_id)

    existing = read_json(transcript_path)
    if existing and existing.get("source") == "wave-api" and not force and raw_path.exists():
        return "cached"

    audio = find_audio(video_id)
    if not audio:
        return "missing audio"

    result = call_transcribe(audio, language=language)
    write_json(raw_path, result)

    if result.get("status") not in (None, "completed"):
        return f"status {result.get('status')}"

    cues = cues_from_words(result.get("words") or [])
    timing = "word"
    if not cues:
        cues = cues_from_utterances(result.get("utterances") or [])
        timing = "utterance"
    if not cues:
        return "empty"

    write_json(
        transcript_path,
        {
            "video_id": video_id,
            "title": video.get("title"),
            "index": video.get("index"),
            "source": "wave-api",
            "timing": timing,
            "language": result.get("language"),
            "duration_seconds": result.get("audio_duration_seconds"),
            "cues": cues,
        },
    )
    text = "\n".join(f"[{format_timestamp(cue['start'])}] {cue['text']}" for cue in cues)
    (config.TRANSCRIPTS_DIR / f"{video_id}.txt").write_text(text + "\n", encoding="utf-8")
    return "ok"


def wave_api_transcribe_videos(
    videos: list[dict[str, Any]], language: str = "auto", force: bool = False
) -> dict[str, str]:
    config.ensure_dirs()
    status: dict[str, str] = {}
    for video in videos:
        print(f"  transcribing {video['id']} via Wave API ...", flush=True)
        try:
            status[video["id"]] = wave_api_transcribe_video(video, language=language, force=force)
        except PipelineError as exc:
            print(f"    error: {exc}", flush=True)
            status[video["id"]] = f"error: {exc}"
        print(f"    -> {status[video['id']]}", flush=True)
    return status
