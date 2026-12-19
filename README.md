<p align="center"><img src="assets/logo.png" alt="SafeAI" width="260"></p>

# SafeAI — Jumeau numérique et prévention des chantiers

> SafeAI analyse votre chantier, identifie ses risques et vous donne le **plan de prévention en quelques minutes**, en commençant par **les mesures les plus urgentes et les moins coûteuses**.

Projet du **Hackathon AI for Impact (Lenovo × Enactus Morocco)**, décembre 2026.

![Tests](https://github.com/Salma1799/SafeAI/actions/workflows/tests.yml/badge.svg)

![Jumeau numérique](images/jumeau.png)

---

### ⚠️ Le problème

- Au Maroc, près de **2 000 décès par an** sont liés aux accidents du travail (BIT, cité par le CESE).
- Seules **13 000 des 50 000 entreprises du BTP** déclarent leurs accidents (CETEMCO, projet Salama II).
- Chaque chantier est différent, mais le plan de sécurité reste le même : **trop de mesures**, et personne ne sait **par laquelle commencer**.

### 🌟 La solution

| | Ce que fait SafeAI |
|---|---|
| **Voir** | Les caméras, le drone et le téléphone du chef suivent des **points de contrôle** (trémies, rives de dalle, échafaudages, grue, fouilles…). L'IA repère les personnes sans casque. |
| **Prédire** | Un modèle entraîné sur des chantiers passés estime le **risque de chaque zone** selon la météo du jour, les engins et l'organisation. |
| **Agir** | Les mesures sont classées **criticité × coût** : *À faire aujourd'hui*, *À planifier vite*, *Routine*, *À évaluer*. Plan PDF à signer, briefing du matin lu à voix haute ou partagé sur WhatsApp. |

---

## 🖥️ L'application

| Tableau de bord | Alertes à traiter (cloche, voix) |
|---|---|
| ![Tableau de bord](images/tableau_de_bord.png) | ![Alertes](images/alertes_cloche.png) |

| Plan interactif | Plan de prévention |
|---|---|
| ![Plan interactif](images/plan_interactif.png) | ![Plan de prévention](images/prevention.png) |

| Fiche d'un point | Météo & vent |
|---|---|
| ![Fiche du point](images/fiche_point.png) | ![Météo](images/meteo.png) |

| Jumeau d'un chantier de fouilles | Connexion |
|---|---|
| ![Fouilles](images/jumeau_fouille.png) | ![Connexion](images/connexion.png) |

### Pages

| Groupe | Page | Ce qu'on y fait |
|---|---|---|
| | **Tableau de bord** | « Bonjour », points sécurisés, dangers, mesures du jour à cocher, météo, risque par zone, alertes urgentes |
| | **Jumeau numérique** | Le chantier en 3D : bâtiment, grue, échafaudages, trémies, garde-corps, engins, drone ; une épingle par point, filtres par état, vue 3D ou de dessus |
| | **Plan interactif** | Vue de dessus avec zones, rayon de la grue, appareils ; recherche par n° de point et filtres |
| Surveillance | **Alertes** | Toutes les alertes, filtres, « tout marquer comme lu », lecture à voix haute |
| Surveillance | **Analyse IA caméras** | Détection des casques (YOLOv8) sur une photo ; une tête nue rend la mesure EPI urgente |
| Surveillance | **Météo & vent** | Prévision Open-Meteo, rafales heure par heure avec le seuil d'arrêt de la grue, 7 jours |
| Gestion | **Plan de prévention** | Les 4 cases urgence × coût, matrice, suivi, PDF, WhatsApp, briefing |
| Gestion | **Caméras & appareils** | Statut en ligne, ajout d'un appareil avec une clé affichée une seule fois |
| Gestion | **Tous les chantiers** | Ce que le modèle apprend : chantiers prioritaires, facteurs de risque, qualité (AUC) |

Le sélecteur en haut change de chantier : **Résidence Al Amal** (R+5, grue) ou **Parking Anfa** (fouille de 6 m, engins).

## 🚀 Lancer SafeAI

**GitHub Codespaces (le plus simple)**

1. Bouton vert **Code** → **Codespaces** → **Create codespace on main**.
2. Attendez « Installation terminée », puis dans le terminal :
   ```bash
   bash scripts/start.sh
   ```
3. Ouvrez le port **8000** (fenêtre *Open in Browser*, ou onglet **PORTS** → globe).
4. Connectez-vous avec **demo@safeai.ma** / **safeai-2026**.

**Sur un PC** (Python 3.10+ et Node 20+) : `bash scripts/start.sh`, puis http://localhost:8000.

**Mode développement** (rechargement à chaud) : `bash scripts/dev.sh`, puis http://localhost:5173.

**Docker** : `docker build -t safeai . && docker run -p 8000:8000 safeai`.

**Vision** (détection des casques) : `pip install -r requirements-vision.txt`. Le premier lancement télécharge le modèle depuis Hugging Face, ensuite l'analyse tourne en local.

## 🧱 Architecture

| Couche | Technologie | Rôle |
|---|---|---|
| Interface | React 18, TypeScript, Vite, Tailwind, Lucide | Application web, barre latérale, cloche d'alertes, voix |
| Jumeau 3D | three.js, @react-three/fiber, drei | Chantier en 3D construit à partir des données |
| Graphiques | Recharts | Matrice criticité × coût, météo, facteurs |
| API | FastAPI (`api/`) | Chantiers, points, plan, alertes, météo, appareils, PDF, vision |
| Risque par zone | LightGBM, validation **par chantier** (`risk_engine.py`) | Score 0-100 pour chaque zone |
| Priorisation | Règles (`prevention.py`) | Criticité = gravité × probabilité, croisée avec le coût |
| Vision | YOLOv8 (`ppe.py`) | Casques et têtes nues |
| Météo | Open-Meteo (`weather.py`) | Prévision du jour et 7 jours, sans clé |
| Export | ReportLab (`pdf_export.py`) | Plan A4 avec visa HSE |
| Labo expert | Streamlit (`plateforme.py`) | Importer des données réelles et mesurer le modèle |

Détails : [ARCHITECTURE.md](docs/ARCHITECTURE.md) · [IA responsable](docs/RESPONSIBLE_AI.md) · [Tests](docs/TESTING.md)

## 🧭 Comment le plan est classé

- **Criticité = gravité × probabilité** (1 à 16), comme dans un document unique d'évaluation des risques.
- La probabilité augmente avec les conditions du chantier, le **score du modèle** pour la zone, la **météo du jour** et les **casques manquants** vus par la caméra.
- Une mesure est **urgente** si sa criticité est ≥ 12, ou si elle est obligatoire pour un risque très grave.
- Croisement avec le **coût** → *À faire aujourd'hui* · *À planifier vite* · *Routine* · *À évaluer*.

## ⚖️ Limites

- Les chantiers de démonstration et les 60 chantiers du modèle sont **simulés** : ils montrent la méthode, pas une performance réelle.
- Le modèle de casques est public et n'a pas encore été évalué sur des chantiers marocains.
- Les coûts sont des ordres de grandeur ; les mesures « obligatoires » sont à confirmer par un préventeur.
- SafeAI propose, le responsable HSE décide.

## 🗺️ Prochaines étapes

1. **Données** (0-3 mois) : images et incidents de chantiers réels, règles validées par un préventeur.
2. **Pilote** (3-6 mois) : un chantier, en parallèle des procédures existantes.
3. **Déploiement** (6-12 mois) : extension aux entreprises du BTP si le pilote montre un gain.
