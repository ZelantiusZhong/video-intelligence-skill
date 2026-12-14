# Video Intelligence Skill · VIS

[简体中文](README.zh-CN.md) · [Agent setup](docs/agents.md) · [Examples](examples/usage.md) · [Release notes](CHANGELOG.md)

Turn authorized videos and podcasts into **timestamped evidence** that an AI agent can inspect, compare and explain. VIS runs speech recognition and frame extraction locally, including for videos with no subtitles. The host agent writes the analysis in Chinese by default and keeps important English terms.

**v0.1.0** · MIT · Apple Silicon first · Python 3.11+ · macOS or Linux CLI

## Quick start

Keep the downloaded repository in a stable location. From its root, with Python 3.12, curl, FFmpeg 6+ and FFprobe on PATH, run

```sh
./install.sh codex
./scripts/vis.sh --doctor
```

On macOS, Homebrew users can install prerequisites with `brew install python@3.12 ffmpeg`. Set `PYTHON=python3.12` for the installer if needed. Apple Vision OCR requires the local Swift compiler and macOS SDK. On Linux install Python venv support and FFmpeg through your distribution. The runtime requires compatible binary wheels. Windows is untested.

The installer creates a dedicated environment in `~/.local/share/video-intelligence-skill`, downloads the multilingual base model (about 148 MB) with SHA-256 verification and registers a symlink. It leaves shell startup files alone. Use `./install.sh claude`, `./install.sh gemini` or `./install.sh none` for another host or CLI only. For a walkthrough see [agent setup and removal](docs/agents.md).

In the next Codex turn, replace the example names with your files or URLs.

```text
$video-intelligence-skill Compare lecture.mp4 and interview.wav.
Which claims are supported by the charts? Cite times and answer in Chinese.
```

To prepare evidence directly, run

```sh
./scripts/vis.sh --mode academic -- 'lecture.mp4'
./scripts/vis.sh --mode synthesis -- 'https://example.org/talk.mp4' 'interview.wav'
./scripts/vis.sh --speech whisper --language auto --no-frames -- 'podcast.m4a'
```

The URL is illustrative. Supply an authorized media page or direct link. A CLI run returns JSON and local artifacts. The selected host agent reads those artifacts and performs the requested reasoning, translation or external verification. The CLI contains no hosted AI client.

## Architecture

| Stage | Implementation | Result |
|---|---|---|
| Acquire | yt-dlp with Deno and bundled EJS, or a local path | Single finite source, resumable when supported |
| Inspect | FFprobe and FFmpeg | Track inventory, time windows, 16 kHz audio |
| Transcribe | VTT/SRT or one embedded text track, otherwise whisper.cpp via pywhispercpp | Timed original-language cues with uncertainty flags |
| See | Periodic and scene-change JPEGs, optional Apple Vision | Time-indexed images and OCR |
| Reason | [Open Agent Skill](SKILL.md) and [mode instructions](references/modes.md) | Source claims, external findings and inference kept separate |

Supported inputs include accessible YouTube and Bilibili videos, course recordings, interviews, news, podcasts and local files. Platform support follows yt-dlp and varies by network, region, authentication, format and site changes. Use a permitted local copy when necessary. There is no login, DRM bypass, live capture or whole-playlist import.

VIS checks native audio/video capability first for uncaptioned material. GPT-6.3 Astra can be preferred in an authorized host session with actual media access and no unapproved costs. The CLI always uses local processing for local files. Native access, visual interpretation and external research depend on the host. Read the [privacy notes](docs/privacy.md) before working with confidential material.

## Analysis modes

| Flag | Output |
|---|---|
| `quick` | Quick Summary, audience, viewing value and key timestamps |
| `deep` | Deep Analysis, chapters, reasoning and evidence |
| `academic` | Academic Analysis, framework, methods, findings and research ideas |
| `critical` | Critical Analysis, assumptions, weaknesses and fact checks |
| `financial` | Financial Analysis, mechanisms, data, forecasts and risks |
| `language` | Language Learning, aligned bilingual text, terminology and idioms |
| `synthesis` | Multi-video Synthesis, comparisons, conflicts and corroboration |
| `transcript` | Full Transcript, original text and SRT with timecodes |

## Storage and configuration

The batch file and per-source work directories default to `~/Videos/VIS`. Each successful item's `folder` contains `evidence.json`, `frames.json`, `transcript.txt` and `transcript.srt`. Image paths are relative to that result folder. Empty transcript files can accompany video-only evidence. Check warnings and coverage before drawing conclusions. Reuse the same inputs and output root to resume. Use `--refresh` to reacquire remote media.

Copy [the example](examples/config.example.json) to `~/.local/share/video-intelligence-skill/config.json`, or use `--config FILE`. CLI flags override file values. Defaults use one job at a time, three CPU threads, a 180-second checkpoint interval and 1280-pixel frames. See [configuration, errors and cache rules](docs/runtime.md).

## Limits and safety

- Whisper can miss speech, misread names, hallucinate over music or miss rapid code-switching. Scores are heuristics. VTT voice labels and stereo channel dominance provide hints only.
- Sampled images can miss quick actions. Inspect the image to verify formulas, axis labels and screen details. OCR availability varies by OS and language.
- Local jobs retain files. The selected host may send evidence to a cloud model. Use the CLI alone for strict offline preparation. Never commit media, credentials, local configuration or generated evidence.
- Use trusted inputs and configuration. This is a local single-user tool. Do not expose it as an unrestricted URL service.

## Development

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests -v
```

The tests generate temporary media and require FFmpeg 6+ and FFprobe. They need no network or weights after dependency installation. On macOS run `python3 tests/smoke_macos.py` after a standard install to test real four-language recognition with installed system voices. [Release checks](docs/release.md) cover reproducibility and dependency review.

[MIT license](LICENSE) for VIS source. [Third-party software and models](docs/dependencies.md) retain their own licenses.
