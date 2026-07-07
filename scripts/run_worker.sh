#!/usr/bin/env bash
# Inicia o worker RQ localmente
set -e
cd "$(dirname "$0")/.."
export PYTHONPATH="${PYTHONPATH:-$(pwd)}"
source .venv/bin/activate 2>/dev/null || true
rq worker tutor_ia_messages --url "${REDIS_URL:-redis://localhost:6379/0}"
