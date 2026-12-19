#!/usr/bin/env bash
# Mode développement : API sur 8000 + interface Vite avec rechargement à chaud sur 5173.
set -e
cd "$(dirname "$0")/.."
python3 -m pip install --user -q -r requirements.txt
if [ ! -d web/node_modules ]; then (cd web && npm ci --no-audit --no-fund); fi
python3 -m uvicorn api.main:app --port 8000 --reload &
cd web && npm run dev
