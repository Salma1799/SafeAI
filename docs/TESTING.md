# Tests

```
pip install -r requirements.txt pytest
pytest -q
```

Les tests tournent aussi automatiquement sur GitHub à chaque push (`.github/workflows/tests.yml`).

| Fichier | Ce qui est vérifié |
|---|---|
| `test_prevention.py` | Le plan est trié « urgent et peu coûteux d'abord » ; les mesures dépendent du chantier (pas de grue → pas de mesure de levage ; fouille profonde → blindage) ; le briefing reprend les mesures du jour |
| `test_ppe_pdf.py` | Lecture des détections YOLO (casque / tête nue, seuil de confiance) ; taux de conformité ; un casque manquant rend la mesure EPI urgente ; le PDF est bien généré |
| `test_api.py` | Connexion, chantier et comptage des points, plan trié et cases à cocher, alertes urgentes en premier et lecture, PDF, ajout d'appareil, chantier inconnu |
| `test_api.py` | Connexion, chantier et comptage des points, plan trié et cases à cocher, alertes urgentes en premier et lecture, PDF, ajout d'appareil, chantier inconnu |
| `test_vision.py` | Lecture d'image, extraction d'une image de vidéo, cloud désactivé par défaut |

L'interface est compilée à chaque push (`npm run build`) par le même workflow.

L'interface est compilée à chaque push (`npm run build`) par le même workflow.

## Tests manuels avant la démo

1. **🏗️ Mon chantier** → « Générer le plan » : 4 tuiles, 4 cases, matrice, briefing, PDF téléchargeable.
2. Cocher 2 mesures → **📊 Tableau de bord HSE** : la tuile « Plan » affiche 2 / N.
3. **📷 Vision → Casques** → « Analyser » (le premier lancement télécharge le modèle, Internet requis une fois).
4. Revenir dans **🏗️ Mon chantier** et régénérer : si la caméra a vu des têtes nues, la mesure EPI passe en « À faire aujourd'hui ».
