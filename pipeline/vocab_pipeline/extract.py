from __future__ import annotations

from typing import Any

from . import config
from .chunk import chunk_transcript
from .playlist import PipelineError, select_videos
from .util import read_json


def _load_template(name: str) -> str:
    path = config.PROMPTS_SRC_DIR / name
    if not path.exists():
        raise PipelineError(f"prompt template is missing: {path}")
    return path.read_text(encoding="utf-8")


def prepare_prompts(
    limit: int | None = None, video_id: str | None = None, force: bool = False
) -> dict[str, int]:
    """Write one self-contained extraction prompt per transcript chunk.

    The prompts are processed manually/in-session; their JSON answers go to
    data/extractions/<video_id>.chunk_<nn>.json and are picked up by `merge`.
    """
    template = _load_template("extract_words.md")
    videos = select_videos(limit=limit, video_id=video_id)
    written = 0
    skipped = 0
    for video in videos:
        transcript = read_json(config.TRANSCRIPTS_DIR / f"{video['id']}.json")
        if not transcript:
            skipped += 1
            continue
        chunks = chunk_transcript(transcript)
        out_dir = config.PROMPTS_DIR / video["id"]
        for index, chunk in enumerate(chunks):
            path = out_dir / f"chunk_{index:02d}.md"
            if path.exists() and not force:
                skipped += 1
                continue
            prompt = (
                template.replace("{{VIDEO_ID}}", video["id"])
                .replace("{{VIDEO_INDEX}}", str(video.get("index") or ""))
                .replace("{{VIDEO_TITLE}}", video.get("title") or video["id"])
                .replace("{{CHUNK_INDEX}}", str(index))
                .replace("{{CHUNK_COUNT}}", str(len(chunks)))
                .replace("{{TRANSCRIPT}}", chunk["text"])
            )
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(prompt, encoding="utf-8")
            written += 1
    return {"written": written, "skipped": skipped, "videos": len(videos)}


def extraction_output_name(video_id: str, chunk_index: int) -> str:
    return f"{video_id}.chunk_{chunk_index:02d}.json"


def list_prompt_files() -> list[Any]:
    return sorted(config.PROMPTS_DIR.glob("*/*.md"))
