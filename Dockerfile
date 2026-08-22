FROM ollama/ollama:0.32.5

RUN export DEBIAN_FRONTEND=noninteractive \
    && apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl python3 \
    && rm -rf /var/lib/apt/lists/*

COPY proxy.py /app/proxy.py
COPY start.sh /app/start.sh
RUN chmod 0555 /app/start.sh /app/proxy.py

ENV PORT=8000 \
    PORT_HEALTH=8000 \
    HEALTH_CHECK_PATH=/ping \
    OLLAMA_HOST=127.0.0.1:11434 \
    OLLAMA_KEEP_ALIVE=-1 \
    OLLAMA_CONTEXT_LENGTH=65536 \
    OLLAMA_FLASH_ATTENTION=1 \
    OLLAMA_KV_CACHE_TYPE=q8_0 \
    OLLAMA_NUM_PARALLEL=1 \
    OLLAMA_MAX_LOADED_MODELS=1 \
    OLLAMA_MAX_QUEUE=32 \
    OLLAMA_LOAD_TIMEOUT=10m

EXPOSE 8000
ENTRYPOINT []
CMD ["/app/start.sh"]
