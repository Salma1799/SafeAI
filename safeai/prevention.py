"""
SafeAI · moteur du plan de prévention.

À partir de la fiche d'un chantier, SafeAI :

1. retient, dans un référentiel de mesures BTP, celles qui s'appliquent au chantier
   (« mesures possibles ») ;
2. estime la criticité de chacune : gravité × probabilité, la probabilité tenant compte
   du modèle de risque par zone, de la météo et de ce que voient les caméras ;
3. classe les mesures en quatre cases urgence × coût, puis garde les mesures
   **à faire aujourd'hui** : urgentes et peu coûteuses d'abord.

Les mesures obligatoires ne sont jamais écartées pour raison de coût. Les règles
« obligatoire / applicable » sont écrites dans le code, sans IA : le modèle ne fait
qu'ajuster la probabilité.

Méthode : évaluation des risques professionnels (criticité = gravité × probabilité,
ISO 45001), croisée avec le coût de la mesure. Les mesures, les références et les ordres
de grandeur de coût sont indicatifs : ils doivent être validés par le responsable HSE
ou un préventeur avant application.
"""
from collections.abc import Callable
from dataclasses import dataclass, field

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

# Nombre de mesures gardées dans le plan du jour (voir le pitch : 32 possibles → 6 aujourd'hui).
MESURES_DU_JOUR = 6
# Le briefing du matin fait toujours partie du plan du jour : c'est ce qui transmet le plan aux ouvriers.
TOUJOURS_DU_JOUR = ("G4",)

EQUIPES = {
    "tous": "Tout le monde",
    "coffreurs": "Coffreurs et maçons",
    "ferrailleurs": "Ferrailleurs",
    "levage": "Grutier et élingueurs",
    "engins": "Conducteurs d'engins",
    "electriciens": "Électriciens",
    "echafaudeurs": "Échafaudeurs",
    "terrassiers": "Terrassiers",
}

REF_LOI = "Loi 65-99 (Code du travail), hygiène et sécurité des salariés"
REF_BTP = "Bonne pratique de prévention BTP"
REF_ISO = "ISO 45001 · organisation de la prévention"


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
    saison_ete: bool = False
    nouveaux_ouvriers: int = 0
    type_chantier: str = "immeuble"  # immeuble, villa, route, parking
    temp_max: float = 32.0
    vent_max: float = 25.0
    nb_engins: int = 2
    quasi_accidents_7j: int = 1
    taux_non_conformite: float = 10.0  # en %
    casques_manquants: int = 0  # vus par la caméra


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
    equipes: tuple = ("tous",)
    reference: str = REF_BTP
    type: str = "organisation"  # collectif, organisation ou epi (pyramide de prévention)
    origine: str = ""  # la caractéristique du chantier qui déclenche la mesure


def _grue(s):
    return "levage_grue" in s.phases


def _fouille(s):
    return "fouilles" in s.phases


