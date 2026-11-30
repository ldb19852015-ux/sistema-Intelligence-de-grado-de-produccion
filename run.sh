#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

if [ -d "venv" ]; then
  # shellcheck disable=SC1091
  source venv/bin/activate
elif [ -d ".venv" ]; then
  # shellcheck disable=SC1091
  source .venv/bin/activate
fi

if [ -f ".env" ]; then
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a
fi

echo "Iniciando servidor FastAPI (Charcutería La Merced)..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload