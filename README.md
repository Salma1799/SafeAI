# SafeAI

**Plateforme d'analyse et de prévention des risques chantier.**

SafeAI analyse les données de plusieurs chantiers pour estimer où et quand le risque d'incident augmente, mesure honnêtement la qualité de ces prévisions, et propose des actions de prévention.

Projet réalisé lors du Hackathon AI for Impact (Lenovo × Enactus Morocco), UIC, décembre 2026.

## Fonctionnalités

| Onglet | Pour qui | Ce qu'il fait |
|---|---|---|
| 🏠 **Accueil** | Tout le monde | Présente SafeAI : voir, prédire, agir. |
| 🏗️ **Mon chantier** | Chef de chantier | Fiche du chantier → score de risque par zone, **plan de prévention classé urgent et peu coûteux d'abord**, briefing du matin prêt à lire, exports CSV et TXT. |
| 📊 **Tableau de bord HSE** | Responsable HSE | Chantiers prioritaires, risque par zone, facteurs qui font monter le risque. |
| 📷 **Vision** | Chef de chantier | Détection expérimentale sur image (absence possible de garde-corps sur échafaudage mobile). |
| 🧪 **Modèle (expert)** | Équipe technique | Import de données, validation croisée **par chantier**, AUC, Brier, calibration, courbe d'apprentissage, test sur de nouveaux chantiers. |

### Comment le plan de prévention est classé

- **Criticité = gravité × probabilité** (1 à 16), comme dans un document unique d'évaluation des risques.
- La probabilité augmente avec les conditions du chantier (étages, vent, chaleur, engins…) et avec le **score du modèle** pour la zone.
- Une mesure est **urgente** si sa criticité est ≥ 12, ou si elle est obligatoire pour un risque très grave.
- Croisement avec le **coût** : *À faire aujourd'hui* (urgent, peu coûteux), *À planifier vite*, *Routine*, *À évaluer*.
- Le catalogue des mesures est dans `prevention.py`. Les coûts sont des ordres de grandeur indicatifs ; le plan doit être validé par le responsable HSE.

## Installation

Python 3.9 ou plus est nécessaire.

```
pip install -r requirements.txt
python -m streamlit run plateforme.py
```

L'application s'ouvre sur `http://localhost:8501`.

## Essayer rapidement

- Clique sur **« Utiliser le jeu d'exemple »** dans l'onglet 1, ou importe `donnees_exemple.csv`.
- Pour tester l'onglet 4, importe `nouveaux_chantiers_exemple.csv`.

## Format du dataset

- 1 ligne = 1 observation (chantier, zone, créneau ou journée).
- Une colonne qui identifie le chantier.
- Une colonne incident (0/1, oui/non, ou un nombre avec un seuil).
- Les autres colonnes sont des variables explicatives (météo, engins, heures, effectif, sous-traitants, non-conformités, quasi-accidents, zone...). Une colonne date est facultative.
- Idéal : au moins 15 chantiers et 100 incidents.
- N'inclure que des informations connues **avant** l'incident.

## Structure

| Fichier | Rôle |
|---|---|
| `plateforme.py` | Interface web (Streamlit) |
| `safeai_ui.py` | Écrans métier (accueil, mon chantier, tableau de bord) et charte graphique |
| `prevention.py` | Catalogue des mesures et priorisation urgence × coût |
| `risk_engine.py` | Moteur d'analyse (préparation, validation, facteurs, conseils) |
| `train_model.py` | Génère le jeu de données simulé et entraîne un modèle de référence |
| `donnees_exemple.csv` | Jeu de données simulé |
| `nouveaux_chantiers_exemple.csv` | Nouveaux chantiers simulés pour tester l'onglet 4 |

## Limites

- Les données fournies en exemple sont **simulées** : elles démontrent la méthode, pas une performance réelle.
- Un modèle statistique repère des associations, il n'établit pas de causalité.
- Les conseils de prévention sont génériques : ils ne remplacent ni le responsable HSE ni la réglementation.
- Les données de personnes (localisation, identité) exigent consentement et cadre de confidentialité.

## Prochaines étapes

- Chantier pilote avec de vraies données.
- Ajout de nouvelles variables et d'un suivi dans le temps.
- Évolution possible vers la vision par ordinateur (comptage de personnes et d'engins).

## Onglet Vision (nouveau)

Voir **START HERE.txt**. Il utilise le détecteur expérimental Roboflow
`mobilescaffoldingcheck/6`, séparé du modèle statistique et des données
CSV. Photo publique, photo utilisateur, ou image à un instant choisi
d'une vidéo. Il ne reconnaît pas toutes les situations et ne remplace
pas une vérification en chantier.

Le connecteur appelle par défaut `http://127.0.0.1:9001`. Ni serveur,
ni modèle, ni clé ne sont distribués ici. Le téléchargement initial du
modèle peut exiger un accès Roboflow. L'option Cloud ne s'affiche que si
l'administrateur définit `SAFEAI_ALLOW_CLOUD=1`, et nécessite ensuite
une clé côté serveur et un accord explicite dans l'interface. Roboflow
facture l'inférence Cloud par crédits : ne l'activez pas si l'absence de
frais n'est pas confirmée. Une image est envoyée par clic ; aucun
résultat n'est simulé si le service échoue.

L'image d'exemple provient de la page du modèle MobileScaffoldingCheck de
CombinedMobileScaffolding, qui affiche CC BY 4.0 pour son dataset. Ce
n'est pas un test indépendant. Les tests de l'application ne constituent
pas une évaluation du détecteur en conditions réelles.