M = Mesure
CATALOGUE = [
    # --- Chutes de hauteur
    M("H1", "Chute de hauteur", "Couvrir et signaler toutes les trémies (planches fixées, panneau)",
      "gros_oeuvre", 4, 1, True, "Chef de chantier", lambda s: s.tremies, lambda s: s.nb_etages >= 4,
      ("coffreurs", "ferrailleurs", "tous"), REF_LOI),
    M("H2", "Chute de hauteur", "Poser des garde-corps en rive de dalle et en bord d'ouvertures",
      "gros_oeuvre", 4, 2, True, "Chef de chantier", lambda s: s.nb_etages >= 1, lambda s: s.nb_etages >= 4,
      ("coffreurs", "ferrailleurs"), REF_LOI),
    M("H3", "Chute de hauteur", "Vérifier chaque échafaudage avant usage (garde-corps, plinthes, ancrages)",
      "gros_oeuvre", 4, 1, True, "Chef de chantier", lambda s: s.echafaudages, lambda s: s.vent_max >= 40,
      ("echafaudeurs", "coffreurs"), REF_LOI),
    M("H4", "Chute de hauteur", "Harnais et points d'ancrage pour les travaux en bord de vide",
      "gros_oeuvre", 4, 2, False, "Responsable HSE", lambda s: s.nb_etages >= 2, lambda s: s.nb_etages >= 5,
      ("coffreurs", "ferrailleurs", "echafaudeurs")),
    M("H5", "Chute de hauteur", "Installer des filets antichute sous les zones de travail en hauteur",
      "gros_oeuvre", 4, 3, False, "Direction travaux", lambda s: s.nb_etages >= 3,
      equipes=("coffreurs",)),
    M("H6", "Chute de plain-pied et d'échelle", "Échelles attachées, en bon état et dépassant de 1 m",
      "gros_oeuvre", 3, 1, False, "Chef d'équipe", lambda s: s.nb_etages >= 1,
      equipes=("tous",)),
    M("H9", "Chute de hauteur", "Faire réceptionner l'échafaudage et afficher la fiche de réception",
      "gros_oeuvre", 4, 1, True, "Chef de chantier", lambda s: s.echafaudages,
      equipes=("echafaudeurs",), reference=REF_LOI),
    # --- Levage
    M("L1", "Chute de charge", "Baliser la zone sous la charge et interdire le passage",
      "levage_grue", 4, 1, True, "Chef de chantier", _grue, lambda s: s.effectif >= 40,
      ("levage", "tous"), REF_LOI),
    M("L2", "Chute de charge", "Arrêter le levage quand le vent dépasse le seuil de la grue",
      "levage_grue", 4, 1, True, "Grutier / chef de chantier", _grue, lambda s: s.vent_max >= 40,
      ("levage",), REF_LOI),
    M("L3", "Chute de charge", "Désigner un chef de manœuvre formé pour guider le grutier",
      "levage_grue", 3, 1, False, "Chef de chantier", _grue, equipes=("levage",)),
    M("L4", "Chute de charge", "Faire vérifier la grue et les élingues par un organisme agréé",
      "levage_grue", 4, 2, True, "Direction travaux", _grue, equipes=("levage",), reference=REF_LOI),
    M("L5", "Chute de charge", "Contrôler chaque matin élingues, crochets et manilles",
      "levage_grue", 4, 1, True, "Grutier", _grue, equipes=("levage",), reference=REF_LOI),
    M("L6", "Chute de charge", "Anémomètre en état et seuil d'arrêt affiché dans la cabine",
      "levage_grue", 4, 2, False, "Direction travaux", _grue, lambda s: s.vent_max >= 35,
      ("levage",)),
    M("L8", "Chute de charge", "Plan de levage écrit pour les charges lourdes ou inhabituelles",
      "levage_grue", 4, 2, False, "Responsable HSE", _grue, lambda s: s.nb_etages >= 5,
      ("levage",), REF_ISO),
    # --- Chute d'objets et gros œuvre
    M("O1", "Chute d'objets", "Plinthes en étage et matériaux stockés loin des bords",
      "gros_oeuvre", 3, 1, False, "Chef d'équipe", lambda s: s.nb_etages >= 2, lambda s: s.vent_max >= 40,
      ("coffreurs", "ferrailleurs")),
    M("B1", "Écrasement", "Stabiliser banches et étais avant tout décoffrage",
      "gros_oeuvre", 4, 1, False, "Chef d'équipe", lambda s: "gros_oeuvre" in s.phases,
      equipes=("coffreurs",)),
    M("B2", "Coupure et empalement", "Protéger les fers en attente avec des capuchons",
      "gros_oeuvre", 3, 1, False, "Chef d'équipe", lambda s: "gros_oeuvre" in s.phases,
      equipes=("ferrailleurs",)),
    # --- Fouilles
    M("F1", "Ensevelissement", "Blinder ou taluter les fouilles profondes",
      "fouilles", 4, 3, True, "Direction travaux", lambda s: _fouille(s) and s.profondeur_fouille >= 1.3,
      lambda s: s.profondeur_fouille >= 3, ("terrassiers",), REF_LOI),
    M("F2", "Chute en fouille", "Baliser et poser des garde-corps en bord de fouille",
      "fouilles", 3, 1, True, "Chef de chantier", _fouille, equipes=("terrassiers", "tous"), reference=REF_LOI),
    M("F3", "Chute en fouille", "Installer des échelles d'accès et de sortie dans les fouilles",
      "fouilles", 3, 1, False, "Chef de chantier", lambda s: _fouille(s) and s.profondeur_fouille >= 1,
      equipes=("terrassiers",)),
    M("F4", "Ensevelissement", "Stocker les terres et engins à plus de 1 m du bord de fouille",
      "fouilles", 4, 1, False, "Chef de chantier", _fouille, equipes=("terrassiers", "engins")),
    M("F5", "Électrocution et explosion", "Repérer les réseaux enterrés avant de terrasser",
      "fouilles", 4, 1, True, "Direction travaux", _fouille, equipes=("terrassiers", "engins"), reference=REF_LOI),
    M("F6", "Ensevelissement", "Contrôler les parois et pomper l'eau après chaque pluie",
      "fouilles", 4, 1, False, "Chef de chantier", lambda s: _fouille(s) and s.profondeur_fouille >= 1.3,
      equipes=("terrassiers",)),
    # --- Engins
    M("E1", "Heurt par engin", "Plan de circulation séparant engins et piétons",
      "general", 4, 1, False, "Chef de chantier", lambda s: s.nb_engins >= 1, lambda s: s.nb_engins >= 3,
      ("engins", "tous")),
    M("E2", "Heurt par engin", "Signaleur pendant les manœuvres et gilets haute visibilité",
      "general", 3, 1, False, "Chef de chantier", lambda s: s.nb_engins >= 2, equipes=("engins", "tous")),
    M("E3", "Heurt par engin", "Vérifier chaque matin freins, avertisseur de recul et rétroviseurs",
      "general", 4, 1, True, "Conducteur d'engin", lambda s: s.nb_engins >= 1, equipes=("engins",),
      reference=REF_LOI),
    # --- EPI, secours et organisation
    M("G1", "Blessure à la tête et aux pieds", "Contrôler casque, chaussures et gilet à l'entrée (caméra SafeAI)",
      "general", 3, 1, True, "Chef de chantier", lambda s: True,
      lambda s: s.effectif >= 50 or s.casques_manquants > 0, ("tous",), REF_LOI),
    M("G2", "Méconnaissance des risques", "Accueil sécurité et EPI fournis dès le premier jour à chaque nouvel arrivant",
      "general", 2, 1, True, "Responsable HSE", lambda s: True,
      lambda s: s.nb_sous_traitants >= 3 or s.nouveaux_ouvriers > 0,
      ("tous",), REF_LOI),
    M("G3", "Co-activité", "Plan de prévention commun et réunion avec les sous-traitants",
      "general", 3, 1, False, "Responsable HSE", lambda s: s.nb_sous_traitants >= 2,
      lambda s: s.nb_sous_traitants >= 4, ("tous",), REF_ISO),
    M("G4", "Méconnaissance des risques", "Briefing sécurité de 5 minutes chaque matin, avec une question de vérification",
      "general", 2, 1, False, "Chef de chantier", lambda s: True, equipes=("tous",), reference=REF_ISO),
    M("G5", "Répétition des incidents", "Analyser les presque-accidents de la semaine et partager les causes",
      "general", 3, 1, False, "Responsable HSE", lambda s: s.quasi_accidents_7j >= 1,
      lambda s: s.quasi_accidents_7j >= 3, ("tous",), REF_ISO),
    M("G6", "Écarts aux règles", "Audit HSE ciblé et suivi des actions correctives",
      "general", 3, 2, False, "Responsable HSE", lambda s: s.taux_non_conformite >= 15,
      lambda s: s.taux_non_conformite >= 25, ("tous",), REF_ISO),
    M("S1", "Aggravation d'une blessure", "Trousse de secours, secouriste par équipe et numéro d'urgence affiché",
      "general", 3, 1, True, "Responsable HSE", lambda s: True, lambda s: s.effectif >= 50,
      ("tous",), REF_LOI),
    M("S2", "Incendie", "Extincteurs près des armoires électriques et des postes de soudure",
      "general", 3, 1, True, "Chef de chantier", lambda s: s.travaux_electriques,
      equipes=("electriciens", "tous"), reference=REF_LOI),
    M("S3", "Hygiène", "Eau potable, sanitaires et vestiaires en nombre suffisant",
      "general", 2, 2, True, "Direction travaux", lambda s: True, lambda s: s.effectif >= 50,
      ("tous",), REF_LOI),
    M("A2", "Poussières", "Arroser et porter un masque FFP2 pendant les découpes",
      "general", 2, 1, False, "Chef d'équipe", lambda s: "gros_oeuvre" in s.phases or _fouille(s),
      equipes=("coffreurs", "terrassiers")),
    # --- Environnement et énergie
    M("C1", "Coup de chaleur", "Eau, ombre et pauses ; travaux lourds tôt le matin",
      "general", 3, 1, False, "Chef de chantier", lambda s: s.saison_ete or s.temp_max >= 30,
      lambda s: s.temp_max >= 32, ("tous",), REF_LOI),
    M("C2", "Électrisation", "Armoire de chantier avec différentiel et câbles protégés",
      "general", 4, 2, True, "Électricien habilité", lambda s: s.travaux_electriques,
      equipes=("electriciens",), reference=REF_LOI),
    M("C4", "Électrisation", "Tout raccordement fait uniquement par un électricien habilité",
      "general", 4, 1, True, "Électricien habilité", lambda s: s.travaux_electriques,
      equipes=("electriciens", "tous"), reference=REF_LOI),
    M("C3", "Chute et heurt de nuit", "Éclairer les zones de travail et de circulation",
      "general", 3, 2, False, "Chef de chantier", lambda s: s.travail_nuit, equipes=("tous",)),
    M("N1", "Heurt de nuit", "Gilets classe 3 et lampes frontales pour le travail de nuit",
      "general", 3, 1, True, "Chef de chantier", lambda s: s.travail_nuit, equipes=("tous",), reference=REF_LOI),
]
del M

