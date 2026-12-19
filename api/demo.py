"""
Chantiers de démonstration de SafeAI.

Chaque chantier a une fiche (les mêmes champs que prevention.Site), des zones et des
« points de contrôle » : les endroits que les caméras, le drone et le chef de chantier
surveillent (trémies, rives de dalle, échafaudages, grue, fouilles, armoires électriques…).
Les positions sont en mètres dans le repère du chantier : x vers l'est, y vers le nord,
z = hauteur.
"""
from datetime import datetime, timedelta

from safeai.prevention import Site

STATUS = {
    "securise": "Sécurisé",
    "attention": "À surveiller",
    "danger": "Danger",
    "a_verifier": "À vérifier",
}

FLOOR_H = 3.0  # hauteur d'un étage, en mètres


def _ago(minutes):
    return (datetime.now() - timedelta(minutes=minutes)).isoformat(timespec="minutes")


SITES = {
    "al-amal": {
        "id": "al-amal",
        "nom": "Résidence Al Amal",
        "ville": "Casablanca",
        "region": "casablanca",
        "adresse": "Hay Hassani, Casablanca",
        "lat": 33.5650, "lon": -7.6620,
        "description": "Immeuble R+5 de 30 logements · gros œuvre et levage",
        "fiche": Site(nom="Résidence Al Amal", region="casablanca", nb_etages=5, effectif=45, nb_sous_traitants=3,
                      phases=("gros_oeuvre", "levage_grue"), echafaudages=True, tremies=True,
                      travaux_electriques=True, temp_max=34, vent_max=30, nb_engins=2, quasi_accidents_7j=2,
                      taux_non_conformite=12, saison_ete=True, nouveaux_ouvriers=4),
        "building": {"x": 0, "y": 0, "w": 30, "d": 16, "floors": 6, "built": 5},
        "crane": {"x": 38, "y": 8, "h": 32, "jib": 34, "angle": 200},
        "zones": [
            {"id": "gros_oeuvre", "nom": "Bâtiment A · gros œuvre", "rect": [-2, -2, 32, 18]},
            {"id": "levage_grue", "nom": "Aire de la grue", "rect": [32, -4, 46, 20]},
            {"id": "general", "nom": "Accès et stockage", "rect": [-10, 18, 46, 30]},
        ],
        "points": [
            (1, "Trémie de la cage d'ascenseur · R+2", "tremie", "gros_oeuvre", 2, (8, 6), "danger",
             "Trémie non couverte", "La caméra CAM_GRUE voit une ouverture de 1,2 m sans couvercle ni signalisation au R+2.",
             "Fixer des planches jointives et poser un panneau « trémie » avant toute circulation.", "H1", "CAM_GRUE", 14),
            (2, "Trémie de gaine technique · R+3", "tremie", "gros_oeuvre", 3, (21, 9), "securise",
             "Trémie couverte", "Couvercle fixé et peint en jaune.", "Contrôle visuel chaque matin.", "H1", "DRONE_01", 220),
            (3, "Rive de dalle façade est · R+4", "rive", "gros_oeuvre", 4, (30, 8), "danger",
             "Bord de dalle sans garde-corps", "Garde-corps absents sur 8 m de rive, deux ouvriers à moins de 2 m du bord.",
             "Interdire l'accès à la rive et poser des garde-corps avant de reprendre.", "H2", "DRONE_01", 35),
            (4, "Rive de dalle façade nord · R+5", "rive", "gros_oeuvre", 5, (15, 16), "attention",
             "Garde-corps provisoire incomplet", "Une lisse intermédiaire manque sur 3 m.",
             "Compléter la lisse et la plinthe avant le coulage.", "H2", "DRONE_01", 35),
            (5, "Échafaudage façade sud", "echafaudage", "gros_oeuvre", 1, (12, -1), "attention",
             "Plinthe manquante", "Plinthe absente au 2e plancher : risque de chute d'objets sur l'accès.",
             "Poser la plinthe et baliser le pied de l'échafaudage.", "H3", "TEL_CHEF", 90),
            (6, "Échafaudage façade ouest", "echafaudage", "gros_oeuvre", 2, (-1, 8), "securise",
             "Échafaudage réceptionné", "Fiche de réception affichée, ancrages vérifiés.", "Revérifier après vent fort.",
             "H3", "TEL_CHEF", 300),
            (7, "Zone sous la flèche de la grue", "levage", "levage_grue", 0, (34, 4), "danger",
             "Passage sous la charge", "Trois passages de piétons sous une charge en 10 minutes (CAM_GRUE).",
             "Baliser la zone de levage et poster un chef de manœuvre.", "L1", "CAM_GRUE", 8),
            (8, "Grue à tour G1", "levage", "levage_grue", 0, (38, 8), "a_verifier",
             "Vérification périodique à jour ?", "La dernière vérification par un organisme agréé n'est pas renseignée.",
             "Retrouver le rapport de vérification ou appeler l'organisme.", "L4", "CHEF", 1440),
            (9, "Aire de stockage des élingues", "levage", "levage_grue", 0, (42, 14), "securise",
             "Élingues rangées et étiquetées", "Contrôle du jour fait par le grutier.", "RAS.", "L4", "TEL_CHEF", 180),
            (10, "Armoire électrique de chantier", "electricite", "general", 0, (-6, 22), "attention",
             "Câble au sol dans le passage", "Un câble traverse l'allée principale sans protection.",
             "Mettre le câble en hauteur ou sous un passe-câble.", "C2", "CAM_ENTREE", 50),
            (11, "Entrée du chantier", "epi", "general", 0, (20, 26), "attention",
             "Port du casque", "2 personnes sans casque à l'entrée ce matin (CAM_ENTREE).",
             "Contrôler les EPI à l'entrée et prêter des casques.", "G1", "CAM_ENTREE", 25),
            (12, "Allée engins / piétons", "circulation", "general", 0, (30, 24), "securise",
             "Circulation séparée", "Barrières en place entre l'allée des camions et le cheminement piéton.",
             "Vérifier les barrières après chaque livraison.", "E1", "CAM_ENTREE", 120),
            (13, "Escalier provisoire · R+1 → R+2", "rive", "gros_oeuvre", 1, (4, 12), "securise",
             "Main courante en place", "Escalier avec main courante des deux côtés.", "RAS.", "H2", "TEL_CHEF", 400),
            (14, "Trémie de l'escalier · R+5", "tremie", "gros_oeuvre", 5, (6, 4), "a_verifier",
             "Plancher en cours de coffrage", "Zone non visible par les caméras : à contrôler sur place.",
             "Le chef d'équipe vérifie la trémie avant 10 h.", "H1", "CHEF", 600),
        ],
    },
    "anfa-parking": {
        "id": "anfa-parking",
        "nom": "Parking Anfa",
        "ville": "Casablanca",
        "region": "casablanca",
        "adresse": "Boulevard d'Anfa, Casablanca",
        "lat": 33.5893, "lon": -7.6326,
        "description": "Parking souterrain sur 2 niveaux · terrassement et fouilles",
        "fiche": Site(nom="Parking Anfa", region="casablanca", nb_etages=1, effectif=28, nb_sous_traitants=2,
                      phases=("fouilles",), echafaudages=False, tremies=False, profondeur_fouille=6.0,
                      travaux_electriques=True, temp_max=33, vent_max=22, nb_engins=5, quasi_accidents_7j=1,
                      taux_non_conformite=18, saison_ete=True, type_chantier="parking"),
        "building": {"x": 0, "y": 0, "w": 34, "d": 22, "floors": 1, "built": 1, "pit": 6},
        "crane": None,
        "zones": [
            {"id": "fouilles", "nom": "Fouille du parking", "rect": [-2, -2, 36, 24]},
            {"id": "general", "nom": "Rampe et accès", "rect": [-12, 24, 46, 34]},
        ],
        "points": [
            (1, "Talus nord de la fouille", "fouille", "fouilles", 0, (16, 22), "danger",
             "Talus trop raide", "Fissure en tête de talus après la pluie, ouvriers au pied.",
             "Évacuer le pied du talus et faire blinder ou retaluter.", "F1", "DRONE_01", 30),
            (2, "Bord de fouille est", "fouille", "fouilles", 0, (34, 10), "attention",
             "Garde-corps à compléter", "Balisage simple sur 10 m, sans garde-corps.", "Poser des garde-corps.",
             "F2", "CAM_RAMPE", 70),
            (3, "Échelle d'accès en fond de fouille", "fouille", "fouilles", 0, (4, 4), "securise",
             "Échelle fixée", "Échelle attachée, dépasse de 1 m.", "RAS.", "F3", "TEL_CHEF", 200),
            (4, "Rampe des camions", "circulation", "general", 0, (36, 28), "danger",
             "Pelle et piétons dans la même zone", "La pelle manœuvre à moins de 3 m des piétons.",
             "Signaleur pendant les manœuvres et zone piétonne séparée.", "E1", "CAM_RAMPE", 12),
            (5, "Pompe d'épuisement", "electricite", "fouilles", 0, (10, 12), "attention",
             "Rallonge dans l'eau", "Une rallonge passe dans une flaque au fond de la fouille.",
             "Couper, remplacer par un câble protégé et une armoire avec différentiel.", "C2", "TEL_CHEF", 45),
            (6, "Entrée du chantier", "epi", "general", 0, (0, 30), "securise",
             "EPI contrôlés", "Tous les casques et gilets portés à l'entrée.", "RAS.", "G1", "CAM_RAMPE", 20),
        ],
    },
}

