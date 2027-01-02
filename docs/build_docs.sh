#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "$0")/.." && pwd)"
export PYTHONPATH="$repo_root${PYTHONPATH:+:$PYTHONPATH}"
cd "$(dirname "$0")/source"
quartodoc build
quarto render
python generate_notebooks.py  # the lessons that run in the browser, into _site/run
