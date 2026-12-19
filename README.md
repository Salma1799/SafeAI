<p align="center"><img src="assets/logo.png" alt="SafeAI" width="260"></p>

# SafeAI — Le bon plan de sécurité, pour chaque chantier

> Plateforme d'IA qui analyse un chantier, identifie ses risques et donne le **plan de prévention en quelques minutes**, en commençant par **les mesures les plus urgentes et les moins coûteuses**.

Projet réalisé lors du **Hackathon AI for Impact (Lenovo × Enactus Morocco)**, décembre 2026.

![Tests](https://github.com/Salma1799/SafeAI/actions/workflows/tests.yml/badge.svg)

---

### ⚠️ Le problème

- Au Maroc, près de **2 000 décès par an** sont liés aux accidents du travail (BIT, cité par le CESE).
- Seules **13 000 des 50 000 entreprises du BTP** déclarent leurs accidents (CETEMCO, projet Salama II).
- Chaque chantier est différent, mais le plan de sécurité reste le même. Il y a **trop de mesures possibles** et personne ne sait **par laquelle commencer**, ni lesquelles coûtent le moins pour protéger le plus.

### 🌟 La solution

| Étape | Ce que fait SafeAI | Où |
|---|---|---|
| **Voir** | Repère les casques manquants sur une photo (YOLOv8) et les garde-corps manquants sur un échafaudage | 📷 Vision |
| **Prédire** | Estime le risque de chaque zone (gros œuvre, levage, fouilles) avec un modèle entraîné sur des chantiers passés | 📊 Tableau de bord HSE |
| **Agir** | Classe les mesures par **criticité × coût**, produit le **plan PDF à signer** et le **briefing du matin** à partager | 🏗️ Mon chantier |

---

## 🖥️ Aperçu

La structure reprend celle de **Smart AgriTwin** : connexion en deux parties, barre latérale sombre avec un menu en trois groupes (**Pilotage · Surveillance · Gestion**), page « Bonjour » du jour, alertes filtrables avec cloche et lecture à voix haute, page des appareils avec clé affichée une seule fois, plan du site coloré par niveau de risque.

| Connexion | Aujourd'hui |
|---|---|
| ![Connexion](images/connexion.png) | ![Aujourd'hui](images/aujourdhui.png) |

| Alertes | Appareils |
|---|---|
| ![Alertes](images/alertes.png) | ![Appareils](images/appareils.png) |

| Mon chantier | Tableau de bord HSE |
|---|---|
| ![Mon chantier](images/mon_chantier.png) | ![Tableau de bord](images/dashboard.png) |

### Pages

| Groupe | Page | Ce qu'on y fait |
|---|---|---|
| Pilotage | **Aujourd'hui** | Météo du chantier (Open-Meteo), zone la plus exposée, mesures du jour, plan du site, dernières alertes |
| Pilotage | **Mon chantier** | Fiche du chantier → plan classé urgent et peu coûteux d'abord, matrice, suivi, PDF, briefing WhatsApp |
| Surveillance | **Alertes** | Toutes les alertes (EPI, météo, mesures du jour, chantiers), filtres, cloche 🔔 et lecture à voix haute |
| Surveillance | **Caméras** | Casques (YOLOv8) et garde-corps d'échafaudage (Roboflow) |
| Surveillance | **Appareils** | Caméras, drone, téléphones : statut en ligne, ajout avec clé à usage unique |
| Surveillance | **Tableau de bord HSE** | Chantiers prioritaires, risque par zone, facteurs de risque |
| Gestion | **Modèle (expert)** | Import de données, mesure honnête du modèle, nouveaux chantiers |
| Gestion | **À propos** | Le problème, les chiffres sourcés, comment SafeAI aide |

## 🧱 Stack

![Python](https://img.shields.io/badge/Python_3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-3F4F75?style=for-the-badge&logo=plotly&logoColor=white)
![LightGBM](https://img.shields.io/badge/LightGBM-02569B?style=for-the-badge)
![YOLOv8](https://img.shields.io/badge/YOLOv8-111F68?style=for-the-badge)
![Hugging Face](https://img.shields.io/badge/Hugging_Face-FFD21E?style=for-the-badge&logo=huggingface&logoColor=black)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)

| Composant | Technologie | Rôle |
|---|---|---|
| Interface | Streamlit + Plotly | Fiche chantier, matrice, tableau de bord |
| Risque par zone | LightGBM, validation **par chantier** | Score 0-100 pour chaque zone |
| Priorisation | Règles (`prevention.py`) | Criticité = gravité × probabilité, croisée avec le coût |
| Vision casques | YOLOv8 (`keremberke/yolov8n-hard-hat-detection`) | Taux de port du casque sur une photo |
| Vision garde-corps | Roboflow Inference (local) | Garde-corps manquant sur échafaudage mobile |
| Export | ReportLab | Plan de prévention A4 avec visa HSE |
| Exécution | PC sur place, hors ligne · Docker · Codespaces | Aucune image envoyée au cloud |

Détails : [ARCHITECTURE.md](docs/ARCHITECTURE.md) · [IA responsable](docs/RESPONSIBLE_AI.md) · [Tests](docs/TESTING.md)

## 🚀 Lancer SafeAI

**Le plus simple : GitHub Codespaces.**
1. Bouton vert **Code** → onglet **Codespaces** → **Create codespace on main**.
2. Attendez « Installation terminée » dans le terminal : l'appli démarre toute seule (sinon : `bash scripts/start.sh`).
3. Ouvrez le port **8501** (fenêtre *Open in Browser*, ou onglet **PORTS** → globe).
4. Connectez-vous avec **demo@safeai.ma** / **safeai-2026**.

**En local** (Python 3.10 ou plus) :

```
pip install -r requirements.txt
python -m streamlit run plateforme.py
```

**Vision** (casques et garde-corps) : `pip install -r requirements-vision.txt`. Le premier lancement télécharge le modèle de casques depuis Hugging Face, ensuite tout tourne en local.

**Docker** :

```
docker build -t safeai .
docker run -p 8501:8501 safeai
```

## 🧭 Comment le plan est classé

- **Criticité = gravité × probabilité** (1 à 16), comme dans un document unique d'évaluation des risques.
- La probabilité augmente avec les conditions du chantier (étages, vent, chaleur, engins…), avec le **score du modèle** pour la zone et avec les **casques manquants** vus par la caméra.
- Une mesure est **urgente** si sa criticité est ≥ 12, ou si elle est obligatoire pour un risque très grave.
- Croisement avec le **coût** → *À faire aujourd'hui* · *À planifier vite* · *Routine* · *À évaluer*.
- Les 23 mesures et leurs coûts indicatifs sont dans `prevention.py`. Le plan doit être validé par le responsable HSE.

## 📂 Structure

| Fichier | Rôle |
|---|---|
| `plateforme.py` | Point d'entrée : connexion et menu en trois groupes |
| `site_pages.py` | Connexion, appareils, plan du chantier, cloche et voix |
| `weather.py` | Météo du jour (Open-Meteo) et alertes météo |
| `expert.py` | Espace expert (données, mesure du modèle) |
| `scripts/start.sh` | Lancement en une commande |
| `safeai_ui.py` | Écrans métier, charte graphique, graphiques |
| `prevention.py` | Catalogue des mesures, priorisation urgence × coût, briefing |
| `risk_engine.py` | Préparation des données, LightGBM, validation par chantier |
| `train_model.py` | Jeu de 60 chantiers **simulés** |
| `ppe.py` | Détection casque / tête nue (YOLOv8) |
| `vision.py` | Détection de garde-corps manquant (Roboflow) |
| `pdf_export.py` | Plan de prévention en PDF |
| `assets/` | Logo, photo de démonstration |
| `docs/` | Architecture, IA responsable, tests |

## 🧪 Onglet Modèle (expert) : importer vos données

- 1 ligne = 1 observation (chantier, zone, créneau ou journée), une colonne qui identifie le chantier, une colonne incident (0/1).
- Les autres colonnes sont des variables explicatives (météo, engins, heures, effectif, sous-traitants, non-conformités, presque-accidents, zone…).
- Idéal : au moins 15 chantiers et 100 incidents, avec uniquement des informations connues **avant** l'incident.
- SafeAI mesure honnêtement la qualité : AUC, Brier, calibration, comparaison avec une régression logistique, courbe d'apprentissage.

## ⚖️ Limites

- Les données d'exemple sont **simulées** : elles démontrent la méthode, pas une performance réelle.
- Le modèle de casques est public et n'a pas encore été évalué sur des chantiers marocains.
- Les coûts sont des ordres de grandeur, les mesures « obligatoires » sont à confirmer par un préventeur.
- SafeAI propose, le responsable HSE décide.

## 🗺️ Prochaines étapes

1. **Données** (0-3 mois) : images et incidents de chantiers réels, règles validées par un préventeur.
2. **Pilote** (3-6 mois) : un chantier, en parallèle des procédures existantes.
3. **Déploiement** (6-12 mois) : extension aux entreprises du BTP si le pilote montre un gain.
