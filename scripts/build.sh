#!/usr/bin/env bash
# Vercel build: install the pipeline's Python deps, pull fresh nflverse play-by-play,
# grade every 4th down, and write public/data/story.json for the static site.
set -euo pipefail
PY=$(command -v python3 || command -v python)
echo "Using $($PY --version)"
$PY -m pip install --disable-pip-version-check -q -r requirements.txt \
  || $PY -m pip install --disable-pip-version-check -q --break-system-packages -r requirements.txt \
  || $PY -m pip install --disable-pip-version-check -q --user -r requirements.txt
PBP_CACHE=/tmp/pbp STORY_OUT=public/data/story.json $PY pipeline/analysis.py
test -s public/data/story.json
echo "story.json: $(wc -c < public/data/story.json) bytes"
