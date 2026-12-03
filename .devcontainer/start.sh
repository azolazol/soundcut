#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
app_url="http://127.0.0.1:${PORT:-3000}/"
if curl --fail --silent --max-time 2 "$app_url" >/dev/null; then
  exit 0
fi

if ! command -v ffmpeg >/dev/null; then
  sudo apt-get update
  sudo apt-get install -y ffmpeg
fi

if [[ ! -x .venv/bin/python ]]; then
  python3 -m venv .venv
fi
if ! .venv/bin/python -c 'import yt_dlp' 2>/dev/null; then
  .venv/bin/python -m pip install -r requirements.txt
fi

log_file="${TMPDIR:-/tmp}/soundcut.log"
nohup .venv/bin/python app.py >"$log_file" 2>&1 </dev/null &
for attempt in {1..20}; do
  if curl --fail --silent --max-time 2 "$app_url" >/dev/null; then
    exit 0
  fi
  sleep 0.5
done

cat "$log_file" >&2
exit 1
