# SafeAI

**Plateforme d'analyse et de prévention des risques chantier.**

SafeAI analyse les données de plusieurs chantiers pour estimer où et quand le risque d'incident augmente, mesure honnêtement la qualité de ces prévisions, et propose des actions de prévention.

Projet réalisé lors du Hackathon AI for Impact (Lenovo × Enactus Morocco), UIC, décembre 2026.

## Fonctionnalités

1. **Import de données** : CSV ou Excel. Détection automatique des variables, des identifiants et du texte libre. Alertes sur le manque de données et sur les fuites de données.
2. **Mesure des prévisions** : validation croisée **par chantier** (le modèle est testé sur des chantiers jamais vus), AUC, Brier, calibration, comparaison avec une régression logistique, courbe d'apprentissage.
3. **Chantiers et prévention** : classement des chantiers par risque, facteurs de risque par chantier, actions de prévention associées.
4. **Nouveaux chantiers** : scoring de nouveaux fichiers, mesure sur des chantiers jamais vus, ajout au dataset pour améliorer le modèle.
5. **Méthode et limites** : transparence sur ce que fait (et ne fait pas) le modèle.

## Installation

Python 3.9 ou plus est nécessaire.

```
pip install -r requirements.txt
streamlit run plateforme.py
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
