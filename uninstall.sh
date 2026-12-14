#!/bin/sh
set -eu
root=$(CDPATH='' cd -P "$(dirname "$0")" && pwd)
case "${1:-codex}" in
    codex) base=${CODEX_HOME:-"$HOME/.codex"}/skills ;;
    claude) base="$HOME/.claude/skills" ;;
    gemini) base="$HOME/.gemini/skills" ;;
    *) echo 'Usage: ./uninstall.sh [codex|claude|gemini]' >&2; exit 2 ;;
esac
dest="$base/video-intelligence-skill"
if [ -L "$dest" ] && [ "$(readlink "$dest")" = "$root" ]; then
    unlink "$dest"
    echo "Skill unlinked. Shared runtime, checkout and evidence retained."
else
    echo "No matching link. Nothing removed."
fi
