#!/bin/bash
# Publish the map to docs/ for GitHub Pages.
# Run from the repo root: ./publish.sh
#
# GitHub Pages setup: Settings → Pages → Source: "Deploy from branch",
# Branch: main (or your branch), Folder: /docs
#
# Files intentionally excluded from publish:
#   server.py, tagger.html, landmark_tagger.html  (local dev tools only)

set -e

DEST="$(dirname "$0")/docs"
SRC="$(dirname "$0")/map"

mkdir -p "$DEST/images" "$DEST/audio"

cp "$SRC/index.html"  "$DEST/index.html"
cp "$SRC/data.json"   "$DEST/data.json"

# Sync media — only files, no deletions (use rsync if available, else cp)
if command -v rsync &>/dev/null; then
  rsync -a --exclude='.*' "$SRC/images/" "$DEST/images/"
  rsync -a --exclude='.*' "$SRC/audio/"  "$DEST/audio/"
else
  cp -r "$SRC/images/." "$DEST/images/"
  cp -r "$SRC/audio/."  "$DEST/audio/"
fi

echo "Published to docs/  — commit and push to deploy."
