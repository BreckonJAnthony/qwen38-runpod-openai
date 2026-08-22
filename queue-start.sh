#!/bin/bash
set -euo pipefail

if [[ -d /runpod-volume ]]; then
  export OLLAMA_MODELS=/runpod-volume/ollama/models
  mkdir -p "$OLLAMA_MODELS"
fi

ollama serve >/tmp/ollama.log 2>&1 &
OLLAMA_PID=$!
trap 'kill "$OLLAMA_PID" 2>/dev/null || true' EXIT INT TERM

for _ in $(seq 1 120); do
  if curl -fsS --max-time 2 http://127.0.0.1:11434/api/version >/dev/null; then
    break
  fi
  kill -0 "$OLLAMA_PID" 2>/dev/null || { tail -n 100 /tmp/ollama.log >&2; exit 1; }
  sleep 0.5
done

curl -fsS --max-time 2 http://127.0.0.1:11434/api/version >/dev/null

if [[ -n "${OLLAMA_MODEL:-}" ]]; then
  ollama pull "$OLLAMA_MODEL"
fi

exec /opt/venv/bin/python -u /app/queue-handler.py
