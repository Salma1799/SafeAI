#!/usr/bin/env bash
# Lance SafeAI (Codespaces ou PC) : installe, compile l'interface et démarre le serveur.
set -e
cd "$(dirname "$0")/.."
python3 -m pip install --user -q -r requirements.txt
if [ ! -d web/node_modules ]; then (cd web && npm ci --no-audit --no-fund); fi
(cd web && npm run build --silent)
echo ""
echo "SafeAI démarre : ouvrez le port 8000 (onglet PORTS → globe)."
echo "Compte de démonstration : demo@safeai.ma / safeai-2026"
exec python3 -m uvicorn api.main:app --host 0.0.0.0 --port 8000
