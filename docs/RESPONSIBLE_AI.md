# IA responsable : garde-fous, code et preuves

Principe : quand une règle compte, elle est **appliquée par le code** et **vérifiée par un test**.

| Garde-fou | Où dans le code | Prouvé par |
|---|---|---|
| **L'IA propose, le responsable HSE décide** : le plan porte toujours la mention « à valider » et une ligne de visa | `pdf_export.plan_pdf`, `safeai_ui.mon_chantier` | `test_ppe_pdf.py::test_pdf_genere` |
| **Les mesures obligatoires ne sont jamais écartées pour raison de coût** : une mesure obligatoire pour un risque très grave est toujours urgente | `prevention.build_plan` (`urgent = …`) | `test_prevention.py` |
| **Pas de mesure hors sujet** : une mesure n'est proposée que si elle s'applique au chantier | `Mesure.applicable` dans `prevention.CATALOGUE` | `test_prevention.py::test_mesures_selon_le_chantier` |
| **Une absence de détection ne veut pas dire « sûr »** : message explicite sous chaque analyse d'image | `vision.vision_tab`, `safeai_ui.ppe_section` | revue de code |
| **Images traitées en local** : la détection des casques tourne sur le PC, l'image n'est envoyée à aucun service | `ppe.detect` (inférence locale, seuls les poids sont téléchargés une fois) | revue de code |
| **Cloud désactivé par défaut** pour la détection de garde-corps | `vision.run_model` (`SAFEAI_ALLOW_CLOUD`) | `test_vision.py` |
| **Mesure honnête du modèle** : validation sur des chantiers jamais vus, comparaison avec un modèle simple | `risk_engine.run_analysis`, `make_splits` | onglet 🧪 Modèle |
| **Alerte fuite de données** : une colonne qui « triche » est signalée | `risk_engine.leak_check` | onglet 🧪 Modèle |
| **Aucune donnée personnelle** : pas de nom, pas de visage stocké, pas de suivi individuel | conception (aucun champ personnel dans `Site`) | revue de code |

## Limites honnêtes

- **Données simulées.** Le modèle de risque est entraîné sur 60 chantiers **simulés** (`train_model.py`) : il démontre la méthode, pas une performance réelle. Il doit être réentraîné sur les données des chantiers pilotes.
- **Modèle de casques public.** `keremberke/yolov8n-hard-hat-detection` annonce un mAP@0.5 de 0.836 sur son propre jeu de validation. Il n'a pas été évalué sur des chantiers marocains (lumière, angles, casques locaux).
- **Coûts indicatifs.** Les ordres de grandeur (< 2 000 MAD, 2 000 – 20 000 MAD, > 20 000 MAD) sont des estimations à valider avec un préventeur et les fournisseurs.
- **Catalogue à valider.** Les 23 mesures reprennent des pratiques courantes de prévention BTP ; la mention « obligatoire » doit être confirmée par un préventeur au regard du Code du travail (loi 65-99) et des textes applicables au BTP.
- **Licence.** Ultralytics YOLO est sous AGPL-3.0 : un déploiement commercial hébergé demande de vérifier la conformité de licence.
