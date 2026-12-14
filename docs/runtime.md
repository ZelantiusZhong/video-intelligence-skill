# Runtime reference

The launcher locates the checkout from its own path. The default VIS_HOME is `~/.local/share/video-intelligence-skill`. An absolute VIS_HOME can select another installation. The launcher prefers the runtime's venv and optional `ffmpeg/bin` before the inherited PATH. FFmpeg and FFprobe are external prerequisites.

## Configuration

Use `--config FILE` to select a trusted JSON object instead of VIS_HOME/config.json. Keys are optional. The launcher uses built-in values for omitted keys and then applies CLI overrides. The [sample](../examples/config.example.json) shows defaults for a standard installation. Unknown keys or invalid ranges are rejected.

| JSON key | Command | Behavior |
|---|---|---|
| output | --output DIR | Root for private batches, evidence and caches. Use a separate directory outside any public checkout. |
| mode | --mode NAME | One of the eight [modes](../references/modes.md). Does not invalidate evidence. |
| model | --model PATH | Existing local multilingual ggml Whisper weights. No automatic fetch at inference time. |
| speech | --speech auto, whisper, captions or off | Prefer usable captions, force recognition, require captions or omit speech. |
| language | --language auto, zh, en, ja, fr etc. | Re-detect at pauses or force a Whisper code. A code also filters remote captions. |
| chunk | --chunk 5…900 | Checkpoint length in seconds. Final rounding tails up to 50 ms join the previous chunk. |
| threads | --threads 1…16 | CPU threads for recognition. Jobs run sequentially. |
| confidence | --confidence 0…1 | Flag token probability geometric means below this threshold. Missing ASR scores also trigger review. |
| interval | --interval 1…3600 | Maximum target seconds between periodic frames. |
| scene | --scene 0…1 | Lower thresholds retain more cuts. Scene candidates are sampled at 2 fps, with at least two seconds between scene-triggered captures. |
| width | --width 320…3840 | Limit extracted image width. Cannot restore resolution missing from the source. |
| max_mb | --max-mb 1…100000 | Remote size target in MiB and post-download size check. Unknown lengths and intermediate streams may use more disk. |
| frames, ocr | --no-frames, --no-ocr, --frames, --ocr | Independently skip or enable image sampling and Apple Vision text recognition. |
| ffmpeg, ffprobe, downloader | JSON only | Trusted executable names on PATH or absolute executable paths. Supply a path without flags. |

For a fresh install, `VIS_MODEL=tiny ./install.sh codex` reduces memory and `VIS_MODEL=small ./install.sh codex` trades speed and storage for potential accuracy. The installer verifies the requested model and never overwrites an existing configuration. To change models later run `python3 scripts/model.py small` and set the model path explicitly. The CLI checks that a custom file exists. Only use weights you trust.

## Evidence and recovery

Each exact URL or resolved local path identifies a job. Query changes produce new jobs. The CLI hashes media content and keys speech and image checkpoints separately by settings. A completed download is reused if the cached size matches. Remote changes require `--refresh`. Keep partial files for yt-dlp to resume where the server permits it. Refresh does not force a new transcription of identical bytes. Reusing a result rewrites the generated evidence exports. Keep edits in separate files.

Caption candidates include same-stem UTF-8 VTT/SRT, requested remote human tracks in English, Chinese, Japanese and French, or a single embedded text track when there is no sidecar. Auto mode checks for large coverage gaps and avoids ambiguous remote tracks. A single subtitle may be a translation. Use `--speech whisper` for source-language verification. Bitmap subtitles require visual inspection. The first audio and first non-cover video tracks are used.

Each chunk stores its own speech records and frame index. Automatic speech detection splits at sustained pauses or quiet points within roughly 30 seconds, preserving offsets. A fixed language skips this step. Abrupt cuts, music and overlapping speech can still cause omissions. Channel hints require a threefold difference in mean absolute amplitude. Captions may include speaker tags. Neither provides biometric speaker identification.

- `batch-*.json` preserves input indexes, mode, status, job result location, warnings and cache hit counts.
- `evidence.json` includes seconds from media start, track information, chunk languages, cue text, confidence, speaker hints and frame references.
- `frames.json` lists timestamps, image paths and OCR candidates. A null OCR result means unavailable or skipped. An empty list means no text was detected.
- `transcript.txt` and `transcript.srt` contain timecoded cues. `[待核]` flags uncertain text and whole windows with no identifiable speech. Gaps within speech windows are not exhaustively annotated.

Exit 0 means the requested processing returned evidence. Review warnings even on success. Exit 1 means one or more sources failed, or a required doctor check failed. Exit 2 indicates an invocation or batch-output problem. A busy source is skipped to avoid conflicting writes. If a job stops, rerun it with the same settings. If an input is invalid, supply an authorized local export. If a decoder fails, verify the FFmpeg version and try the other modality. If a site changes, test an updated yt-dlp and EJS together in a separate environment before updating the pins.

## Apple Silicon notes

Start with base and three threads on an 8 GB M1. CPU inference avoids reserving a large GPU working set. OCR can be slow on first use. Reduce width, increase interval or disable OCR for lighter runs. Long videos, dense slides and high-resolution sources need additional disk. The CLI limits each recognition window, while the final JSON index grows with recording length.
