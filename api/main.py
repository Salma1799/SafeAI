"""
SafeAI · API (FastAPI).

Lancer depuis la racine du dépôt :
    python -m uvicorn api.main:app --port 8000
L'interface React compilée (web/dist) est servie sur la même adresse.
"""
import io
import json
import os
import secrets
import sys
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from fastapi import FastAPI, File, HTTPException, UploadFile  # noqa: E402
from fastapi.responses import FileResponse, Response  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402
from pydantic import BaseModel  # noqa: E402

import risk_engine as R  # noqa: E402
import weather as W  # noqa: E402
from prevention import CATALOGUE, QUADRANTS, briefing, build_plan  # noqa: E402
from train_model import generate_data  # noqa: E402

from api.demo import DEVICES, SITES, point_dict  # noqa: E402

app = FastAPI(title="SafeAI API", version="1.0")

DEMO_EMAIL, DEMO_PASSWORD = "demo@safeai.ma", "safeai-2026"
ZONE_LABELS = {"gros_oeuvre": "Gros œuvre", "levage_grue": "Levage (grue)", "fouilles": "Fouilles",
               "general": "Tout le chantier"}

# État en mémoire (prototype) : mesures faites, alertes lues, casques manquants vus par la caméra.
STATE = {"done": {}, "read": set(), "ppe": {}, "devices": {k: [dict(d) for d in v] for k, v in DEVICES.items()}}


# ------------------------------------------------------------------ Modèle
_MODEL = {}


def model():
    if not _MODEL:
        df = generate_data()
        prep = R.prepare(df, "target_incident", "chantier_id")
        res = R.run_analysis(prep, with_learning_curve=False)
        _MODEL.update(df=df, prep=prep, res=res)
    return _MODEL


def site_or_404(site_id):
    s = SITES.get(site_id)
    if not s:
        raise HTTPException(404, "Chantier inconnu")
    return s


def weather_for(s):
    if os.getenv("SAFEAI_WEATHER_FIXTURE"):
        return json.loads((ROOT / "api" / "weather_fixture.json").read_text(encoding="utf-8"))
    return W.forecast(s["region"])


def fiche(s):
    """Fiche du chantier, ajustée avec la météo du jour et les casques manquants vus par la caméra."""
    f = s["fiche"]
    w = weather_for(s)
    if w:
        f = replace(f, temp_max=float(w["today"]["temp_max"]), vent_max=float(w["today"]["rafales"]))
    return replace(f, casques_manquants=STATE["ppe"].get(s["id"], 0))


def zone_scores(f):
    m = model()
    rows = [{"chantier_id": f.nom, "region": f.region, "zone": z, "heure": 14, "temp_c": f.temp_max,
             "vent_kmh": f.vent_max, "nb_engins": f.nb_engins, "nb_sous_traitants": f.nb_sous_traitants,
             "heures_poste": 7.0, "nb_quasi_accidents_7j": f.quasi_accidents_7j,
             "taux_non_conformite_paq": f.taux_non_conformite / 100} for z in f.phases]
    new = R.prepare_new(pd.DataFrame(rows), m["prep"])
    sc = R.to_score(m["res"]["model"].predict(new[m["prep"]["feats"]]), m["res"]["ref"])
    return {z: round(float(v), 1) for z, v in zip(f.phases, sc)}


def points(site_id):
    return [point_dict(site_id, p) for p in SITES[site_id]["points"]]


def plan_for(site_id):
    s = site_or_404(site_id)
    f = fiche(s)
    scores = zone_scores(f)
    plan = build_plan(f, scores)
    done = STATE["done"].get(site_id, set())
    rows = []
    for rang, r in plan.iterrows():
        rows.append({"rang": int(rang), "code": r["Code"], "mesure": r["Mesure"], "risque": r["Risque"],
                     "priorite": r["Priorité"], "quadrant": int(r["_q"]), "criticite": int(r["Criticité"]),
                     "gravite": r["Gravité"], "cout": r["Coût"], "cout_niveau": int(r["_cout"]),
                     "ordre_grandeur": r["Ordre de grandeur"], "obligatoire": bool(r["Obligatoire"]),
                     "responsable": r["Responsable"], "zone": r["Zone"], "fait": r["Code"] in done})
    return f, scores, plan, rows


# ------------------------------------------------------------------ Schémas
class Login(BaseModel):
    email: str
    password: str


class NewDevice(BaseModel):
    id: str
    type: str
    zone: str


# ------------------------------------------------------------------ Routes
@app.post("/api/auth/login")
def login(body: Login):
    if body.email.strip().lower() != DEMO_EMAIL or body.password != DEMO_PASSWORD:
        raise HTTPException(401, "E-mail ou mot de passe incorrect")
    return {"token": secrets.token_urlsafe(16), "user": {"email": DEMO_EMAIL, "nom": "Responsable HSE",
                                                         "entreprise": "Mon entreprise BTP"}}


