#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
if curl --fail --silent --max-time 2 http://127.0.0.1:3000/ >/dev/null; then
  exit 0
fi

log_file="${TMPDIR:-/tmp}/soundcut.log"
nohup .venv/bin/python app.py >"$log_file" 2>&1 </dev/null &
for attempt in {1..20}; do
  if curl --fail --silent --max-time 2 http://127.0.0.1:3000/ >/dev/null; then
    exit 0
  fi
  sleep 0.5
done

cat "$log_file" >&2
exit 1
