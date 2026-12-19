"""
SafeAI · classement des risques d'un chantier.

Ce que la prédiction rend : une **liste ordonnée des types de risques** (chute, chute d'objet
ou de charge, engin, ensevelissement, électricité, chaleur) avec les **facteurs** qui expliquent
le classement. Jamais une probabilité d'accident affichée comme une certitude.

Deux classements sont calculés côte à côte :
- la **base simple** : la fréquence des accidents par type, tirée des repères publics
  (OPPBTP : près de la moitié des accidents enregistrés sont des chutes de hauteur), filtrée par
  ce que le chantier contient ;
- le **classement ajusté** : la base simple, ajustée par le modèle (score de risque par zone),
  la fiche du chantier, ce que voient les caméras et les presque-accidents récents.

Si les deux classements sont identiques, le modèle n'apporte rien sur ce chantier et on le dit :
c'est le test « enlevez le modèle » du dossier de décision.
"""
from dataclasses import dataclass


@dataclass
class Famille:
    id: str
    nom: str
    base: float  # part indicative des accidents BTP de ce type (repère public, à remplacer par les données pilotes)
    zone: str  # zone du modèle qui ajuste ce risque
    present: object  # le chantier est-il concerné ?
    mesures: tuple  # codes de mesures liées (pour les constats)
    risques: tuple  # libellés de risque des presque-accidents liés


FAMILLES = [
    Famille("hauteur", "Chute de hauteur", 0.45, "gros_oeuvre", lambda s: s.nb_etages >= 1 or s.echafaudages,
            ("H1", "H2", "H3", "H4", "H5", "H6", "H9"), ("Chute de hauteur",)),
    Famille("objet", "Chute d'objet ou de charge", 0.15, "levage_grue",
            lambda s: "levage_grue" in s.phases or s.nb_etages >= 2,
            ("L1", "L2", "L3", "L4", "L5", "L6", "L8", "O1"), ("Chute d'objet", "Charge en mouvement")),
    Famille("engin", "Heurt ou écrasement par un engin", 0.15, "general", lambda s: s.nb_engins >= 1,
            ("E1", "E2", "E3"), ("Engin",)),
    Famille("ensevelissement", "Ensevelissement en fouille", 0.07, "fouilles", lambda s: "fouilles" in s.phases,
            ("F1", "F2", "F3", "F4", "F6"), ("Éboulement",)),
    Famille("electricite", "Électrisation", 0.08, "general", lambda s: s.travaux_electriques,
            ("C2", "C4"), ("Électrique",)),
    Famille("chaleur", "Coup de chaleur", 0.05, "general", lambda s: s.saison_ete or s.temp_max >= 30,
            ("C1",), ("Chaleur",)),
]

NIVEAUX = ["Le plus probable", "Très probable", "Probable", "Moins probable", "Moins probable", "Moins probable"]


def _ajustement(f: Famille, site, zone_scores, constats, presque):
    """Multiplicateur et facteurs lisibles qui l'expliquent."""
    mult, facteurs = 1.0, []
    general = sum(zone_scores.values()) / len(zone_scores) if zone_scores else 50
    par_zone = f.zone in zone_scores
    score = zone_scores.get(f.zone, general)
    ou = "cette zone" if par_zone else "ce chantier"
    if score >= 70:
        mult *= 1.4
        facteurs.append(f"le modèle classe {ou} parmi les plus exposés des chantiers passés ({score:.0f}/100)")
    elif score <= 30:
        mult *= 0.8
        facteurs.append(f"{ou} est peu exposé pour le modèle ({score:.0f}/100)")
    if f.id == "hauteur" and site.nb_etages >= 4:
        mult *= 1.3
        facteurs.append(f"R+{site.nb_etages} : beaucoup de bords de dalle et de trémies")
    if f.id == "objet" and "levage_grue" in site.phases:
        mult *= 1.3
        facteurs.append("une grue lève au-dessus des zones de passage")
    if f.id == "engin" and site.nb_engins >= 3:
        mult *= 1.4
        facteurs.append(f"{site.nb_engins} engins en circulation")
    if f.id == "ensevelissement" and site.profondeur_fouille >= 3:
        mult *= 1.8
        facteurs.append(f"fouille de {site.profondeur_fouille:g} m")
    if f.id == "chaleur" and site.temp_max >= 32:
        mult *= 2.0
        facteurs.append(f"{site.temp_max:.0f} °C prévus aujourd'hui")
    if f.id == "objet" and site.vent_max >= 40:
        mult *= 1.3
        facteurs.append(f"rafales à {site.vent_max:.0f} km/h")
    if site.nb_sous_traitants >= 3 and f.id in ("objet", "engin"):
        mult *= 1.15
        facteurs.append(f"{site.nb_sous_traitants} sous-traitants : travaux superposés")
    vus = [c for c in f.mesures if constats.get(c, 0) >= 2]
    if vus:
        mult *= 1.6
        facteurs.append(f"danger constaté sur le chantier ({len(vus)} point{'s' if len(vus) > 1 else ''})")
    n = sum(1 for p in presque if p.get("categorie") in f.risques and p.get("statut") != "traite")
    if n:
        mult *= 1 + 0.3 * n
        facteurs.append(f"{n} presque-accident{'s' if n > 1 else ''} non traité{'s' if n > 1 else ''}")
    return mult, facteurs


def classer(site, zone_scores=None, constats=None, presque=None) -> dict:
    """Classement des risques du chantier : base simple et classement ajusté, sans probabilité affichée."""
    zone_scores, constats, presque = zone_scores or {}, constats or {}, presque or []
    concernees = [f for f in FAMILLES if f.present(site)]
    base = sorted(concernees, key=lambda f: -f.base)
    ajust = []
    for f in concernees:
        mult, facteurs = _ajustement(f, site, zone_scores, constats, presque)
        ajust.append((f, f.base * mult, facteurs))
    ajust.sort(key=lambda x: -x[1])
    rang_base = {f.id: i + 1 for i, f in enumerate(base)}
    out = []
    for i, (f, _, facteurs) in enumerate(ajust):
        out.append({"id": f.id, "risque": f.nom, "rang": i + 1, "niveau": NIVEAUX[min(i, len(NIVEAUX) - 1)],
                    "rang_base": rang_base[f.id], "facteurs": facteurs or ["fréquence habituelle sur les chantiers"]})
    meme = [r["id"] for r in out] == [f.id for f in base]
    return {
        "classement": out,
        "base_simple": [{"risque": f.nom, "rang": i + 1} for i, f in enumerate(base)],
        "le_modele_change_l_ordre": not meme,
        "verdict": ("Sur ce chantier, le modèle et la fiche changent l'ordre de la base simple : ils apportent une information."
                    if not meme else
                    "Sur ce chantier, le classement est le même que la base simple : la règle suffit, le modèle n'apporte rien ici."),
        "non_concernes": [f.nom for f in FAMILLES if f not in concernees],
    }
