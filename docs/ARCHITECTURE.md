# Architecture

SafeAI tourne **sur place, sur un PC du chantier** (par exemple un PC IA Lenovo). Seuls la météo (Open-Meteo) et le premier téléchargement du modèle de casques demandent Internet.

```mermaid
flowchart LR
    subgraph Chantier
        CAM[Caméras · drone · téléphone du chef]
        FICHE[Fiche du chantier]
    end
    subgraph PC["PC sur place"]
        API["api/main.py · FastAPI"]
        PPE["ppe.py · YOLOv8 casques"]
        RISK["risk_engine.py · LightGBM"]
        PREV["prevention.py · urgence × coût"]
        MET["weather.py · Open-Meteo"]
        WEB["web/ · React + three.js"]
    end
    CAM --> PPE --> API
    FICHE --> API
    MET --> API
    API --> RISK --> PREV
    PREV --> API --> WEB
    WEB --> HSE["Chef de chantier · responsable HSE"]
```

## Dossiers

| Dossier / fichier | Rôle |
|---|---|
| `web/` | Interface React (Vite, TypeScript, Tailwind) |
| `web/src/components/Layout.tsx` | Barre latérale groupée, barre du haut, sélecteur de chantier, panneau « Alertes à traiter » |
| `web/src/twin/SiteTwin3D.tsx` | Jumeau 3D : bâtiment étage par étage, trémies, garde-corps (rouge là où il manque), échafaudage, grue animée, fouille, engins, drone, ouvriers, épingles |
| `web/src/pages/` | Tableau de bord, jumeau, plan interactif, fiche d'un point, alertes, analyse IA, météo, plan de prévention, appareils, tous les chantiers, connexion |
| `web/src/lib/` | Client de l'API, état partagé (chantier courant, alertes, voix), couleurs des états |
| `api/main.py` | Routes `/api/...` et service de l'interface compilée |
| `api/demo.py` | Chantiers de démonstration : fiche, zones, points de contrôle, appareils |
| `prevention.py` | 23 mesures BTP, criticité, priorisation, briefing |
| `risk_engine.py`, `train_model.py` | Modèle de risque et jeu de 60 chantiers simulés |
| `ppe.py`, `vision.py` | Vision : casques (YOLOv8), garde-corps d'échafaudage (Roboflow) |
| `weather.py`, `pdf_export.py` | Météo, export PDF |
| `plateforme.py` | Labo expert Streamlit (import de données réelles) |

## Routes de l'API

| Route | Rôle |
|---|---|
| `POST /api/auth/login` | Connexion (compte de démonstration) |
| `GET /api/sites`, `GET /api/sites/{id}` | Chantiers, fiche, zones avec score, comptage des états |
| `GET /api/sites/{id}/points[/{n}]` | Points de contrôle, fiche d'un point avec historique |
| `GET /api/sites/{id}/plan`, `POST …/plan/{code}/toggle`, `GET …/plan.pdf` | Plan classé, suivi, PDF |
| `GET /api/sites/{id}/alerts`, `POST /api/alerts/{id}/read`, `POST …/alerts/read-all` | Alertes et lecture |
| `GET /api/sites/{id}/weather` | Météo du jour, 7 jours, heure par heure |
| `GET/POST /api/sites/{id}/devices` | Appareils, ajout avec clé |
| `POST /api/sites/{id}/vision/ppe` | Analyse des casques sur une photo |
| `GET /api/portfolio` | Ce que le modèle apprend des 60 chantiers |

`SAFEAI_WEATHER_FIXTURE=1` remplace Open-Meteo par une météo d'exemple, pour les tests et une démo hors ligne.
