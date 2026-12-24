from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from . import config
from .clean import clean_videos
from .export.anki import export_anki
from .export.pdf import export_pdf
from .extract import prepare_prompts
from .merge import merge_words
from .playlist import PipelineError, fetch_playlist, load_playlist, select_videos
from .review import build_review
from .subtitles import ensure_subs
from .util import read_json


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vocab",
        description="Vocabulary pipeline for the Ibrahim Adel playlist.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("playlist", help="fetch playlist metadata with yt-dlp")
    p.add_argument("--url", default=None)
    p.add_argument("--limit", type=int, default=None)

    p = sub.add_parser("subs", help="download English subtitles (manual, then auto)")
    p.add_argument("--limit", type=int, default=None)
    p.add_argument("--video", default=None)
    p.add_argument("--force", action="store_true")

    p = sub.add_parser("clean", help="turn VTT files into clean transcripts")
    p.add_argument("--limit", type=int, default=None)
    p.add_argument("--video", default=None)
    p.add_argument("--force", action="store_true")

    p = sub.add_parser("transcribe", help="transcribe downloaded audio with faster-whisper")
    p.add_argument("--limit", type=int, default=None)
    p.add_argument("--video", default=None)
    p.add_argument("--force", action="store_true")

    p = sub.add_parser("audio", help="download audio (m4a/webm) for selected videos")
    p.add_argument("--limit", type=int, default=None)
    p.add_argument("--video", default=None)
    p.add_argument("--force", action="store_true")

    p = sub.add_parser("wave-transcribe", help="transcribe via the Wave Transcribe API (word timestamps)")
    p.add_argument("--limit", type=int, default=None)
    p.add_argument("--video", default=None)
    p.add_argument("--language", default="auto")
    p.add_argument("--force", action="store_true")

    sub.add_parser("wave-account", help="show the Wave Transcribe API account balance")

    p = sub.add_parser("align", help="align a third-party VTT text with the Whisper timings")
    p.add_argument("--video", required=True)
    p.add_argument("--vtt", required=True)

    p = sub.add_parser("extract", help="prepare LLM extraction prompts per chunk")
    p.add_argument("--limit", type=int, default=None)
    p.add_argument("--video", default=None)
    p.add_argument("--force", action="store_true")

    sub.add_parser("merge", help="merge extraction JSON files into data/words.json")
    sub.add_parser("review", help="write the review report for words.json")
    sub.add_parser("translate", help="list the example sentences that still need Arabic translation")

    p = sub.add_parser("export", help="export the master data")
    p.add_argument("kind", choices=("anki", "pdf"))
    p.add_argument("--video", default=None, help="limit PDF export to one video id")

    sub.add_parser("status", help="show pipeline progress")

    return parser


def _print_status(status: dict[str, str]) -> None:
    counts = Counter(status.values())
    print(", ".join(f"{key}={value}" for key, value in sorted(counts.items())))
    for video_id, state in status.items():
        if state in ("missing", "empty"):
            print(f"  {state}: {video_id}")


def _dispatch(args: argparse.Namespace) -> int:
    if args.command == "playlist":
        doc = fetch_playlist(url=args.url, limit=args.limit)
        print(f"saved {doc['count']} videos -> {config.PLAYLIST_FILE}")
        for video in doc["videos"]:
            print(f"  {video['index']:>2}. {video['id']}  {video['title']}")
        return 0

    if args.command == "subs":
        _print_status(ensure_subs(select_videos(limit=args.limit, video_id=args.video), force=args.force))
        return 0

    if args.command == "clean":
        _print_status(clean_videos(select_videos(limit=args.limit, video_id=args.video), force=args.force))
        return 0

    if args.command == "transcribe":
        from .transcribe import transcribe_videos

        _print_status(transcribe_videos(limit=args.limit, video_id=args.video, force=args.force))
        return 0

    if args.command == "align":
        from .align import align_transcript

        summary = align_transcript(args.video, Path(args.vtt))
        print(f"aligned {summary['video_id']}: cues={summary['cues']} words={summary['words']}")
        return 0

    if args.command == "audio":
        from .wave_api import download_audios

        _print_status(download_audios(select_videos(limit=args.limit, video_id=args.video), force=args.force))
        return 0

    if args.command == "wave-transcribe":
        from .wave_api import wave_api_transcribe_videos

        status = wave_api_transcribe_videos(
            select_videos(limit=args.limit, video_id=args.video),
            language=args.language,
            force=args.force,
        )
        _print_status(status)
        return 0

    if args.command == "wave-account":
        from .wave_api import get_account

        print(json.dumps(get_account(), ensure_ascii=False, indent=2))
        return 0

    if args.command == "extract":
        summary = prepare_prompts(limit=args.limit, video_id=args.video, force=args.force)
        print(
            f"prompts written={summary['written']} skipped={summary['skipped']} "
            f"videos={summary['videos']} -> {config.PROMPTS_DIR}"
        )
        return 0

    if args.command == "merge":
        result = merge_words()
        meta = result["doc"]["meta"]
        print(
            f"words={meta['words']} examples={meta['examples']} "
            f"extraction_files={meta['extraction_files']} -> {config.WORDS_FILE}"
        )
        for problem in result["problems"]:
            print(f"  skipped {problem}")
        return 0

    from .translate import TODO_FILE, TRANSLATIONS_FILE, prepare_todo

    if args.command == "translate":
        todo = prepare_todo()
        print(f"missing translations: {todo['count']}")
        print(f"  todo list   -> {TODO_FILE}")
        print(f"  translations -> {TRANSLATIONS_FILE}")
        return 0

    if args.command == "review":
        path = build_review()
        print(f"review report -> {path}")
        return 0

    if args.command == "export":
        if args.kind == "anki":
            print(f"anki TSV -> {export_anki()}")
        else:
            for path in export_pdf(args.video):
                print(f"pdf -> {path}")
        return 0

    if args.command == "status":
        playlist = read_json(config.PLAYLIST_FILE) or {"videos": []}
        raw = len(list(config.RAW_DIR.glob("*.vtt")))
        transcripts = len(list(config.TRANSCRIPTS_DIR.glob("*.json")))
        api = len(list(config.WAVE_API_DIR.glob("*.json")))
        prompts = len(list(config.PROMPTS_DIR.glob("*/*.md")))
        extractions = len(list(config.EXTRACTIONS_DIR.glob("*.json")))
        words = (read_json(config.WORDS_FILE) or {}).get("meta", {})
        print(f"playlist videos : {len(playlist['videos'])}")
        print(f"vtt files       : {raw}")
        print(f"transcripts     : {transcripts}")
        print(f"wave-api raw    : {api}")
        print(f"prompt chunks   : {prompts}")
        print(f"extractions     : {extractions}")
        print(f"master words    : {words.get('words', 0)} (examples: {words.get('examples', 0)})")
        return 0

    raise PipelineError(f"unknown command {args.command!r}")


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = build_parser()
    args = parser.parse_args(argv)
    config.ensure_dirs()
    try:
        return _dispatch(args)
    except PipelineError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
