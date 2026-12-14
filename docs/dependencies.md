# Dependency inventory

Only VIS source is distributed in this repository. The inventory below reflects the package metadata from the v0.1.0 Apple Silicon environment. The [version snapshot](../requirements.lock) records Python packages. No wheels, binaries, media, voices or model weights are bundled.

| Component | Role | Reported license |
|---|---|---|
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) | Separate downloader command | Unlicense for the Python package |
| [yt-dlp-ejs](https://github.com/yt-dlp/ejs) and [Deno](https://deno.com/) | JavaScript challenges | Unlicense AND MIT AND ISC for EJS, MIT for Deno |
| [pywhispercpp](https://github.com/absadiki/pywhispercpp) and [whisper.cpp](https://github.com/ggml-org/whisper.cpp) | Local transcription | MIT |
| [Whisper](https://github.com/openai/whisper) and [converted weights](https://huggingface.co/ggerganov/whisper.cpp) | Multilingual speech model | MIT |
| [FFmpeg and FFprobe](https://ffmpeg.org/legal.html) | External tools | Build-dependent. The local FFmpeg 9.1 build reported LGPL-2.1-or-later. GPL builds also exist. |
| NumPy | Audio arrays | BSD-3-Clause, 0BSD, MIT, Zlib and CC0-1.0 per wheel metadata |
| mutagen | Optional media support via yt-dlp defaults | GPL-2.0-or-later |
| certifi, tqdm | Trust store and progress | MPL-2.0 for certifi, MPL-2.0 AND MIT for tqdm |
| requests, urllib3, charset-normalizer, idna | Networking | Apache-2.0, MIT, MIT, BSD-3-Clause respectively |
| pycryptodomex, brotli, websockets, platformdirs | Downloader and runtime helpers | BSD/public domain, MIT, BSD-3-Clause, MIT respectively |
| Apple Vision, Swift SDK, system speech voices | Optional OCR and local smoke tests | Provided by the operating system under applicable platform terms |

The MIT grant in this repository covers VIS code. Third-party license and notice obligations still apply to their respective components. In particular, do not package a prebuilt environment under the VIS license. Review the exact binary builds and all included notices before any redistribution. This inventory is a technical review of the installed versions.
