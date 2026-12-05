#!/usr/bin/env bash
# Opens Vocab 500 in its own window (no tabs or address bar) in a Chromium-based browser, else the default browser.
# It opens the online app, because Google sign-in (progress sync) does not work from a file; after the first
# visit the online app also opens offline (its service worker keeps a copy).
# `open.sh --file` opens the files in this folder instead (no sign-in; for trying local changes).
DIR="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
URL="https://atiq-rahman.github.io/500-words/"
[ "$1" = "--file" ] && URL="file://$DIR/index.html"
for b in brave brave-browser brave-browser-stable google-chrome google-chrome-stable chromium chromium-browser microsoft-edge; do
  if command -v "$b" >/dev/null 2>&1; then exec "$b" --app="$URL" >/dev/null 2>&1; fi
done
exec xdg-open "$URL" >/dev/null 2>&1
