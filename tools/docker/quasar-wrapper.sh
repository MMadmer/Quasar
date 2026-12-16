#!/bin/sh
# `quasar` inside the container: the Terminal, with the address and the API key of the server this container runs, so that
# `docker exec <name> quasar monitor --once`, `quasar status` and `quasar connect opencode` work without typing either.
# A key or address you set yourself (QUASAR_API_KEY, QUASAR_URL, --url) always wins.
KEY_FILE="${QUASAR_KEY_FILE:-/data/state/api-key}"
if [ -z "${QUASAR_API_KEY:-}" ] && [ -r "$KEY_FILE" ]; then
  QUASAR_API_KEY=$(cat "$KEY_FILE"); export QUASAR_API_KEY
fi
QUASAR_URL="${QUASAR_URL:-http://127.0.0.1:${PORT:-8080}}"; export QUASAR_URL
exec /opt/quasar/terminal/bin/quasar "$@"
