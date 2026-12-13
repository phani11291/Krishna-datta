# After the first verified cloud build, pin OLLAMA_IMAGE to its tested digest.
ARG OLLAMA_IMAGE=ollama/ollama:latest
FROM ${OLLAMA_IMAGE} AS ollama
FROM python:3.13-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    LLM_PROVIDER=ollama OLLAMA_MODEL=qwen2.5:3b \
    OLLAMA_HOST=127.0.0.1:11434 OLLAMA_BASE_URL=http://127.0.0.1:11434 \
    OLLAMA_MODELS=/var/data/orbit/models DATABASE_PATH=/var/data/orbit/tickets.db \
    LLM_TIMEOUT=120 PORT=10000
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates libgomp1 libvulkan1 libopenblas0-pthread \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ollama /usr/bin/ollama /usr/bin/ollama
COPY --from=ollama /usr/lib/ollama /usr/lib/ollama
WORKDIR /app
COPY requirements-lock.txt ./
RUN python -m pip install --no-cache-dir -r requirements-lock.txt
COPY app.py ./
COPY src ./src
COPY data/employees.json data/sample_tickets.json data/knowledge_base.json ./data/
COPY scripts/seed_database.py ./scripts/
COPY deploy/start_cloud.py ./deploy/start_cloud.py
RUN mkdir -p /var/data/orbit
EXPOSE 10000
CMD ["python", "deploy/start_cloud.py"]
