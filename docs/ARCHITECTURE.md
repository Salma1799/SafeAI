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
        PPE["safeai/ppe.py · YOLOv8 casques"]
        RISK["safeai/risk_engine.py · LightGBM"]
        PREV["safeai/prevention.py · urgence × coût"]
        MET["safeai/weather.py · Open-Meteo"]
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
| `web/src/components/Layout.tsx` | Barre latérale (Pilotage, Surveillance, Chantier, Gestion), sélecteur de chantier, état du PC sur place, panneau « Alertes à traiter » |
| `web/src/pages/` | Tableau de bord, fiche chantier, plan de prévention, briefing Darija, caméras et constats, presque-accidents, alertes, météo, jumeau, plan interactif, appareils, rapports, tous les chantiers, connexion |
| `web/src/twin/SiteTwin3D.tsx` | Jumeau 3D : bâtiment étage par étage, trémies, garde-corps, échafaudage, grue animée, fouille, engins, drone, épingles |
| `api/main.py` | Routes `/api/...`, documentation `/api/docs`, service de l'interface compilée |
| `api/demo.py` | Chantiers de démonstration : fiche, zones, points de contrôle, appareils |
| `safeai/prevention.py` | Référentiel de 41 mesures, règles d'application, criticité, plan du jour |
| `safeai/darija.py` | Consignes en Darija (latin + arabe), briefing par équipe, LLM local optionnel (RAG sur le référentiel) |
| `safeai/store.py` | Stockage SQLite local : mesures faites, validations HSE, presque-accidents, briefings, constats, journal d'audit |
| `safeai/risk_engine.py`, `safeai/train_model.py` | Modèle de risque et jeu de 60 chantiers simulés |
| `safeai/ppe.py`, `safeai/vision.py` | Vision : casques (YOLOv8), garde-corps d'échafaudage (Roboflow, labo) |
| `safeai/weather.py`, `safeai/pdf_export.py` | Météo, PDF du plan et rapport de prévention |
| `labo/` | Labo expert Streamlit (import de données réelles) : `python -m streamlit run labo/plateforme.py` |

## Routes de l'API

| Route | Rôle |
|---|---|
| `GET /api/health` | État du PC : version, hors ligne, LLM branché, images conservées (toujours non) |
| `POST /api/auth/login` | Connexion (compte de démonstration) |
| `GET /api/sites`, `POST /api/sites`, `GET /api/sites/{id}`, `PUT …/fiche` | Chantiers, création depuis la fiche, fiche modifiable |
| `GET /api/sites/{id}/points[/{n}]` | Points de contrôle, fiche d'un point avec historique et consigne Darija |
| `GET …/plan`, `POST …/plan/{code}/toggle`, `POST/DELETE …/plan/validate`, `GET …/plan.pdf` | Plan (référentiel → possibles → du jour), suivi, validation HSE, PDF |
| `GET /api/referentiel` | Les 41 mesures avec règle, référence et consigne Darija |
| `GET …/briefing[?llm=true]`, `POST …/briefing/sent` | Briefing Darija par équipe, envoi tracé |
| `GET/POST …/near-misses`, `PATCH /api/near-misses/{id}` | Registre des presque-accidents |
| `GET …/alerts`, `POST /api/alerts/{id}/read`, `POST …/alerts/read-all` | Alertes (points, caméra, presque-accidents, météo) |
| `GET …/weather`, `GET/POST …/devices` | Météo, appareils |
| `POST …/vision/ppe`, `GET …/constats` | Analyse des casques (image effacée), historique des comptages |
| `GET …/report`, `GET …/report.pdf` | Indicateurs d'impact, journal d'audit, rapport PDF |
| `GET /api/portfolio` | Ce que le modèle apprend des 60 chantiers |

## Variables d'environnement

| Variable | Effet |
|---|---|
| `SAFEAI_DB` | Chemin de la base SQLite (défaut `data/safeai.db`, `:memory:` pour les tests) |
| `SAFEAI_WEATHER_FIXTURE=1` | Météo d'exemple au lieu d'Open-Meteo : démo et tests 100 % hors ligne |
| `SAFEAI_LLM_URL`, `SAFEAI_LLM_MODEL` | Serveur Ollama local et modèle Darija (ex. Atlas-Chat) pour reformuler le briefing |
