#!/bin/bash
set -euo pipefail

MODEL_READY_FILE=/tmp/qwen-model-ready
OLLAMA_LOG=/tmp/ollama.log
rm -f "$MODEL_READY_FILE"

if [[ -d /runpod-volume ]]; then
  export OLLAMA_MODELS=/runpod-volume/ollama/models
  mkdir -p "$OLLAMA_MODELS"
fi

ollama serve >"$OLLAMA_LOG" 2>&1 &
OLLAMA_PID=$!
python3 -u /app/proxy.py &
PROXY_PID=$!

cleanup() {
  kill "$PROXY_PID" "$OLLAMA_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

for _ in $(seq 1 120); do
  if curl -fsS --max-time 2 http://127.0.0.1:11434/api/version >/dev/null; then
    break
  fi
  kill -0 "$PROXY_PID" 2>/dev/null || {
    echo "OpenAI proxy exited during startup" >&2
    exit 1
  }
  kill -0 "$OLLAMA_PID" 2>/dev/null || {
    tail -n 100 "$OLLAMA_LOG" >&2 || true
    exit 1
  }
  sleep 0.5
done

curl -fsS --max-time 2 http://127.0.0.1:11434/api/version >/dev/null || {
  tail -n 100 "$OLLAMA_LOG" >&2 || true
  exit 1
}

if [[ "${SKIP_MODEL_PULL:-0}" != "1" ]]; then
  [[ -n "${OLLAMA_MODEL:-}" ]] || {
    echo "OLLAMA_MODEL must be set" >&2
    exit 1
  }
  echo "Pulling $OLLAMA_MODEL"
  ollama pull "$OLLAMA_MODEL"
fi

touch "$MODEL_READY_FILE"
echo "Qwen worker ready on port ${PORT:-8000}"
wait "$PROXY_PID"
