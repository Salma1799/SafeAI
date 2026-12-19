# Architecture

SafeAI tourne **sur place, sur un PC du chantier** (par exemple un PC IA Lenovo), sans dépendre d'Internet pour l'analyse.

```mermaid
flowchart LR
    subgraph Chantier
        CAM[Caméras / drone / photos du chef]
        FICHE[Fiche du chantier]
    end
    subgraph PC["PC IA sur place (hors ligne)"]
        PPE["ppe.py<br>YOLOv8 : casques"]
        RISK["risk_engine.py<br>LightGBM : risque par zone"]
        PREV["prevention.py<br>catalogue + priorisation<br>urgence × coût"]
        UI["plateforme.py + safeai_ui.py<br>Streamlit"]
    end
    CAM --> PPE
    FICHE --> RISK
    PPE -- casques manquants --> PREV
    RISK -- score 0-100 par zone --> PREV
    PREV --> UI
    UI --> PDF["Plan PDF à signer"]
    UI --> BRIEF["Briefing du matin<br>(TXT, WhatsApp)"]
    UI --> HSE["Tableau de bord HSE"]
```

## Modules

| Fichier | Rôle | Entrées | Sorties |
|---|---|---|---|
| `plateforme.py` | Point d'entrée Streamlit, onglets | — | Interface |
| `safeai_ui.py` | Écrans métier, charte graphique, graphiques Plotly | Fiche, modèle | Tuiles, matrice, suivi |
| `prevention.py` | Catalogue de 23 mesures BTP, criticité, priorisation | `Site`, scores par zone | Plan classé, briefing |
| `risk_engine.py` | Préparation des données, LightGBM, validation par chantier | CSV / Excel de chantiers | Modèle, AUC, Brier, facteurs |
| `train_model.py` | Jeu de données **simulé** de 60 chantiers | — | DataFrame |
| `ppe.py` | Détection casque / tête nue (YOLOv8, Hugging Face) | Photo | Détections, taux de conformité |
| `vision.py` | Détection expérimentale de garde-corps manquant (Roboflow) | Photo, image de vidéo | Zones à vérifier |
| `pdf_export.py` | Plan de prévention A4 avec cases « fait » et visa HSE | Plan, briefing | PDF |

## Priorisation : de la fiche au plan

1. Le modèle estime un **score 0-100** par zone (gros œuvre, levage, fouilles) à partir de la météo, des engins, des sous-traitants, des presque-accidents et des non-conformités.
2. `prevention.py` garde les mesures **applicables** au chantier (pas de mesure grue sans grue, pas de blindage sans fouille profonde).
3. Pour chaque mesure : **criticité = gravité × probabilité**. La probabilité monte avec les conditions aggravantes, le score de la zone et les casques manquants vus par la caméra.
4. Une mesure est **urgente** si sa criticité est ≥ 12, ou si elle est obligatoire pour un risque très grave.
5. Croisement avec le **coût** → 4 cases : *À faire aujourd'hui*, *À planifier vite*, *Routine*, *À évaluer*.

## Exécution

| Mode | Commande |
|---|---|
| Local | `python -m streamlit run plateforme.py` |
| Codespaces | Ouvrir le dépôt : `.devcontainer/` installe et lance l'appli sur le port 8501 |
| Docker | `docker build -t safeai . && docker run -p 8501:8501 safeai` |