DEVICES = {
    "al-amal": [
        {"id": "CAM_ENTREE", "type": "camera", "label": "Caméra entrée", "zone": "general", "pos": (22, 29), "seen": 1},
        {"id": "CAM_GRUE", "type": "camera", "label": "Caméra grue", "zone": "levage_grue", "pos": (38, 8), "seen": 1},
        {"id": "DRONE_01", "type": "drone", "label": "Drone de contrôle", "zone": "gros_oeuvre", "pos": (16, 8), "seen": 35},
        {"id": "TEL_CHEF", "type": "phone", "label": "Téléphone du chef", "zone": "gros_oeuvre", "pos": (2, 20), "seen": 12},
        {"id": "VENT_G1", "type": "wind", "label": "Anémomètre grue", "zone": "levage_grue", "pos": (40, 10), "seen": 1},
    ],
    "anfa-parking": [
        {"id": "CAM_RAMPE", "type": "camera", "label": "Caméra rampe", "zone": "general", "pos": (36, 30), "seen": 2},
        {"id": "DRONE_01", "type": "drone", "label": "Drone de contrôle", "zone": "fouilles", "pos": (16, 10), "seen": 240},
        {"id": "TEL_CHEF", "type": "phone", "label": "Téléphone du chef", "zone": "fouilles", "pos": (-6, 28), "seen": 20},
    ],
}


def point_dict(site_id, p):
    n, label, kind, zone, floor, (x, y), status, title, desc, advice, mesure, source, minutes = p
    return {
        "n": n, "label": label, "kind": kind, "zone": zone, "floor": floor, "x": x, "y": y, "z": floor * FLOOR_H,
        "status": status, "status_label": STATUS[status], "title": title, "description": desc, "advice": advice,
        "mesure": mesure, "source": source, "observed_at": _ago(minutes), "site": site_id,
    }