# Pyramide de prévention : d'abord la protection collective, ensuite l'organisation, en dernier l'EPI.
TYPES = {"collectif": "Protection collective", "organisation": "Organisation", "epi": "Équipement individuel (EPI)"}
_TYPE = {
    "collectif": "H1 H2 H5 H6 L1 L6 O1 B1 B2 F1 F2 F3 E1 S2 S3 C2 C3",
    "epi": "H4 G1 A2 N1",
}
# « Si le chantier a ceci, alors ces mesures » : l'origine affichée à côté de chaque mesure.
_ORIGINE = {
    "Trémies dans les dalles": "H1", "Travail en hauteur (R+1 et plus)": "H2 H4 H5 H6 O1",
    "Échafaudages": "H3 H9", "Une grue": "L1 L2 L3 L4 L5 L6 L8", "Gros œuvre (coffrage, ferraillage)": "B1 B2 A2",
    "Fouilles ou tranchées": "F1 F2 F3 F4 F5 F6", "Des engins": "E1 E2 E3", "Électricité provisoire": "C2 C4 S2",
    "Travail en été ou chaleur": "C1", "Plusieurs sous-traitants": "G3", "Nouveaux ouvriers": "G2",
    "Tous les chantiers": "G1 G4 S1 S3", "Presque-accidents récents": "G5", "Écarts au dernier audit": "G6",
    "Travail de nuit": "C3 N1",
}
for _t, _codes in _TYPE.items():
    for _c in _codes.split():
        next(m for m in CATALOGUE if m.code == _c).type = _t
