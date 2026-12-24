# Ibrahim Adel Vocab

Vocabulary notebook from the Ibrahim Adel English course playlist:
a Python pipeline that turns the playlist into `data/words.json`, and a React dashboard that
browses it (search, per-video pages, YouTube deep links, PDF export, Anki).

Live site: https://barakat2022.github.io/ibrahim-adel-vocab/

## Layout

| Path | What |
|---|---|
| `pipeline/` | Python CLI (`vocab ...`) — playlist, subtitles, cleaning, extraction, merge, exports |
| `data/words.json` | Master data: every word with all its examples, timestamps and sources |
| `data/translations/ar.json` | Arabic (فصحى) translation of every example sentence |
| `dashboard/` | React + Vite + TypeScript app (pnpm) |
| `docs/` | Built static site served by GitHub Pages |
| `exports/pdf/` | One PDF per video (Chrome headless) |
| `exports/anki/` | Anki TSV deck |
| `scripts/` | `sync-data.ps1`, `deploy.ps1`, `get_audio.py` |

## Pipeline commands (`vocab`)

```
vocab playlist [--limit N]                     # yt-dlp playlist metadata -> data/playlist.json
vocab subs [--video ID] [--force]              # English subtitles (manual, then auto)
vocab clean [--video ID] [--force]             # VTT -> clean transcript (auto prefers *.wave.vtt)
vocab audio [--video ID] [--force]             # download audio (m4a/webm) for transcription
vocab wave-transcribe [--video ID] [--force]   # Wave Transcribe API (word-level timestamps)
vocab extract [--video ID] [--force]           # build extraction prompts per chunk
vocab translate                                 # list examples missing Arabic translation
vocab merge                                     # extraction JSON + translations -> data/words.json
vocab review                                    # data/review/report.md
vocab export anki                              # exports/anki/ibrahim-adel-vocab.tsv
vocab export pdf [--video ID]                  # exports/pdf/<index>-<video_id>.pdf
vocab status                                    # progress overview
```

The Wave Transcribe API key lives in `pipeline/.env` (git-ignored):
`WAVE_API_KEY=wt_live_...`.
Without an API key the subtitles path (`subs` + `clean`) still works for videos that have YouTube
captions.

LLM extraction is done in-session: `vocab extract` writes one prompt per chunk under
`data/prompts/<video_id>/`, and the JSON answers go to `data/extractions/<video_id>.chunk_NN.json`.

## Dashboard

```
cd dashboard
pnpm dev      # http://localhost:5173
pnpm build    # production build -> dashboard/dist
```

One-command publish (sync data, build, copy to `docs/`, commit, push):

```
./scripts/deploy.ps1
```
