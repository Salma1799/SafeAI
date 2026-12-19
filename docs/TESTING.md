# Tests

```
pip install -r requirements.txt -r requirements-dev.txt
ruff check .
pytest -q
cd web && npm ci && npm run build   # vérifie aussi les types TypeScript
```

Tout tourne automatiquement sur GitHub à chaque push (`.github/workflows/tests.yml`) : lint Python, tests, compilation de l'interface.
Les tests utilisent une base SQLite en mémoire et une météo d'exemple : ils ne demandent pas Internet.

| Fichier | Ce qui est vérifié |
|---|---|
| `tests/test_prevention.py` | Tri « urgent et peu coûteux d'abord » ; mesures selon le chantier ; **chantier de démo : 32 mesures possibles, 6 du jour** ; obligatoire très grave toujours urgent ; danger constaté en tête ; briefing toujours dans le plan du jour |
| `tests/test_briefing.py` | Chaque mesure a sa consigne et sa question de vérification ; briefing par équipe ; l'IA générative absente ou injoignable ne bloque rien |
| `tests/test_api.py` | Connexion, chantier, plan et cases à cocher, **validation HSE**, briefing et envoi, **presque-accident du signalement au traitement**, création d'un chantier depuis la fiche, **risques classés sans probabilité**, **test du modèle**, **constats validés par le chef et checklist**, origine et type des mesures, rapport et PDF, santé et référentiel |
| `tests/test_ppe_pdf.py` | Lecture des détections YOLO (personnes, casques, gilets), taux de conformité, casque manquant → mesure EPI urgente, PDF |
| `tests/test_vision.py` | Lecture d'image, extraction d'une image de vidéo, cloud désactivé par défaut |

## Tester le modèle de vision

```
pip install -r requirements-vision.txt
python scripts/test_vision.py                 # photo de démo
python scripts/test_vision.py mes_photos/     # vos photos de chantier
```

Le premier lancement télécharge les poids depuis Hugging Face (Internet une fois, par exemple dans Codespaces). Comparez les détections avec ce que vous voyez, et notez les erreurs (photo floue, casque mal détecté).

## Script de démo pour le jury (90 secondes)

| Temps | Ce qu'on fait | Ce que le jury doit voir |
|---|---|---|
| 0–20 s | **Fiche chantier** → « Nouveau chantier » : R+5, une grue, une tranchée (fouilles), été | Le plan apparaît avec l'origine de chaque mesure |
| 20–45 s | **Plan de prévention** | Les mesures classées : collectif, organisation, EPI ; 32 → 6 ; valider le plan |
| 45–65 s | **Caméras et constats** → Webcam : un membre enlève son casque | La détection apparaît, l'alerte arrive au chef, qui valide le constat |
| 65–90 s | **Briefing du matin** | Les consignes du jour et une question de vérification |

Ouvrir aussi **Test du modèle** si le jury demande « votre modèle est vraiment entraîné ? ».
