#!/bin/sh
set -eu
umask 077
root=$(CDPATH='' cd -P "$(dirname "$0")" && pwd)
home=${VIS_HOME:-"$HOME/.local/share/video-intelligence-skill"}
export VIS_HOME="$home"
export PATH="$home/venv/bin:$home/ffmpeg/bin:$PATH"
export PYTHONNOUSERSITE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
unset PYTHONPATH PYTHONHOME
if ! test -x "$home/venv/bin/python"; then
  echo 'Run ./install.sh first.' >&2
  exit 2
fi
exec "$home/venv/bin/python" -B "$root/main.py" "$@"
