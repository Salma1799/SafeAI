"""
SafeAI : moteur de plan de prévention.

À partir de la fiche d'un chantier, SafeAI sélectionne les mesures de sécurité
pertinentes, estime leur criticité (gravité x probabilité) et les classe pour
commencer par les plus urgentes et les moins coûteuses.

Méthode de priorisation inspirée des pratiques d'évaluation des risques
professionnels (document unique, ISO 45001) : criticité = gravité x probabilité,
croisée avec le coût de la mesure.

Les mesures et ordres de grandeur de coûts sont indicatifs : ils doivent être
validés par le responsable HSE ou un préventeur avant application.
"""
from dataclasses import dataclass, field
from typing import Callable

import pandas as pd

COUTS = {1: "Faible", 2: "Moyen", 3: "Élevé"}
COUTS_MAD = {1: "< 2 000 MAD", 2: "2 000 – 20 000 MAD", 3: "> 20 000 MAD"}
GRAVITES = {1: "Faible", 2: "Moyenne", 3: "Grave", 4: "Très grave"}

QUADRANTS = [
    ("À faire aujourd'hui", "Urgent et peu coûteux"),
    ("À planifier vite", "Urgent mais plus coûteux"),
    ("Routine", "Moins urgent, peu coûteux"),
    ("À évaluer", "Moins urgent et coûteux"),
]


@dataclass
class Site:
    nom: str = "Mon chantier"
    region: str = "casablanca"
    nb_etages: int = 4
    effectif: int = 40
    nb_sous_traitants: int = 3
    phases: tuple = ("gros_oeuvre", "levage_grue")
    echafaudages: bool = True
    tremies: bool = True
    profondeur_fouille: float = 0.0
    travaux_electriques: bool = True
    travail_nuit: bool = False
    temp_max: float = 32.0
    vent_max: float = 25.0
    nb_engins: int = 2
    quasi_accidents_7j: int = 1
    taux_non_conformite: float = 10.0  # en %
    casques_manquants: int = 0  # détectés par la caméra (onglet Vision)


@dataclass
class Mesure:
    code: str
    risque: str
    mesure: str
    zone: str  # gros_oeuvre, levage_grue, fouilles ou general
    gravite: int
    cout: int
    obligatoire: bool
    responsable: str
    applicable: Callable[[Site], bool]
    aggravant: Callable[[Site], bool] = field(default=lambda s: False)


CATALOGUE = [
    # --- Chutes de hauteur
    Mesure("H1", "Chute de hauteur", "Couvrir et signaler toutes les trémies (planches fixées, panneau)",
           "gros_oeuvre", 4, 1, True, "Chef de chantier",
           lambda s: s.tremies, lambda s: s.nb_etages >= 4),
    Mesure("H2", "Chute de hauteur", "Poser des garde-corps en rive de dalle et en bord d'ouvertures",
           "gros_oeuvre", 4, 2, True, "Chef de chantier",
           lambda s: s.nb_etages >= 1, lambda s: s.nb_etages >= 4),
    Mesure("H3", "Chute de hauteur", "Vérifier chaque échafaudage avant usage (garde-corps, plinthes, ancrages)",
           "gros_oeuvre", 4, 1, True, "Chef de chantier",
           lambda s: s.echafaudages, lambda s: s.vent_max >= 40),
    Mesure("H4", "Chute de hauteur", "Harnais et points d'ancrage pour les travaux en bord de vide",
           "gros_oeuvre", 4, 2, False, "Responsable HSE",
           lambda s: s.nb_etages >= 2, lambda s: s.nb_etages >= 5),
    Mesure("H5", "Chute de hauteur", "Installer des filets antichute sous les zones de travail en hauteur",
           "gros_oeuvre", 4, 3, False, "Direction travaux",
           lambda s: s.nb_etages >= 3),
    # --- Levage
    Mesure("L1", "Chute de charge", "Baliser la zone sous la charge et interdire le passage",
           "levage_grue", 4, 1, True, "Chef de chantier",
           lambda s: "levage_grue" in s.phases, lambda s: s.effectif >= 50),
    Mesure("L2", "Chute de charge", "Arrêter le levage quand le vent dépasse le seuil de la grue",
           "levage_grue", 4, 1, True, "Grutier / chef de chantier",
           lambda s: "levage_grue" in s.phases, lambda s: s.vent_max >= 40),
    Mesure("L3", "Chute de charge", "Désigner un chef de manœuvre formé pour guider le grutier",
           "levage_grue", 3, 1, False, "Chef de chantier",
           lambda s: "levage_grue" in s.phases),
    Mesure("L4", "Chute de charge", "Faire vérifier la grue et les élingues par un organisme agréé",
           "levage_grue", 4, 2, True, "Direction travaux",
           lambda s: "levage_grue" in s.phases),
    # --- Fouilles
    Mesure("F1", "Ensevelissement", "Blinder ou taluter les fouilles profondes",
           "fouilles", 4, 3, True, "Direction travaux",
           lambda s: "fouilles" in s.phases and s.profondeur_fouille >= 1.3,
           lambda s: s.profondeur_fouille >= 3),
    Mesure("F2", "Chute en fouille", "Baliser et poser des garde-corps en bord de fouille",
           "fouilles", 3, 1, True, "Chef de chantier",
           lambda s: "fouilles" in s.phases),
    Mesure("F3", "Chute en fouille", "Installer des échelles d'accès et de sortie dans les fouilles",
           "fouilles", 3, 1, False, "Chef de chantier",
           lambda s: "fouilles" in s.phases and s.profondeur_fouille >= 1),
    # --- Engins
    Mesure("E1", "Heurt par engin", "Plan de circulation séparant engins et piétons",
           "general", 4, 1, False, "Chef de chantier",
           lambda s: s.nb_engins >= 1, lambda s: s.nb_engins >= 3),
    Mesure("E2", "Heurt par engin", "Signaleur pendant les manœuvres et gilets haute visibilité",
           "general", 3, 1, False, "Chef de chantier",
           lambda s: s.nb_engins >= 2),
    # --- EPI et organisation
    Mesure("G1", "Blessure à la tête et aux pieds", "Contrôler casque, chaussures et gilet à l'entrée (caméra SafeAI)",
           "general", 3, 1, True, "Chef de chantier",
           lambda s: True, lambda s: s.effectif >= 50 or s.casques_manquants > 0),
    Mesure("G2", "Méconnaissance des risques", "Accueil sécurité de chaque nouvel arrivant et sous-traitant",
           "general", 2, 1, True, "Responsable HSE",
           lambda s: True, lambda s: s.nb_sous_traitants >= 3),
    Mesure("G3", "Co-activité", "Plan de prévention commun et réunion avec les sous-traitants",
           "general", 3, 1, False, "Responsable HSE",
           lambda s: s.nb_sous_traitants >= 2, lambda s: s.nb_sous_traitants >= 4),
    Mesure("G4", "Méconnaissance des risques", "Causerie sécurité de 5 minutes chaque matin",
           "general", 2, 1, False, "Chef de chantier",
           lambda s: True),
    Mesure("G5", "Répétition des incidents", "Analyser les presque-accidents de la semaine et partager les causes",
           "general", 3, 1, False, "Responsable HSE",
           lambda s: s.quasi_accidents_7j >= 1, lambda s: s.quasi_accidents_7j >= 3),
    Mesure("G6", "Écarts aux règles", "Audit HSE ciblé et suivi des actions correctives",
           "general", 3, 2, False, "Responsable HSE",
           lambda s: s.taux_non_conformite >= 15, lambda s: s.taux_non_conformite >= 25),
    # --- Environnement
    Mesure("C1", "Coup de chaleur", "Eau, ombre et pauses ; travaux lourds tôt le matin",
           "general", 3, 1, False, "Chef de chantier",
           lambda s: s.temp_max >= 32, lambda s: s.temp_max >= 38),
    Mesure("C2", "Électrisation", "Armoire de chantier avec différentiel et câbles protégés",
           "general", 4, 2, True, "Électricien habilité",
           lambda s: s.travaux_electriques),
    Mesure("C3", "Chute et heurt de nuit", "Éclairer les zones de travail et de circulation",
           "general", 3, 2, False, "Chef de chantier",
           lambda s: s.travail_nuit),
]


