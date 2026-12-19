import os

os.environ["SAFEAI_WEATHER_FIXTURE"] = "1"

from fastapi.testclient import TestClient  # noqa: E402

from api.main import app  # noqa: E402

c = TestClient(app)


def test_connexion_demo():
    assert c.post("/api/auth/login", json={"email": "demo@safeai.ma", "password": "safeai-2026"}).status_code == 200
    assert c.post("/api/auth/login", json={"email": "demo@safeai.ma", "password": "faux"}).status_code == 401


def test_chantier_points_et_scores():
    s = c.get("/api/sites/al-amal").json()
    assert set(s["scores"]) == {"gros_oeuvre", "levage_grue"}
    assert sum(s["counts"].values()) == len(c.get("/api/sites/al-amal/points").json())


def test_plan_trie_et_case_a_cocher():
    rows = c.get("/api/sites/al-amal/plan").json()["rows"]
    assert [r["quadrant"] for r in rows] == sorted(r["quadrant"] for r in rows)
    code = rows[0]["code"]
    first = c.post(f"/api/sites/al-amal/plan/{code}/toggle").json()["fait"]
    assert c.post(f"/api/sites/al-amal/plan/{code}/toggle").json()["fait"] is not first


def test_alertes_urgentes_en_premier_et_lecture():
    alerts = c.get("/api/sites/al-amal/alerts").json()
    niveaux = [a["niveau"] for a in alerts]
    assert niveaux == sorted(niveaux, key=["urgent", "attention", "info"].index)
    c.post(f"/api/alerts/{alerts[0]['id']}/read")
    assert c.get("/api/sites/al-amal/alerts").json()[0]["lu"] is True


def test_pdf_et_appareil():
    assert c.get("/api/sites/anfa-parking/plan.pdf").content[:4] == b"%PDF"
    r = c.post("/api/sites/anfa-parking/devices", json={"id": "cam test", "type": "camera", "zone": "fouilles"}).json()
    assert r["id"] == "CAM_TEST" and r["key"].startswith("sai_")


def test_chantier_inconnu():
    assert c.get("/api/sites/nulle-part").status_code == 404


def test_plan_du_jour_et_validation_hse():
    p = c.get("/api/sites/al-amal/plan").json()
    assert p["possibles"] == 32 and len(p["du_jour"]) == 6
    assert p["du_jour"][:4] == ["H1", "L1", "H3", "G1"]  # trémies, grue, échafaudage, casques
    v = c.post("/api/sites/al-amal/plan/validate", json={"par": "Salma", "commentaire": "OK"}).json()
    assert v["par"] == "Salma" and v["codes"] == p["du_jour"]
    assert c.get("/api/sites/al-amal/plan").json()["validation"]["par"] == "Salma"
    assert c.post("/api/sites/al-amal/plan/validate", json={"par": ""}).status_code == 422


def test_briefing_darija():
    b = c.get("/api/sites/al-amal/briefing").json()
    assert "Sba7 l-khir" in b["latin"] and len(b["mesures"]) == 6 and b["equipes"]
    assert c.post("/api/sites/al-amal/briefing/sent", json={"equipe": "levage", "canal": "whatsapp"}).json()["ok"]
    assert c.post("/api/sites/al-amal/briefing/sent", json={"equipe": "inconnue"}).status_code == 400


def test_presque_accident_du_signalement_au_traitement():
    n = c.post("/api/sites/al-amal/near-misses", json={"zone": "gros_oeuvre", "categorie": "Chute d'objet",
                                                       "description": "Une planche est tombée du R+3.", "gravite": 3}).json()
    assert n["statut"] == "signale"
    assert any(a["type"] == "presque_accident" for a in c.get("/api/sites/al-amal/alerts").json())
    t = c.patch(f"/api/near-misses/{n['id']}", json={"statut": "traite", "cause": "Plinthe absente",
                                                      "action": "Plinthe posée"}).json()
    assert t["statut"] == "traite" and t["traite_le"]


def test_fiche_chantier_cree_un_plan():
    r = c.post("/api/sites", json={"nom": "Villa Test", "nb_etages": 2, "phases": ["gros_oeuvre"],
                                   "effectif": 12, "nb_engins": 0})
    assert r.status_code == 201
    sid = r.json()["id"]
    plan = c.get(f"/api/sites/{sid}/plan").json()
    assert plan["possibles"] > 10 and not any(row["code"].startswith("L") for row in plan["rows"])
    assert c.get(f"/api/sites/{sid}").json()["crane"] is None


def test_rapport_et_pdf():
    r = c.get("/api/sites/al-amal/report").json()
    assert r["plan"]["possibles"] == 32 and len(r["historique"]) == 14
    assert c.get("/api/sites/al-amal/report.pdf").content[:4] == b"%PDF"


def test_sante_et_referentiel():
    h = c.get("/api/health").json()
    assert h["ok"] and h["images_conservees"] is False
    ref = c.get("/api/referentiel").json()
    assert len(ref) == h["referentiel"] and all(m["darija"]["latin"] for m in ref)
