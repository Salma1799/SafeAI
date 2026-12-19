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
        PPE["safeai/ppe.py · YOLOv8 personnes, casques, gilets"]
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
| `web/src/pages/` | Tableau de bord, fiche chantier, plan de prévention, briefing du matin, caméras et constats (webcam), test du modèle, presque-accidents, alertes, météo, jumeau, plan interactif, appareils, rapports, tous les chantiers, connexion |
| `web/src/twin/SiteTwin3D.tsx` | Vue 3D du chantier : bâtiment étage par étage, trémies, garde-corps, échafaudage, grue animée, fouille, engins, drone, épingles |
| `api/main.py` | Routes `/api/...`, documentation `/api/docs`, service de l'interface compilée |
| `api/demo.py` | Chantiers de démonstration : fiche, zones, points de contrôle, appareils |
| `safeai/prevention.py` | Référentiel de 41 mesures, règles d'application, criticité, plan du jour |
| `safeai/briefing.py` | Consignes orales simples, briefing par équipe, question de vérification par consigne, IA générative locale optionnelle (mesures validées seulement) |
| `safeai/risques.py` | Classement des types de risques avec leurs facteurs, comparé à une base simple (jamais de probabilité affichée) |
| `safeai/model_eval.py` | Test du modèle : chantiers jamais vus, base simple, risques manqués, fausses alertes, stabilité |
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
| `GET /api/sites/{id}/points[/{n}]` | Points de contrôle, fiche d'un point avec historique et consigne |
| `POST …/points/{n}/verify`, `GET …/checklist` | Le chef valide un constat (confirmé, corrigé, fausse détection) ; checklist du jour avec constats regroupés et relances |
| `GET …/risques`, `GET /api/model/test` | Types de risques classés avec facteurs ; test honnête du modèle |
| `GET …/plan`, `POST …/plan/{code}/toggle`, `POST/DELETE …/plan/validate`, `GET …/plan.pdf` | Plan (référentiel → possibles → du jour), suivi, validation HSE, PDF |
| `GET /api/referentiel` | Les 41 mesures avec origine, type (collectif, organisation, EPI), référence et consigne |
| `GET …/briefing[?llm=true]`, `POST …/briefing/sent`, `POST …/briefing/quiz` | Briefing du matin par équipe, envoi tracé, réponses aux questions de vérification |
| `GET/POST …/near-misses`, `PATCH /api/near-misses/{id}` | Registre des presque-accidents |
| `GET …/alerts`, `POST /api/alerts/{id}/read`, `POST …/alerts/read-all` | Alertes (points, caméra, presque-accidents, météo) |
| `GET …/weather`, `GET/POST …/devices` | Météo, appareils |
| `POST …/vision/ppe`, `GET …/constats` | Personnes, casques, gilets et temps de calcul (image effacée), historique des comptages |
| `GET …/report`, `GET …/report.pdf` | Indicateurs d'impact, journal d'audit, rapport PDF |

## Variables d'environnement

| Variable | Effet |
|---|---|
| `SAFEAI_DB` | Chemin de la base SQLite (défaut `data/safeai.db`, `:memory:` pour les tests) |
| `SAFEAI_WEATHER_FIXTURE=1` | Météo d'exemple au lieu d'Open-Meteo : démo et tests 100 % hors ligne |
| `SAFEAI_LLM_URL`, `SAFEAI_LLM_MODEL` | Serveur Ollama local et modèle de langue pour reformuler le briefing (option) |
| `SAFEAI_PPE_REPO`, `SAFEAI_PPE_FILE` | Autre modèle de vision (dépôt Hugging Face, fichier .pt) |
