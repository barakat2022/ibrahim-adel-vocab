from __future__ import annotations

import functools
import http.server
import shutil
import socketserver
import subprocess
import tempfile
import threading
from pathlib import Path
from typing import Any

from .. import config
from ..playlist import PipelineError
from ..util import read_json


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args: Any) -> None:  # noqa: ARG002 - silence request logs
        pass


def _chrome() -> str:
    candidates = [
        shutil.which("chrome"),
        shutil.which("chrome.exe"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        str(Path.home() / "AppData" / "Local" / "Google" / "Chrome" / "Application" / "chrome.exe"),
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return candidate
    raise PipelineError("Chrome was not found on this machine")


def _serve(directory: Path) -> tuple[socketserver.TCPServer, int]:
    handler = functools.partial(_QuietHandler, directory=str(directory))
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, int(httpd.server_address[1])


def export_pdf(video_id: str | None = None) -> list[Path]:
    """Print each video page of the built dashboard to a PDF with Chrome headless."""
    dist = config.DASHBOARD_DIR / "dist"
    if not (dist / "index.html").exists():
        raise PipelineError("dashboard/dist is missing - run `pnpm build` in dashboard/ first")

    words_doc = read_json(config.WORDS_FILE)
    if not words_doc:
        raise PipelineError("data/words.json is missing - run `vocab merge` first")

    # The printed pages fetch words.json at runtime, so always serve the latest copy.
    data_dir = dist / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(config.WORDS_FILE, data_dir / "words.json")

    videos: dict[str, dict[str, Any]] = {}
    for word in words_doc["words"]:
        for example in word["examples"]:
            videos.setdefault(
                example["video_id"],
                {
                    "id": example["video_id"],
                    "title": example["video_title"],
                    "index": example["video_index"],
                },
            )
    selected = [video for video in videos.values() if video_id is None or video["id"] == video_id]
    if not selected:
        raise PipelineError(f"no words found for video {video_id!r}")
    selected.sort(key=lambda video: video["index"] or 999)

    chrome = _chrome()
    httpd, port = _serve(dist)
    outputs: list[Path] = []
    try:
        for video in selected:
            index = video["index"] or 0
            pdf_path = config.PDF_DIR / f"{index:02d}-{video['id']}.pdf"
            url = f"http://127.0.0.1:{port}/#/videos/{video['id']}"
            with tempfile.TemporaryDirectory(prefix="vocab-chrome-") as profile:
                args = [
                    chrome,
                    "--headless=new",
                    "--disable-gpu",
                    "--no-first-run",
                    "--no-default-browser-check",
                    f"--user-data-dir={profile}",
                    "--no-pdf-header-footer",
                    "--print-to-pdf-no-header",
                    "--virtual-time-budget=8000",
                    f"--print-to-pdf={pdf_path}",
                    url,
                ]
                subprocess.run(args, capture_output=True, timeout=180)
            if not pdf_path.exists() or pdf_path.stat().st_size == 0:
                raise PipelineError(f"Chrome did not produce a PDF for video {video['id']}")
            outputs.append(pdf_path)
    finally:
        httpd.shutdown()
        httpd.server_close()
    return outputs
