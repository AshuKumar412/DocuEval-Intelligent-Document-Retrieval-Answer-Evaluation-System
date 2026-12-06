#!/usr/bin/env bash
set -euo pipefail

echo "=== DocuEval Production EC2 Deployment ==="

if [ ! -f ".env" ]; then
  echo "[ERROR] .env not found. Copy .env.production.example to .env and configure CORS_ORIGINS first."
  exit 1
fi

echo "[1/4] Building and starting Docker Compose stack..."
docker compose up -d --build

echo "[2/4] Waiting for backend readiness..."
for i in $(seq 1 30); do
  if docker compose exec -T backend python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health/ready', timeout=2)" >/dev/null 2>&1; then
    echo "[OK] Backend is ready."
    break
  fi
  sleep 2
done

echo "[3/4] Pulling configured Ollama model inside private container..."
OLLAMA_MODEL_NAME=$(grep -E '^OLLAMA_MODEL=' .env | cut -d '=' -f2- || echo "llama3.2:3b")
docker compose exec -T ollama ollama pull "${OLLAMA_MODEL_NAME:-llama3.2:3b}"

echo "[4/4] Deployment status:"
docker compose ps
