#!/usr/bin/env bash
# Inicia a API FastAPI localmente
set -e
cd "$(dirname "$0")/.."
export PYTHONPATH="${PYTHONPATH:-$(pwd)}"
source .venv/bin/activate 2>/dev/null || true
uvicorn app.main:app --reload --host 0.0.0.0 --port "${API_PORT:-8000}"
