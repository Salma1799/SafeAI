from PIL import Image

from safeai import ppe
from safeai.pdf_export import plan_pdf
from safeai.prevention import Site, briefing, build_plan


def test_parse_garde_les_casques_et_les_tetes_nues():
    names = {0: "Hardhat", 1: "NO-Hardhat", 2: "Person"}
    rows = [(0, 0.9, (0, 0, 10, 10)), (1, 0.8, (20, 0, 30, 10)), (2, 0.9, (0, 0, 50, 50)), (1, 0.1, (5, 5, 6, 6))]
    dets = ppe.parse(names, rows)
    assert [(d.kind, d.missing) for d in dets] == [("casque", False), ("sans_casque", True), ("personne", False)]
    s = ppe.summary(dets)
    assert (s["avec_casque"], s["sans_casque"], s["taux_conformite"]) == (1, 1, 0.5)
    assert s["personnes"] == 2


def test_parse_personnes_casques_et_gilets():
    """Le modèle par défaut détecte aussi les gilets et les ouvriers (classes du dépôt construction-ppe-yolov8)."""
    names = {0: "Worker", 1: "Hard_hat", 2: "No-Helmet", 3: "Vest", 4: "No-Vest", 5: "Glove"}
    rows = [(0, .9, (0, 0, 9, 9)), (0, .9, (10, 0, 19, 9)), (1, .8, (0, 0, 3, 3)), (2, .7, (10, 0, 13, 3)),
            (3, .8, (0, 4, 9, 9)), (4, .6, (10, 4, 19, 9)), (5, .9, (0, 0, 1, 1))]
    s = ppe.summary(ppe.parse(names, rows))
    assert s == {"avec_casque": 1, "sans_casque": 1, "avec_gilet": 1, "sans_gilet": 1, "personnes": 2,
                 "taux_conformite": 0.5}


def test_annotate_garde_la_taille():
    img = Image.new("RGB", (200, 100), "white")
    out = ppe.annotate(img, ppe.parse({0: "NO-Hardhat"}, [(0, 0.9, (10, 20, 60, 80))]))
    assert out.size == img.size


def test_casque_manquant_rend_la_mesure_epi_urgente():
    sans = build_plan(Site(effectif=20))
    avec = build_plan(Site(effectif=20, casques_manquants=2))
    prio = lambda p: p.loc[p["Code"] == "G1", "Priorité"].iloc[0]
    assert prio(sans) != "À faire aujourd'hui"
    assert prio(avec) == "À faire aujourd'hui"


def test_pdf_genere():
    s = Site(nom="Résidence Test")
    plan = build_plan(s)
    pdf = plan_pdf(s, plan, {"Gros œuvre": 72.0}, briefing(s, plan))
    assert pdf[:4] == b"%PDF" and len(pdf) > 2000
