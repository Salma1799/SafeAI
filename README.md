<p align="center"><img src="assets/logo.png" alt="SafeAI" width="260"></p>

<h3 align="center">Le bon plan de sécurité, pour chaque chantier</h3>

<p align="center">
  <a href="https://github.com/Salma1799/SafeAI/actions/workflows/tests.yml"><img src="https://github.com/Salma1799/SafeAI/actions/workflows/tests.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-1f3d6e" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/React-18-1f3d6e" alt="React 18">
  <img src="https://img.shields.io/badge/hors%20ligne-PC%20IA%20sur%20place-e30613" alt="Hors ligne">
</p>

SafeAI analyse votre chantier, identifie ses risques et vous donne **le plan de prévention en 5 minutes**, en commençant par **les mesures urgentes et peu coûteuses**, **expliqué aux ouvriers en Darija**. L'IA propose, le responsable HSE décide.

Projet du **Hackathon AI for Impact (Lenovo × Enactus Morocco)**, décembre 2026.

![Tableau de bord du chef de chantier](images/tableau_de_bord.png)

---

## Le problème

- Au Maroc, près de **2 000 personnes meurent chaque année** d'un accident du travail (BIT, cité par le CESE). Le BTP est l'un des secteurs les plus touchés.
- Seules **13 000 des 50 000 entreprises du BTP** déclarent leurs accidents.
- Chaque chantier est différent, mais personne ne sait **quelles mesures appliquer, ni par laquelle commencer**. Le chef de chantier ne peut pas tout voir, et les consignes en français ne sont pas comprises par tous.

## La solution : Voir · Prédire · Agir

| | Ce que fait SafeAI | Dans le code |
|---|---|---|
| **Voir** | Caméras fixes, drone (en option) et photos du chef repèrent les dangers : casques manquants, trémies ouvertes, passages sous la grue | `safeai/ppe.py` (YOLOv8) · page *Caméras et constats* |
| **Prédire** | Un modèle entraîné sur des chantiers passés estime le risque de chaque zone selon la météo, les engins et l'organisation | `safeai/risk_engine.py` (LightGBM, validation par chantier) |
| **Agir** | Sur le chantier de démo R+5 : **41 mesures au référentiel → 32 possibles → 6 à faire aujourd'hui**, classées selon le risque évité et le coût. Briefing par équipe en Darija | `safeai/prevention.py` · `safeai/darija.py` |

```mermaid
flowchart LR
    subgraph Chantier
        CAM[Caméras · drone · photos du chef]
        FICHE[Fiche du chantier]
        HIST[Presque-accidents · historique]
    end
    subgraph PC["PC IA Lenovo · sur place · hors ligne"]
        VIS["Vision<br/>YOLO : casques"]
        RISK["Classement<br/>Gradient Boosting"]
        RULES["Règles<br/>mesures obligatoires, sans IA"]
        LANG["Langue<br/>Darija + LLM optionnel (RAG)"]
    end
    CAM --> VIS
    FICHE --> RULES
    HIST --> RISK
    VIS --> RULES
    RISK --> RULES
    RULES --> LANG
    RULES --> HSE["Chef / HSE<br/>application web · valide le plan"]
    LANG --> OUV["Ouvriers<br/>briefing en Darija"]
```

## L'application

| Plan de prévention : 41 → 32 → 6 | Briefing du matin en Darija, par équipe |
|---|---|
| ![Plan de prévention](images/prevention.png) | ![Briefing Darija](images/briefing_darija.png) |

| Presque-accidents : du signalement au traitement | Rapports et impact (preuves Salama II) |
|---|---|
| ![Presque-accidents](images/presque_accidents.png) | ![Rapports](images/rapports.png) |

| Fiche chantier : le plan est prêt aussitôt | Caméras et constats : images effacées après analyse |
|---|---|
| ![Fiche chantier](images/fiche_chantier.png) | ![Constats](images/constats.png) |

| Jumeau numérique 3D | Plan interactif |
|---|---|
| ![Jumeau](images/jumeau.png) | ![Plan interactif](images/plan_interactif.png) |

### Pages

| Groupe | Page | Ce qu'on y fait |
|---|---|---|
| Pilotage | **Tableau de bord** | Mesures urgentes du jour, constats à vérifier, zone la plus exposée, briefing envoyé, plan du jour à cocher, caméra, briefing Darija |
| Pilotage | **Fiche chantier** | Décrire un chantier (étages, grue, fouilles, équipes) ou en créer un nouveau : le plan est recalculé en moins d'une seconde |
| Pilotage | **Plan de prévention** | 41 → 32 → 6, les 4 cases urgence × coût, matrice criticité × coût, **validation par le responsable HSE**, PDF à signer |
| Pilotage | **Briefing Darija** | Consignes du jour en lettres latines et arabes, une version par équipe (grutier, coffreurs, électriciens…), écoute, WhatsApp, impression |
| Surveillance | **Caméras et constats** | Détection des casques sur une photo, constats à vérifier, historique des analyses (comptages seulement) |
| Surveillance | **Presque-accidents** | Registre : signalé → en analyse → traité, avec cause et action ; ils montent la probabilité dans le plan |
| Surveillance | **Alertes · Météo** | Cloche d'alertes avec voix, rafales heure par heure et seuil de la grue |
| Chantier | **Jumeau · Plan interactif · Appareils** | Le chantier en 3D et vu de dessus, une épingle par point de contrôle ; caméras, drone, capteurs |
| Gestion | **Rapports** | Protections corrigées, presque-accidents traités, briefings tenus, temps HSE gagné, journal d'audit, rapport PDF |

## Lancer SafeAI

