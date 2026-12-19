from __future__ import annotations

from pathlib import Path

from . import config
from .playlist import PipelineError
from .util import read_json, utc_now


def build_review() -> Path:
    doc = read_json(config.WORDS_FILE)
    if not doc:
        raise PipelineError("data/words.json is missing - run `vocab merge` first")
    playlist = read_json(config.PLAYLIST_FILE) or {"videos": []}
    words = doc["words"]

    covered = {example["video_id"] for word in words for example in word["examples"]}
    lines = [
        "# Vocabulary review report",
        "",
        f"Generated: {utc_now()}",
        "",
        f"- Videos in playlist: {len(playlist.get('videos', []))}",
        f"- Videos with words: {len(covered)}",
        f"- Words: {len(words)}",
        f"- Examples: {sum(word['frequency'] for word in words)}",
        f"- Words needing review: {sum(1 for word in words if word['status'] == 'needs_review')}",
        "",
    ]

    needs = [word for word in words if word["status"] == "needs_review"]
    if needs:
        lines += ["## Needs review", "", "| Lemma | Notes |", "|---|---|"]
        for word in needs:
            lines.append(f"| {word['lemma']} | {'; '.join(word['review_notes'])} |")
        lines.append("")

    no_timestamp = [
        (word["lemma"], example)
        for word in words
        for example in word["examples"]
        if example["timestamp"] is None
    ]
    if no_timestamp:
        lines += ["## Examples without timestamp", "", "| Lemma | Quote | Video |", "|---|---|---|"]
        for lemma, example in no_timestamp:
            quote = example["text_en"].replace("|", "\\|")[:120]
            lines.append(f"| {lemma} | {quote} | {example['video_id']} |")
        lines.append("")

    no_arabic = [word["lemma"] for word in words if not word["meaning_ar"]]
    if no_arabic:
        lines += ["## Missing Arabic meaning", "", ", ".join(no_arabic), ""]

    by_video: dict[str, int] = {}
    for word in words:
        for video_id in word["videos"]:
            by_video[video_id] = by_video.get(video_id, 0) + 1

    lines += ["## Per-video coverage", "", "| # | Video | Words |", "|---|---|---|"]
    for video in playlist.get("videos", []):
        title = (video["title"] or video["id"]).replace("|", "\\|")
        lines.append(f"| {video['index']} | {title} | {by_video.get(video['id'], 0)} |")
    lines.append("")

    path = config.REVIEW_DIR / "report.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path