@app.get("/api/sites")
def list_sites():
    out = []
    for s in SITES.values():
        pts = points(s["id"])
        out.append({k: s[k] for k in ("id", "nom", "ville", "adresse", "description")} |
                   {"danger": sum(p["status"] == "danger" for p in pts), "points": len(pts)})
    return out


@app.get("/api/sites/{site_id}")
def get_site(site_id: str):
    s = site_or_404(site_id)
    f = fiche(s)
    scores = zone_scores(f)
    pts = points(site_id)
    counts = {k: sum(p["status"] == k for p in pts) for k in ("securise", "attention", "danger", "a_verifier")}
    zones = []
    for z in s["zones"]:
        zp = [p for p in pts if p["zone"] == z["id"]]
        zones.append(z | {"label": ZONE_LABELS.get(z["id"], z["id"]), "score": scores.get(z["id"]),
                          "danger": sum(p["status"] == "danger" for p in zp), "points": len(zp)})
    return {k: s[k] for k in ("id", "nom", "ville", "adresse", "description", "lat", "lon", "building", "crane")} | {
        "fiche": {"etages": f.nb_etages, "effectif": f.effectif, "sous_traitants": f.nb_sous_traitants,
                  "engins": f.nb_engins, "phases": list(f.phases), "temp_max": f.temp_max, "vent_max": f.vent_max,
                  "quasi_accidents_7j": f.quasi_accidents_7j, "non_conformites": f.taux_non_conformite,
                  "casques_manquants": f.casques_manquants},
        "scores": scores, "zones": zones, "counts": counts}


@app.get("/api/sites/{site_id}/points")
def get_points(site_id: str):
    site_or_404(site_id)
    return points(site_id)


@app.get("/api/sites/{site_id}/points/{n}")
def get_point(site_id: str, n: int):
    site_or_404(site_id)
    p = next((p for p in points(site_id) if p["n"] == n), None)
    if not p:
        raise HTTPException(404, "Point inconnu")
    m = next((m for m in CATALOGUE if m.code == p["mesure"]), None)
    hist = []
    base = datetime.fromisoformat(p["observed_at"])
    seq = {"danger": ["attention", "attention", "danger"], "attention": ["securise", "attention", "attention"],
           "securise": ["attention", "securise", "securise"], "a_verifier": ["securise", "securise", "a_verifier"]}
    for i, st_ in enumerate(seq[p["status"]]):
        hist.append({"date": (base - timedelta(days=2 - i)).isoformat(timespec="minutes"), "status": st_})
    return p | {"mesure_detail": None if not m else {"code": m.code, "mesure": m.mesure, "risque": m.risque,
                                                      "obligatoire": m.obligatoire, "responsable": m.responsable},
                "history": hist}


@app.get("/api/sites/{site_id}/plan")
def get_plan(site_id: str):
    f, scores, plan, rows = plan_for(site_id)
    return {"rows": rows, "quadrants": [{"nom": q, "sous_titre": sub} for q, sub in QUADRANTS],
            "briefing": briefing(f, plan), "scores": scores, "catalogue": len(CATALOGUE)}


@app.post("/api/sites/{site_id}/plan/{code}/toggle")
def toggle_done(site_id: str, code: str):
    site_or_404(site_id)
    done = STATE["done"].setdefault(site_id, set())
    done.symmetric_difference_update({code})
    return {"code": code, "fait": code in done}