**GitHub Codespaces (le plus simple)** : bouton vert **Code** → **Codespaces** → **Create codespace on main**, puis :

```bash
bash scripts/start.sh
```

Ouvrez le port **8000** (onglet **PORTS** → globe) et connectez-vous avec **demo@safeai.ma** / **safeai-2026**.

| Autre façon | Commande |
|---|---|
| Sur un PC (Python 3.10+, Node 20+) | `bash scripts/start.sh` puis http://localhost:8000 |
| Développement (rechargement à chaud) | `bash scripts/dev.sh` puis http://localhost:5173 |
| Docker | `docker build -t safeai . && docker run -p 8000:8000 -v safeai-data:/app/data safeai` |
| Démo 100 % hors ligne | `SAFEAI_WEATHER_FIXTURE=1 bash scripts/start.sh` |
| Vision (casques) | `pip install -r requirements-vision.txt` (le modèle est téléchargé une fois, puis tout tourne en local) |
| LLM Darija (option) | `ollama serve` avec un modèle Atlas-Chat, puis `SAFEAI_LLM_URL=http://127.0.0.1:11434 SAFEAI_LLM_MODEL=atlas-chat-2b` |
| Documentation de l'API | http://localhost:8000/api/docs |

## Comment le plan est construit

1. **Règles, sans IA** : sur les 41 mesures du référentiel, SafeAI garde celles qui s'appliquent aux travaux du chantier (pas de grue → pas de mesure de levage).
2. **Criticité = gravité × probabilité** (1 à 16). La probabilité monte avec le score du modèle pour la zone, la météo du jour, les presque-accidents et **ce que voient les caméras** (un danger constaté la rend maximale).
3. Une mesure est **urgente** si sa criticité est ≥ 12, ou si elle est **obligatoire pour un risque très grave** : elle n'est jamais écartée pour son coût.
4. Croisement avec le **coût** → *À faire aujourd'hui* · *À planifier vite* · *Routine* · *À évaluer*.
5. Le **plan du jour** garde les 6 premières mesures urgentes, dangers constatés d'abord, plus le briefing en Darija qui transmet le plan aux ouvriers.
6. Le **responsable HSE valide** le plan du jour ; la validation, les mesures faites et les presque-accidents traités vont dans le journal d'audit.

## Vie privée et IA responsable

- **Tout tourne sur le PC du chantier.** Seule la météo (Open-Meteo) demande Internet, et peut être coupée.
- **Les images sont analysées en mémoire puis effacées** : seuls les comptages (« 2 sans casque sur 5 ») sont gardés.
- **L'IA repère des casques, pas des visages.** Pas de nom dans les presque-accidents, pas de sanction individuelle, règles de la CNDP.
- **Le briefing ne dépend jamais du LLM** : phrases relues par défaut, LLM local en option, nourri uniquement par les règles du référentiel.

Détails et preuves dans le code : [IA responsable](docs/RESPONSIBLE_AI.md) · [Architecture](docs/ARCHITECTURE.md) · [Tests](docs/TESTING.md)

## Structure du dépôt

```
api/          FastAPI : routes /api/..., chantiers de démonstration
safeai/       Cœur métier : prévention, Darija, stockage SQLite, modèle de risque, vision, météo, PDF
web/          Interface React + TypeScript + Tailwind + three.js
tests/        Tests pytest (API, plan, Darija, vision, PDF)
labo/         Labo expert Streamlit : importer des données réelles et mesurer le modèle
data/         Base locale (créée au lancement) et jeux d'exemple
docs/         Architecture, IA responsable, tests
```

## Limites honnêtes

- Les chantiers de démonstration et les 60 chantiers du modèle sont **simulés** : ils montrent la méthode, pas une performance réelle.
- Le modèle de casques est public et n'a pas encore été évalué sur des chantiers marocains. Prochaine étape : l'ajuster avec des images de chantiers marocains.
- Les phrases en Darija, les coûts et la mention « obligatoire » sont à valider par un locuteur natif et un préventeur pendant le pilote.
- Le prix (≈ 2 000 MAD / chantier / mois) et le temps HSE gagné sont des **hypothèses**, mesurées pendant le pilote.

## Prochaines étapes

| Étape | Période | Objectif |
|---|---|---|
| 1. Données et premier produit | 0 – 3 mois | Images et incidents de chantiers réels, règles validées par un préventeur, 10 chantiers |
| 2. Pilote | 3 – 6 mois | Un chantier pilote à Casablanca-Settat, mesure des protections corrigées et du temps gagné |
| 3. Déploiement | 6 – 12 mois | 40 chantiers, PC IA Lenovo sur place |

**Nous cherchons** un chantier pilote, un préventeur, et Lenovo pour faire tourner l'IA sur place.

## Références

Projets et ressources publics étudiés pour construire SafeAI :

- [yihong1120/Construction-Hazard-Detection](https://github.com/yihong1120/Construction-Hazard-Detection) : détection de dangers sur chantier (YOLO), alertes multilingues, organisation en services et tests.
- [Ultralytics Construction-PPE](https://docs.ultralytics.com/datasets/detect/construction-ppe) et [keremberke/yolov8n-hard-hat-detection](https://huggingface.co/keremberke/yolov8n-hard-hat-detection) : jeux de données et modèle de casques.
- [MBZUAI-Paris/Atlas-Chat](https://huggingface.co/MBZUAI-Paris/Atlas-Chat-2B) : modèles de langue ouverts pour la Darija, utilisables en local.
- [satnaing/shadcn-admin](https://github.com/satnaing/shadcn-admin) : organisation d'une interface d'administration React + Vite.

## Équipe

**Salma Bouziane Ouaritini** (Ingénierie IA et Data) et l'équipe SafeAI.
