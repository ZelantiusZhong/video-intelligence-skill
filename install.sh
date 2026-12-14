#!/bin/sh
set -eu
umask 077
root=$(CDPATH='' cd -P "$(dirname "$0")" && pwd)
home=${VIS_HOME:-"$HOME/.local/share/video-intelligence-skill"}
case "$home" in /*) ;; *) echo "VIS_HOME must be absolute" >&2; exit 2;; esac
export VIS_HOME="$home"
export PATH="$home/ffmpeg/bin:$PATH"
agent=${1:-codex}
case "$agent" in
    codex) base=${CODEX_HOME:-"$HOME/.codex"}/skills ;;
    claude) base="$HOME/.claude/skills" ;;
    gemini) base="$HOME/.gemini/skills" ;;
    none) base= ;;
    *) echo 'Usage: ./install.sh [codex|claude|gemini|none]' >&2; exit 2 ;;
esac
dest="$base/video-intelligence-skill"
if [ -n "$base" ] && { [ -e "$dest" ] || [ -L "$dest" ]; } && [ "$(readlink "$dest" || :)" != "$root" ] && [ "$dest" != "$root" ]; then
    echo "Skill directory already exists. No replacement performed." >&2
    exit 1
fi
python=${PYTHON:-python3}
"$python" -c 'import sys; assert sys.version_info >= (3,11), "Python 3.11+ required"'
for tool in ffmpeg ffprobe; do
    command -v "$tool" >/dev/null || { echo 'Install FFmpeg 6+ with FFprobe first.' >&2; exit 1; }
done
ffmpeg -hide_banner -h full 2>&1 | grep -q -- '-fps_mode' || { echo 'Upgrade FFmpeg to 6 or newer.' >&2; exit 1; }
mkdir -p "$home/models"
if [ ! -x "$home/venv/bin/python" ]; then
    "$python" -m venv "$home/venv"
fi
py="$home/venv/bin/python"
"$py" -m pip install --disable-pip-version-check --only-binary=:all: -r "$root/requirements.txt"
"$py" -m pip check
"$py" -B "$root/scripts/model.py" "${VIS_MODEL:-base}"
if [ "$(uname -s)" = Darwin ] && command -v swiftc >/dev/null; then
    if [ ! -x "$home/ocr" ] || [ "$root/scripts/ocr.swift" -nt "$home/ocr" ]; then
        swiftc -O "$root/scripts/ocr.swift" -o "$home/ocr.tmp" && mv "$home/ocr.tmp" "$home/ocr" || echo "OCR unavailable. Inspect images directly." >&2
    fi
fi
"$root/scripts/vis.sh" --doctor
if [ -n "$base" ]; then
    mkdir -p "$base"
    if [ ! -e "$dest" ]; then ln -s "$root" "$dest"; fi
fi
echo "VIS ready ($agent). Keep this checkout in place."
