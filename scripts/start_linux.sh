#!/usr/bin/env bash
set -euo pipefail

HOST="${DADAI_HOST:-0.0.0.0}"
PORT="${DADAI_PORT:-8787}"

if [[ -x ".venv/bin/uvicorn" ]]; then
  exec .venv/bin/uvicorn app.main:app --host "$HOST" --port "$PORT"
fi

exec uvicorn app.main:app --host "$HOST" --port "$PORT"

