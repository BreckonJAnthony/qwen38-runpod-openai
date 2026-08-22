# Qwen3.8 RunPod OpenAI worker

This image wraps Ollama's OpenAI-compatible API for a RunPod load-balanced Serverless endpoint.

- `/ping` reports `204` while the configured model downloads and `200` when it is ready.
- `/v1/*` requests are proxied to Ollama, with the requested model rewritten to `OLLAMA_MODEL`.
- Streaming and tool-call responses pass through without buffering.
- The model is pulled from `OLLAMA_MODEL` when a worker first starts.

The production endpoint uses zero minimum workers, one maximum worker, FlashBoot, a 60-second idle timeout, and the reviewed 5090/48 GB GPU pools.
