#!/usr/bin/env bash
# Usage:
#   ./run.sh                  -> Convert all PDFs in input/ to output/
#   ./run.sh document.pdf     -> Convert a single PDF file
#   ./run.sh dry              -> Preview what will be converted
#   ./run.sh test             -> Run test suite
#   ./run.sh [any cli flags]  -> Pass custom flags (e.g. ./run.sh -s 2 --overwrite)
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

if [ -x ".venv/bin/python" ]; then
    PYTHON=".venv/bin/python"
elif [ -x "venv/bin/python" ]; then
    PYTHON="venv/bin/python"
elif command -v python3 &>/dev/null; then
    PYTHON="python3"
else
    PYTHON="python"
fi

export PYTHONPATH="src:${PYTHONPATH:-}"

if [ "$1" = "test" ]; then
    exec "$PYTHON" -m unittest discover tests
fi

if [ "$1" = "dry" ] || [ "$1" = "preview" ]; then
    shift
    exec "$PYTHON" -m pdf2video.cli --dry-run "$@"
fi

if [ "$1" = "compact" ] || [ "$1" = "mini" ]; then
    shift
    exec "$PYTHON" -m pdf2video.cli --compact "$@"
fi

if [ "$1" = "overwrite" ] || [ "$1" = "force" ]; then
    shift
    exec "$PYTHON" -m pdf2video.cli --overwrite "$@"
fi

if [ -n "$1" ] && [ -f "$1" ] && [[ "$1" == *.pdf ]]; then
    PDF_FILE="$1"
    shift
    exec "$PYTHON" -m pdf2video.cli -i "$PDF_FILE" "$@"
fi

exec "$PYTHON" -m pdf2video.cli "$@"
