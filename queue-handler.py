#!/usr/bin/env python3
"""RunPod queue handler, adapted from runpod-workers/worker-ollama."""

import os

import requests
import runpod


OLLAMA_BASE_URL = "http://127.0.0.1:11434"
DEFAULT_MODEL = os.environ.get("OLLAMA_MODEL", "")
SESSION = requests.Session()


def get_local_models():
    response = SESSION.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=10)
    response.raise_for_status()
    return [model["name"] for model in response.json().get("models", [])]


def ensure_model(model):
    local = get_local_models()
    if model in local or f"{model}:latest" in local:
        return
    response = SESSION.post(
        f"{OLLAMA_BASE_URL}/api/pull",
        json={"model": model, "stream": False},
        timeout=3600,
    )
    response.raise_for_status()


def handler(job):
    job_input = job.get("input") or {}
    model = job_input.get("model") or DEFAULT_MODEL
    messages = job_input.get("messages")
    prompt = job_input.get("prompt")

    if not model:
        yield {"error": "No model specified."}
        return
    if not messages and not prompt:
        yield {"error": "Provide messages or prompt."}
        return

    try:
        ensure_model(model)
        if messages:
            endpoint = f"{OLLAMA_BASE_URL}/api/chat"
            payload = {"model": model, "messages": messages}
        else:
            endpoint = f"{OLLAMA_BASE_URL}/api/generate"
            payload = {"model": model, "prompt": prompt}

        for key in ("options", "format", "keep_alive", "tools", "system", "template", "think"):
            if key in job_input:
                payload[key] = job_input[key]

        stream = bool(job_input.get("stream", False))
        payload["stream"] = stream
        if stream:
            with SESSION.post(endpoint, json=payload, stream=True, timeout=3600) as response:
                response.raise_for_status()
                for line in response.iter_lines():
                    if line:
                        yield line.decode("utf-8")
        else:
            response = SESSION.post(endpoint, json=payload, timeout=3600)
            response.raise_for_status()
            yield response.json()
    except requests.RequestException as error:
        yield {"error": f"Ollama request failed: {error}"}


runpod.serverless.start({"handler": handler, "return_aggregate_stream": True})
