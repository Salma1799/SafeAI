import os

os.environ["SAFEAI_WEATHER_FIXTURE"] = "1"

from fastapi.testclient import TestClient  # noqa: E402

from api.main import app  # noqa: E402

c = TestClient(app)
assert c.get("/api/sites").status_code == 401  # sans session : refusé
c.post("/api/auth/login", json={"email": "demo@safeai.ma", "password": "safeai-2026"})


def test_connexion_demo_et_session_obligatoire():
    autre = TestClient(app)
    assert autre.get("/api/sites").status_code == 401
    assert autre.get("/api/health").status_code == 200
    assert autre.post("/api/auth/login", json={"email": "demo@safeai.ma", "password": "faux"}).status_code == 401
    assert autre.post("/api/auth/login", json={"email": "demo@safeai.ma", "password": "safeai-2026"}).status_code == 200
    assert autre.get("/api/sites").status_code == 200
    autre.post("/api/auth/logout")
    assert autre.get("/api/sites").status_code == 401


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


def test_briefing_du_matin_et_question_de_verification():
    b = c.get("/api/sites/al-amal/briefing").json()
    assert b["texte"].startswith("Bonjour") and len(b["mesures"]) == 6 and b["equipes"]
    assert c.post("/api/sites/al-amal/briefing/sent", json={"equipe": "levage", "canal": "whatsapp"}).json()["ok"]
    assert c.post("/api/sites/al-amal/briefing/sent", json={"equipe": "inconnue"}).status_code == 400
    q = b["consignes"][0]["verification"]
    r = c.post("/api/sites/al-amal/briefing/quiz", json={"equipe": "tous", "code": b["consignes"][0]["code"], "choix": q["bonne"]})
    assert r.json()["juste"] is True
    assert c.get("/api/sites/al-amal/briefing").json()["quiz"]["justes"] >= 1


def test_risques_classes_sans_probabilite():
    r = c.get("/api/sites/al-amal/risques").json()
    assert r["classement"][0]["risque"] == "Chute de hauteur"
    assert all("rang" in x and x["facteurs"] for x in r["classement"])
    assert "Ensevelissement en fouille" in r["non_concernes"]
    assert not any(k in str(r) for k in ("probabilite", "%"))


def test_test_du_modele_chantiers_jamais_vus():
    t = c.get("/api/model/test").json()
    assert t["donnees"]["simulees"] is True and t["donnees"]["groupes_de_test"] == 5
    assert {"auc", "manques", "fausses_par_chantier_semaine"} <= set(t["modele"]) <= set(t["base_simple"]) | {"auc"}
    assert isinstance(t["verdict"]["garder_le_modele"], bool)


def test_constats_valides_par_le_chef_et_checklist():
    assert c.post("/api/sites/al-amal/points/1/verify", json={"verdict": "fausse_alerte"}).json()["ok"]
    assert c.post("/api/sites/al-amal/points/999/verify", json={"verdict": "confirme"}).status_code == 404
    p1 = next(p for p in c.get("/api/sites/al-amal/points").json() if p["n"] == 1)
    assert p1["verification"]["verdict"] == "fausse_alerte"
    ck = c.get("/api/sites/al-amal/checklist").json()
    assert ck["constats"] and ck["relances"] and ck["non_verifie"]
    assert c.get("/api/sites/al-amal/report").json()["constats"]["fausses_alertes"] >= 1


def test_plan_montre_origine_et_type():
    rows = c.get("/api/sites/al-amal/plan").json()["rows"]
    assert all(r["origine"] and r["type"] for r in rows)
    assert {r["type"] for r in rows} == {"Protection collective", "Organisation", "Équipement individuel (EPI)"}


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
    assert len(ref) == h["referentiel"] and all(m["consigne"]["texte"] and m["origine"] for m in ref)