def build_plan(site: Site, zone_scores: dict | None = None) -> pd.DataFrame:
    """Plan de prévention classé : urgent et peu coûteux d'abord.

    zone_scores : score de risque 0-100 prédit par le modèle pour chaque zone
    (gros_oeuvre, levage_grue, fouilles). Un score élevé augmente la probabilité.
    """
    zone_scores = zone_scores or {}
    rows = []
    for m in CATALOGUE:
        if not m.applicable(site):
            continue
        proba = 2
        if m.aggravant(site):
            proba += 1
        if m.code == "G1" and site.casques_manquants > 0:
            proba += 1
        if zone_scores.get(m.zone, 0) >= 70 or (m.zone == "general" and max(zone_scores.values(), default=0) >= 85):
            proba += 1
        proba = min(proba, 4)
        crit = m.gravite * proba
        urgent = crit >= 12 or (m.obligatoire and m.gravite >= 4)
        quadrant = (0 if m.cout == 1 else 1) if urgent else (2 if m.cout == 1 else 3)
        rows.append({
            "Priorité": QUADRANTS[quadrant][0],
            "Mesure": m.mesure,
            "Risque": m.risque,
            "Criticité": crit,
            "Gravité": GRAVITES[m.gravite],
            "Coût": COUTS[m.cout],
            "Ordre de grandeur": COUTS_MAD[m.cout],
            "Obligatoire": "Oui" if m.obligatoire else "",
            "Responsable": m.responsable,
            "Zone": m.zone,
            "Code": m.code,
            "_q": quadrant,
            "_cout": m.cout,
        })
    plan = pd.DataFrame(rows)
    if plan.empty:
        return plan
    plan = plan.sort_values(["_q", "Criticité", "_cout"], ascending=[True, False, True]).reset_index(drop=True)
    plan.index = plan.index + 1
    return plan


def briefing(site: Site, plan: pd.DataFrame, n: int = 5) -> str:
    """Texte court du briefing du matin, à lire ou à envoyer à l'équipe."""
    today = plan[plan["Priorité"] == QUADRANTS[0][0]].head(n)
    if today.empty:
        today = plan.head(n)
    lignes = [f"Briefing sécurité — {site.nom}", "", "Aujourd'hui, on fait d'abord :"]
    lignes += [f"{i}. {m}" for i, m in enumerate(today["Mesure"], 1)]
    if site.temp_max >= 32:
        lignes += ["", f"Chaleur prévue ({site.temp_max:.0f} °C) : buvez de l'eau chaque heure."]
    if "levage_grue" in site.phases:
        lignes += ["Ne passez jamais sous une charge de la grue."]
    lignes += ["Casque, chaussures et gilet obligatoires en permanence."]
    return "\n".join(lignes)
