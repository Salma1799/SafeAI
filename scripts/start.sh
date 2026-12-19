#!/usr/bin/env bash
# Lance SafeAI (Codespaces ou PC). Installe les dépendances au premier lancement.
set -e
cd "$(dirname "$0")/.."
python3 -m pip install --user -q -r requirements.txt
echo "SafeAI démarre : ouvrez le port 8501 (onglet PORTS → globe)."
echo "Compte de démonstration : demo@safeai.ma / safeai-2026"
exec python3 -m streamlit run plateforme.py --server.headless true --server.port 8501
