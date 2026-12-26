#!/bin/bash
# Local launcher for the BTC Analyst dashboard (Windows-friendly).
# Starts a local static server on 127.0.0.1:8137 (if not already running) and
# opens the dashboard in the default browser.
cd "$(dirname "$0")"

PORT=8137
PY=python3
if ! command -v python3 >/dev/null 2>&1; then
  PY=py
fi

# Start server in background if the port looks free
if ! curl -fsS "http://127.0.0.1:$PORT/index.html" >/dev/null 2>&1; then
  nohup "$PY" -m http.server $PORT >/dev/null 2>&1 &
  sleep 2
fi

# Open default browser
url="http://127.0.0.1:$PORT/index.html"
if command -v xdg-open >/dev/null 2>&1; then
  xdg-open "$url"
elif command -v start >/dev/null 2>&1; then
  start "$url"
fi
