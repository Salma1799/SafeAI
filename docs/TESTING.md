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
| `tests/test_darija.py` | Chaque mesure a sa consigne en Darija (latin + arabe) ; briefing par équipe ; le LLM absent ou injoignable ne bloque rien |
| `tests/test_api.py` | Connexion, chantier, plan et cases à cocher, **validation HSE**, briefing et envoi, **presque-accident du signalement au traitement**, création d'un chantier depuis la fiche, rapport et PDF, santé et référentiel, alertes, appareils |
| `tests/test_ppe_pdf.py` | Lecture des détections YOLO, taux de conformité, casque manquant → mesure EPI urgente, PDF |
| `tests/test_vision.py` | Lecture d'image, extraction d'une image de vidéo, cloud désactivé par défaut |

## Parcours de démo (2 minutes)

1. **Fiche chantier** : montrer la fiche de la Résidence Al Amal (R+5, grue, 45 ouvriers).
2. **Plan de prévention** : 41 → **32 → 6**. Valider le plan du jour en tant que responsable HSE.
3. **Caméras et constats** : « Analyser les casques » sur la photo de démo ; l'image est effacée, la mesure casque reste en tête.
4. **Briefing Darija** : choisir l'équipe « Grutier et élingueurs », écouter, envoyer sur WhatsApp.
5. **Presque-accidents** : traiter celui de la trémie (cause, action, « Marquer traité »).
6. **Rapports** : protections corrigées, presque-accidents traités, journal d'audit, PDF.
