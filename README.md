<p align="center"><img src="assets/logo.png" alt="SafeAI" width="260"></p>

<h3 align="center">Le bon plan de sécurité, pour chaque chantier</h3>

<p align="center">
  <a href="https://github.com/Salma1799/SafeAI/actions/workflows/tests.yml"><img src="https://github.com/Salma1799/SafeAI/actions/workflows/tests.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-1f3d6e" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/React-18-1f3d6e" alt="React 18">
  <img src="https://img.shields.io/badge/hors%20ligne-PC%20IA%20sur%20place-e30613" alt="Hors ligne">
</p>

SafeAI analyse votre chantier, identifie ses risques et vous donne **le plan de prévention adapté**, en commençant par **les mesures urgentes et peu coûteuses**, puis l'explique aux ouvriers lors du **briefing du matin**. L'IA propose et alerte ; le chef de chantier décide.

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
| **Voir** | Un vol de drone par jour (en option), des caméras fixes sur les zones critiques et les photos du chef. La vision détecte **personnes, casques et gilets** ; le chef valide chaque constat | `safeai/ppe.py` (YOLOv8, sur le PC) · page *Caméras et constats* |
| **Prédire** | Un modèle entraîné sur des chantiers passés **classe les types de risques** (chute, chute d'objet, engin, ensevelissement, électricité, chaleur) et dit ce qui explique le classement. **Jamais une probabilité d'accident** | `safeai/risques.py` · `safeai/risk_engine.py` · page *Test du modèle* |
| **Agir** | Le **moteur de règles (sans IA)** garde les mesures obligatoires ; le plan est classé (urgent et peu coûteux d'abord ; collectif, puis organisation, puis EPI). Démo R+5 : **41 mesures → 32 possibles → 6 aujourd'hui**. Briefing du matin avec question de vérification | `safeai/prevention.py` · `safeai/briefing.py` |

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
        LANG["Briefing<br/>phrases relues + IA générative optionnelle"]
    end
    CAM --> VIS
    FICHE --> RULES
    HIST --> RISK
    VIS --> RULES
    RISK --> RULES
    RULES --> LANG
    RULES --> HSE["Chef / HSE<br/>application web · valide le plan"]
    LANG --> OUV["Ouvriers<br/>briefing du matin + question de vérification"]
```

## L'application

| Plan de prévention : 41 → 32 → 6, avec l'origine de chaque mesure | Briefing du matin par équipe, avec question de vérification |
|---|---|
| ![Plan de prévention](images/prevention.png) | ![Briefing du matin](images/briefing.png) |

| Test du modèle : chantiers jamais vus, comparé à une base simple | Caméras et constats : le chef valide chaque constat |
|---|---|
| ![Test du modèle](images/test_modele.png) | ![Constats](images/constats.png) |

| Presque-accidents : du signalement au traitement | Rapports et impact (preuves Salama II) |
|---|---|
| ![Presque-accidents](images/presque_accidents.png) | ![Rapports](images/rapports.png) |

| Fiche chantier : le plan est prêt aussitôt | 3D du chantier (scénario simulé) |
|---|---|
| ![Fiche chantier](images/fiche_chantier.png) | ![3D du chantier](images/3d_chantier.png) |

### Pages

| Groupe | Page | Ce qu'on y fait |
|---|---|---|
| Pilotage | **Tableau de bord** | Mesures urgentes du jour, constats à vérifier, zone la plus exposée, briefing fait, plan du jour à cocher, caméra, risques les plus probables |
| Pilotage | **Fiche chantier** | Type, étages, grue, fouilles, engins, électricité, été, sous-traitants, nouveaux ouvriers : le plan est recalculé en moins d'une seconde |
| Pilotage | **Plan de prévention** | 41 → 32 → 6, l'origine de chaque mesure (« parce que : une grue »), collectif / organisation / EPI, **validation par le chef ou le HSE**, PDF à signer |
| Pilotage | **Briefing du matin** | Consignes du jour en mots simples, une version par équipe, une **question de vérification** par consigne, écoute, WhatsApp, impression |
| Surveillance | **Caméras et constats** | Personnes, casques et gilets sur une photo ou **la webcam**, temps d'alerte, **validation de chaque constat** (confirmé, corrigé, fausse détection), checklist du jour, zones non vues |
| Surveillance | **Presque-accidents** | Registre : signalé → en analyse → traité, avec cause et action ; ils montent la probabilité dans le plan |
| Surveillance | **Alertes · Météo** | Cloche d'alertes avec voix, rafales heure par heure et seuil de la grue |
| Chantier | **3D du chantier · Plan interactif · Appareils** | Le chantier en 3D et vu de dessus, une épingle par point de contrôle ; caméras, drone, capteurs |
| Gestion | **Rapports** | Protections corrigées, presque-accidents traités, briefings, constats vérifiés, temps gagné, journal d'audit, rapport PDF |
| Gestion | **Test du modèle** | Modèle contre base simple sur des chantiers jamais vus : risques manqués, fausses alertes par chantier et par semaine, stabilité, verdict « enlevez le modèle » |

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
| Vision (personnes, casques, gilets) | `pip install -r requirements-vision.txt` (les poids sont téléchargés une fois, puis tout tourne en local) |
| Tester le modèle de vision sur vos photos | `python scripts/test_vision.py photo1.jpg dossier_photos/` |
| IA générative pour le briefing (option) | `ollama serve` avec un modèle local, puis `SAFEAI_LLM_URL=http://127.0.0.1:11434 SAFEAI_LLM_MODEL=llama3.2` |
| Documentation de l'API | http://localhost:8000/api/docs |

## Comment le plan est construit

1. **Règles, sans IA** (« si le chantier a ceci, alors ces mesures ») : sur les 41 mesures du référentiel, SafeAI garde celles qui s'appliquent et affiche leur origine (pas de grue → pas de mesure de levage). Une mesure obligatoire ne dépend jamais d'une prédiction.
2. **Criticité = gravité × probabilité** (1 à 16). La probabilité monte avec le score du modèle pour la zone, la météo du jour, les presque-accidents et **ce que voient les caméras** (un danger constaté la rend maximale).
3. Une mesure est **urgente** si sa criticité est ≥ 12, ou si elle est **obligatoire pour un risque très grave** : elle n'est jamais écartée pour son coût.
4. Croisement avec le **coût** → *À faire aujourd'hui* · *À planifier vite* · *Routine* · *À évaluer*.
5. À criticité égale : **protection collective, puis organisation, puis EPI**.
6. Le **plan du jour** garde les 6 premières mesures urgentes, dangers constatés d'abord, plus le briefing du matin qui transmet le plan aux ouvriers.
7. Le **chef de chantier ou le HSE valide** le plan du jour ; la validation, les mesures faites, les constats vérifiés et les presque-accidents traités vont dans le journal d'audit.

## Vie privée et IA responsable

- **Tout tourne sur le PC du chantier.** Seule la météo (Open-Meteo) demande Internet, et peut être coupée. Les polices sont embarquées : l'interface s'affiche sans aucune connexion.
- **Accès protégé.** Toute l'API demande une session ouverte (cookie HttpOnly, 12 h) ; identifiants réglables par `SAFEAI_EMAIL` et `SAFEAI_PASSWORD`.
- **Utilisable sur téléphone.** Le chef de chantier ouvre l'application sur son téléphone, sur le réseau du chantier : menu tiroir, tableaux adaptés.
- **Les images sont analysées en mémoire puis effacées** : seuls les comptages (« 2 sans casque sur 5 ») sont gardés.
- **L'IA repère des casques et des gilets, pas des visages.** Pas de nom dans les presque-accidents ni dans les questions de vérification, pas de sanction individuelle, cadre CNDP.
- **Le détecteur signale, il ne certifie pas** : le chef valide chaque constat, et les fausses détections sont comptées par chantier.
- **Une absence d'alerte n'est pas une autorisation** : les zones non vues par les caméras ou le drone sont affichées.
- **Le briefing ne dépend jamais de l'IA générative** : phrases relues par défaut ; l'IA locale (option) ne reçoit que les mesures validées. Les alertes urgentes ont toujours un texte fixe.
- **Niveau de preuve affiché** : la démo est un *scénario simulé* (chantiers, photos et incidents d'exemple), signalé en haut de chaque page.

Détails et preuves dans le code : [IA responsable](docs/RESPONSIBLE_AI.md) · [Architecture](docs/ARCHITECTURE.md) · [Tests](docs/TESTING.md)

## Structure du dépôt

```
api/          FastAPI : routes /api/..., chantiers de démonstration
safeai/       Cœur métier : règles et plan, classement des risques, test du modèle, briefing, vision, stockage SQLite, météo, PDF
web/          Interface React + TypeScript + Tailwind + three.js
tests/        Tests pytest (API, plan, briefing, vision, PDF)
labo/         Labo expert Streamlit : importer des données réelles et mesurer le modèle
data/         Base locale (créée au lancement) et jeux d'exemple
docs/         Architecture, IA responsable, tests
```

## Limites honnêtes

- Les chantiers de démonstration et les 60 chantiers du modèle sont **simulés** : ils montrent la méthode, pas une performance réelle.
- Le modèle de casques est public et n'a pas encore été évalué sur des chantiers marocains. Prochaine étape : l'ajuster avec des images de chantiers marocains.
- Les consignes, les coûts et la mention « obligatoire » sont à valider par un préventeur pendant le pilote.
- Le modèle de risque est entraîné sur des données simulées ; la stratégie réelle : pré-entraîner sur des rapports d'accidents publics, ajuster avec les chantiers marocains (presque-accidents compris), garder la base simple si le modèle ne fait pas mieux.
- Le prix (≈ 2 000 MAD / chantier / mois) et le temps HSE gagné sont des **hypothèses**, mesurées pendant le pilote.

## Prochaines étapes

| Période | Objectif |
|---|---|
| Mois 1 | Interroger 3 chefs de chantier et 6 ouvriers : comment ils choisissent les mesures, qui vérifie, comment passent les consignes |
| Mois 2 – 3 | Collecter, avec accord, les images et la description de 10 chantiers ; ajuster la détection et les règles |
| Mois 6 | Pilote avec une entreprise du BTP, en parallèle des procédures existantes |
| Mois 12 | 40 chantiers équipés, si le pilote montre un gain mesurable |

**Nous cherchons** un chantier pilote, un préventeur, et Lenovo pour faire tourner l'IA sur place.

## Références

Projets et ressources publics étudiés pour construire SafeAI :

- [yihong1120/Construction-Hazard-Detection](https://github.com/yihong1120/Construction-Hazard-Detection) : détection de dangers sur chantier (YOLO), alertes multilingues, organisation en services et tests.
- [killuminati1/construction-ppe-yolov8](https://huggingface.co/killuminati1/construction-ppe-yolov8) : modèle par défaut (ouvriers, casques, gilets, licence Apache-2.0) ; repli [keremberke/yolov8n-hard-hat-detection](https://huggingface.co/keremberke/yolov8n-hard-hat-detection).
- [Ultralytics Construction-PPE](https://docs.ultralytics.com/datasets/detect/construction-ppe) : jeu de données pour ajuster la détection avec des images de chantiers marocains.
- [satnaing/shadcn-admin](https://github.com/satnaing/shadcn-admin) : organisation d'une interface d'administration React + Vite.

## Équipe

**Salma Bouziane Ouaritini** (Ingénierie IA et Data) et l'équipe SafeAI.