for _o, _codes in _ORIGINE.items():
    for _c in _codes.split():
        next(m for m in CATALOGUE if m.code == _c).origine = _o
TYPE_ORDRE = {"collectif": 0, "organisation": 1, "epi": 2}
CODES = {m.code: m for m in CATALOGUE}
assert len(CODES) == len(CATALOGUE), "codes de mesure en double"
assert all(m.origine for m in CATALOGUE), "chaque mesure doit avoir son origine"


def applicables(site: Site) -> list[Mesure]:
    """Les mesures possibles sur ce chantier (règles écrites, sans IA)."""
    return [m for m in CATALOGUE if m.applicable(site)]


def build_plan(site: Site, zone_scores: dict | None = None, constats: dict | None = None) -> pd.DataFrame:
    """Plan de prévention classé : urgent et peu coûteux d'abord.

    zone_scores : score de risque 0-100 prédit par le modèle pour chaque zone
    (gros_oeuvre, levage_grue, fouilles). Un score élevé augmente la probabilité.
    constats : {code de mesure: 2 si un danger est constaté sur le chantier, 1 si un point
    est à surveiller}. Un danger vu par une caméra ou le chef rend la probabilité maximale et
    passe la mesure en tête de sa case.
    """
    zone_scores = zone_scores or {}
    constats = constats or {}
    top = max(zone_scores.values(), default=0)
    rows = []
    for m in applicables(site):
        proba = 2
        if m.aggravant(site):
            proba += 1
        if m.code == "G1" and site.casques_manquants > 0:
            proba += 1
        if zone_scores.get(m.zone, 0) >= 70 or (m.zone == "general" and top >= 85):
            proba += 1
        vu = int(constats.get(m.code, 0))
        if vu >= 2:
            proba = 4
        elif vu == 1:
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
            "Probabilité": proba,
            "Coût": COUTS[m.cout],
            "Ordre de grandeur": COUTS_MAD[m.cout],
            "Obligatoire": "Oui" if m.obligatoire else "",
            "Responsable": m.responsable,
            "Zone": m.zone,
            "Code": m.code,
            "Équipes": ",".join(m.equipes),
            "Référence": m.reference,
            "Type": TYPES[m.type],
            "Origine": m.origine,
            "_type": TYPE_ORDRE[m.type],
            "Constat": {2: "Danger constaté", 1: "À surveiller"}.get(vu, ""),
            "_q": quadrant,
            "_vu": vu,
            "_cout": m.cout,
        })
    plan = pd.DataFrame(rows)
    if plan.empty:
        return plan
    plan = plan.sort_values(["_q", "_vu", "Criticité", "_type", "_cout"], ascending=[True, False, False, True, True]).reset_index(drop=True)
    plan.index = plan.index + 1
    return plan