@app.get("/api/sites/{site_id}/plan.pdf")
def plan_pdf(site_id: str):
    from pdf_export import plan_pdf as make_pdf
    f, scores, plan, _ = plan_for(site_id)
    pdf = make_pdf(f, plan, {ZONE_LABELS[k]: v for k, v in scores.items()}, briefing(f, plan))
    return Response(pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="plan_{site_id}.pdf"'})


@app.get("/api/sites/{site_id}/weather")
def get_weather(site_id: str):
    s = site_or_404(site_id)
    w = weather_for(s)
    if not w:
        return {"available": False}
    return {"available": True, **w, "alerts": [{"niveau": a, "titre": t, "texte": c} for a, t, c in W.alerts(w["today"])]}


def _alerts(site_id):
    s = SITES[site_id]
    out = []
    for p in points(site_id):
        if p["status"] in ("danger", "attention", "a_verifier"):
            lvl = {"danger": "urgent", "attention": "attention", "a_verifier": "info"}[p["status"]]
            out.append({"id": f"{site_id}-p{p['n']}", "niveau": lvl, "type": p["kind"], "point": p["n"],
                        "titre": f"Point n°{p['n']} · {p['title']}", "texte": p["description"],
                        "conseil": p["advice"], "lieu": p["label"], "date": p["observed_at"], "source": p["source"]})
    miss = STATE["ppe"].get(site_id, 0)
    if miss:
        out.append({"id": f"{site_id}-ppe", "niveau": "urgent", "type": "epi", "point": None,
                    "titre": f"{miss} personne(s) sans casque", "texte": "Détecté par l'analyse IA de la dernière photo.",
                    "conseil": "Arrêter le travail concerné et équiper les personnes.", "lieu": s["nom"],
                    "date": datetime.now().isoformat(timespec="minutes"), "source": "Analyse IA"})
    w = weather_for(s)
    if w:
        for i, (lvl, t, c) in enumerate(W.alerts(w["today"])):
            out.append({"id": f"{site_id}-meteo{i}", "niveau": "urgent" if lvl == "critique" else "attention",
                        "type": "meteo", "point": None, "titre": t, "texte": c, "conseil": c, "lieu": s["ville"],
                        "date": datetime.now().isoformat(timespec="minutes"), "source": "Open-Meteo"})
    order = {"urgent": 0, "attention": 1, "info": 2}
    out.sort(key=lambda a: a["date"], reverse=True)
    out.sort(key=lambda a: order[a["niveau"]])
    for a in out:
        a["lu"] = a["id"] in STATE["read"]
        a["site"] = site_id
        a["site_nom"] = s["nom"]
    return out


@app.get("/api/sites/{site_id}/alerts")
def get_alerts(site_id: str):
    site_or_404(site_id)
    return _alerts(site_id)


@app.post("/api/alerts/{alert_id}/read")
def read_alert(alert_id: str):
    STATE["read"].add(alert_id)
    return {"ok": True}


@app.post("/api/sites/{site_id}/alerts/read-all")
def read_all(site_id: str):
    STATE["read"].update(a["id"] for a in _alerts(site_id))
    return {"ok": True}


@app.get("/api/sites/{site_id}/devices")
def get_devices(site_id: str):
    site_or_404(site_id)
    out = []
    for d in STATE["devices"].get(site_id, []):
        out.append(d | {"online": d["seen"] <= 30, "last_seen": (datetime.now() - timedelta(minutes=d["seen"]))
                        .isoformat(timespec="minutes")})
    return out


@app.post("/api/sites/{site_id}/devices")
def add_device(site_id: str, body: NewDevice):
    s = site_or_404(site_id)
    ident = body.id.strip().upper().replace(" ", "_")
    devs = STATE["devices"].setdefault(site_id, [])
    if not ident or any(d["id"] == ident for d in devs):
        raise HTTPException(400, "Identifiant vide ou déjà utilisé")
    z = next((z for z in s["zones"] if z["id"] == body.zone), s["zones"][0])
    x0, y0, x1, y1 = z["rect"]
    devs.append({"id": ident, "type": body.type, "label": ident.replace("_", " ").title(), "zone": z["id"],
                 "pos": ((x0 + x1) / 2, (y0 + y1) / 2), "seen": 10_000})
    return {"id": ident, "key": "sai_" + secrets.token_urlsafe(18)}


@app.post("/api/sites/{site_id}/vision/ppe")
async def vision_ppe(site_id: str, file: UploadFile | None = File(None)):
    import ppe
    from PIL import Image
    site_or_404(site_id)
    raw = await file.read() if file else (ROOT / "assets" / "demo_chantier.png").read_bytes()
    img = Image.open(io.BytesIO(raw)).convert("RGB")
    img.thumbnail((1400, 1400))
    try:
        dets = ppe.detect(img)
    except ImportError:
        raise HTTPException(503, "Module vision non installé : pip install -r requirements-vision.txt")
    except Exception as err:
        raise HTTPException(503, f"Analyse indisponible ({type(err).__name__}) : connexion requise au premier lancement")
    s = ppe.summary(dets)
    STATE["ppe"][site_id] = s["sans_casque"]
    buf = io.BytesIO()
    ppe.annotate(img, dets).save(buf, "JPEG", quality=85)
    import base64
    return s | {"image": "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode(),
                "detections": [{"label": d.label, "conf": round(d.conf, 2), "missing": d.missing} for d in dets]}


@app.get("/api/portfolio")
def portfolio():
    """Les 60 chantiers d'exemple du modèle (simulés) : où regarder en premier."""
    m = model()
    prep, res = m["prep"], m["res"]
    d = prep["d"].assign(p=res["oof"])
    agg = d.groupby(prep["group"]).agg(p=("p", "mean"), inc=(prep["target"], "sum")).sort_values("p", ascending=False)
    imp = res["importance"].head(6)
    zones = d.groupby("zone", observed=True)["p"].mean().sort_values(ascending=False)
    return {"top": [{"chantier": k, "risque": round(v * 100, 1), "incidents": int(i)}
                    for k, v, i in zip(agg.index[:8], agg["p"][:8], agg["inc"][:8])],
            "importance": [{"facteur": k, "poids": round(float(v) * 100, 1)} for k, v in imp.items()],
            "zones": [{"zone": str(k), "risque": round(float(v) * 100, 1)} for k, v in zones.items()],
            "auc": round(float(res["metrics"]["auc"]), 3), "n": int(len(agg))}


# ------------------------------------------------------------------ Interface React
DIST = ROOT / "web" / "dist"
if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        f = DIST / path
        if path and f.is_file():
            return FileResponse(f)
        return FileResponse(DIST / "index.html")
