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