def plan_du_jour(plan: pd.DataFrame, n: int = MESURES_DU_JOUR) -> list[str]:
    """Codes des mesures à faire aujourd'hui.

    D'abord les mesures urgentes et peu coûteuses (case 1, dans l'ordre du plan : dangers
    constatés, puis criticité) ;
    s'il en manque, les urgentes plus coûteuses. Le briefing du matin est toujours gardé :
    c'est lui qui transmet le plan aux ouvriers.
    """
    if plan.empty:
        return []
    urgentes = plan[plan["_q"].isin([0, 1])]["Code"].tolist()
    toujours = [c for c in TOUJOURS_DU_JOUR if c in set(plan["Code"])]
    choix = [c for c in urgentes if c not in toujours][: max(0, n - len(toujours))]
    return choix + toujours


def briefing(site: Site, plan: pd.DataFrame, n: int = MESURES_DU_JOUR) -> str:
    """Texte court du briefing du matin, en français (la version orale par équipe est dans safeai.briefing)."""
    codes = plan_du_jour(plan, n)
    today = plan.set_index("Code").loc[codes] if codes else plan.head(0)
    lignes = [f"Briefing sécurité — {site.nom}", "", "Aujourd'hui, on fait d'abord :"]
    lignes += [f"{i}. {m}" for i, m in enumerate(today["Mesure"], 1)]
    if site.temp_max >= 32:
        lignes += ["", f"Chaleur prévue ({site.temp_max:.0f} °C) : buvez de l'eau chaque heure."]
    if "levage_grue" in site.phases:
        lignes += ["Ne passez jamais sous une charge de la grue."]
    lignes += ["Casque, chaussures et gilet obligatoires en permanence."]
    return "\n".join(lignes)
