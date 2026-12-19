# Contribuer à SafeAI

1. Créez une branche depuis `main`.
2. Installez : `pip install -r requirements.txt -r requirements-dev.txt` et `cd web && npm ci`.
3. Avant de pousser : `ruff check .`, `pytest -q` et `cd web && npm run build`.
4. Ouvrez une pull request : la CI rejoue les mêmes vérifications.

## Règles du projet

- **Une règle de sécurité = du code + un test.** Si une mesure devient obligatoire, ajoutez le test qui le prouve.
- **Le référentiel est la seule source.** Une nouvelle mesure dans `safeai/prevention.py` doit avoir son origine et son type, et sa consigne orale dans `safeai/briefing.py` (des tests le vérifient).
- **Aucune image ni donnée personnelle stockée.** Seuls les comptages et les décisions vont dans la base.
- **L'IA propose, le responsable HSE décide.** Aucune action automatique sans validation humaine.
- Textes de l'interface et consignes en français simple.
