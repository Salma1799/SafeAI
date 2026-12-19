"""
SafeAI · API (FastAPI).

Lancer depuis la racine du dépôt :
    python -m uvicorn api.main:app --port 8000
L'interface React compilée (web/dist) est servie sur la même adresse.
Documentation interactive de l'API : /api/docs
"""
import base64
import io
import json
import os
import re
import secrets
import sys
import time
import unicodedata
from dataclasses import asdict, replace
from datetime import datetime, timedelta
from pathlib import Path
from typing import Literal

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402
from fastapi import FastAPI, File, HTTPException, Request, UploadFile  # noqa: E402
from fastapi.responses import FileResponse, JSONResponse, Response  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402

from api.demo import DEVICES, SITES, point_dict  # noqa: E402
from safeai import briefing as B  # noqa: E402
from safeai import model_eval as ME  # noqa: E402
from safeai import risk_engine as R  # noqa: E402
from safeai import risques as RQ  # noqa: E402
from safeai import weather as W  # noqa: E402
from safeai.prevention import (  # noqa: E402
    CATALOGUE,
    CODES,
    EQUIPES,
    MESURES_DU_JOUR,
    QUADRANTS,
    Site,
    briefing,
    build_plan,
    plan_du_jour,
)
from safeai.store import Store, today  # noqa: E402
from safeai.train_model import generate_data  # noqa: E402

VERSION = "2.0.0"
app = FastAPI(title="SafeAI API", version=VERSION, docs_url="/api/docs", openapi_url="/api/openapi.json",
              description="Plan de prévention des chantiers : voir, prédire, agir · tourne sur place, hors ligne.")

DEMO_EMAIL = os.getenv("SAFEAI_EMAIL", "demo@safeai.ma")
DEMO_PASSWORD = os.getenv("SAFEAI_PASSWORD", "safeai-2026")
COOKIE = "safeai_session"
PUBLIC = {"/api/auth/login", "/api/health", "/api/docs", "/api/openapi.json"}
ZONE_LABELS = {"gros_oeuvre": "Gros œuvre", "levage_grue": "Levage (grue)", "fouilles": "Fouilles",
               "general": "Tout le chantier"}
DB = Store()
# État léger gardé en mémoire : appareils ajoutés pendant la session.
STATE = {"devices": {k: [dict(d) for d in v] for k, v in DEVICES.items()}}
# Hypothèse de temps gagné par le HSE pour un plan du jour (à mesurer pendant le pilote).
MINUTES_HSE_PAR_PLAN = 40


# ------------------------------------------------------------------ Chantiers
def all_sites():
    out = {k: dict(v) for k, v in SITES.items()}
    for sid, data in DB.custom_sites().items():
        fiche = Site(**{**data["fiche"], "phases": tuple(data["fiche"]["phases"])})
        if sid in out:  # fiche d'un chantier de démo modifiée
            out[sid] = out[sid] | {k: data[k] for k in ("nom", "ville", "adresse", "description") if k in data}
            out[sid]["fiche"] = fiche
        else:
            out[sid] = data | {"fiche": fiche, "custom": True}
    return out


def site_or_404(site_id):
    s = all_sites().get(site_id)
    if not s:
        raise HTTPException(404, "Chantier inconnu")
    return s


def weather_for(s):
    if os.getenv("SAFEAI_WEATHER_FIXTURE"):
        return json.loads((ROOT / "api" / "weather_fixture.json").read_text(encoding="utf-8"))
    return W.forecast(s["region"])


def points(s):
    return [point_dict(s["id"], p) for p in s.get("points", [])]


def last_ppe(site_id):
    c = DB.constats(site_id, 1)
    return (c[0]["sans_casque"] + (c[0].get("sans_gilet") or 0)) if c else None


def fiche(s):
    """Fiche du chantier, ajustée avec la météo du jour et la dernière analyse des caméras."""
    f = s["fiche"]
    w = weather_for(s)
    if w:
        f = replace(f, temp_max=float(w["today"]["temp_max"]), vent_max=float(w["today"]["rafales"]))
    ppe = last_ppe(s["id"])
    if ppe is None:  # pas encore d'analyse : on prend ce que montre la caméra d'entrée de la démo
        ppe = sum(1 for p in s.get("points", []) if p[2] == "epi" and p[6] in ("danger", "attention")) * 2
    return replace(f, casques_manquants=ppe)


def constats(s):
    """Ce que voient les caméras, le drone et le chef : {code de mesure: 2 danger / 1 à surveiller}."""
    out = {}
    for p in points(s):
        lvl = {"danger": 2, "attention": 1}.get(p["status"], 0)
        out[p["mesure"]] = max(out.get(p["mesure"], 0), lvl)
    if (last_ppe(s["id"]) or 0) > 0:
        out["G1"] = 2
    return out


_MODEL = {}


def model():
    if not _MODEL:
        df = generate_data()
        prep = R.prepare(df, "target_incident", "chantier_id")
        res = R.run_analysis(prep, with_learning_curve=False)
        _MODEL.update(df=df, prep=prep, res=res)
    return _MODEL


def zone_scores(f):
    m = model()
    rows = [{"chantier_id": f.nom, "region": f.region, "zone": z, "heure": 14, "temp_c": f.temp_max,
             "vent_kmh": f.vent_max, "nb_engins": f.nb_engins, "nb_sous_traitants": f.nb_sous_traitants,
             "heures_poste": 7.0, "nb_quasi_accidents_7j": f.quasi_accidents_7j,
             "taux_non_conformite_paq": f.taux_non_conformite / 100} for z in f.phases]
    new = R.prepare_new(pd.DataFrame(rows), m["prep"])
    sc = R.to_score(m["res"]["model"].predict(new[m["prep"]["feats"]]), m["res"]["ref"])
    return {z: round(float(v), 1) for z, v in zip(f.phases, sc)}


def plan_for(site_id):
    t0 = time.perf_counter()
    s = site_or_404(site_id)
    f = fiche(s)
    scores = zone_scores(f)
    plan = build_plan(f, scores, constats(s))
    jour = plan_du_jour(plan)
    done = DB.done(site_id)
    rows = []
    for rang, r in plan.iterrows():
        rows.append({"rang": int(rang), "code": r["Code"], "mesure": r["Mesure"], "risque": r["Risque"],
                     "priorite": r["Priorité"], "quadrant": int(r["_q"]), "criticite": int(r["Criticité"]),
                     "gravite": r["Gravité"], "probabilite": int(r["Probabilité"]), "cout": r["Coût"],
                     "cout_niveau": int(r["_cout"]), "ordre_grandeur": r["Ordre de grandeur"],
                     "obligatoire": bool(r["Obligatoire"]), "responsable": r["Responsable"], "zone": r["Zone"],
                     "equipes": r["Équipes"].split(","), "reference": r["Référence"], "constat": r["Constat"],
                     "type": r["Type"], "origine": r["Origine"],
                     "aujourdhui": r["Code"] in jour, "fait": r["Code"] in done})
    return s, f, scores, plan, jour, rows, round((time.perf_counter() - t0) * 1000)


# ------------------------------------------------------------------ Schémas
class Login(BaseModel):
    email: str
    password: str


class NewDevice(BaseModel):
    id: str
    type: str
    zone: str


class Fiche(BaseModel):
    nom: str = Field(min_length=2, max_length=80)
    ville: str = "Casablanca"
    region: Literal["casablanca", "bouskoura", "rabat", "tanger"] = "casablanca"
    adresse: str = ""
    nb_etages: int = Field(4, ge=0, le=60)
    effectif: int = Field(40, ge=1, le=2000)
    nb_sous_traitants: int = Field(2, ge=0, le=50)
    phases: list[Literal["gros_oeuvre", "levage_grue", "fouilles"]] = ["gros_oeuvre"]
    echafaudages: bool = True
    tremies: bool = True
    profondeur_fouille: float = Field(0, ge=0, le=40)
    travaux_electriques: bool = True
    travail_nuit: bool = False
    saison_ete: bool = False
    nouveaux_ouvriers: int = Field(0, ge=0, le=500)
    type_chantier: Literal["immeuble", "villa", "route", "parking"] = "immeuble"
    nb_engins: int = Field(1, ge=0, le=100)
    quasi_accidents_7j: int = Field(0, ge=0, le=100)
    taux_non_conformite: float = Field(10, ge=0, le=100)


class Validation(BaseModel):
    par: str = Field(min_length=2, max_length=80)
    commentaire: str = ""


class NearMiss(BaseModel):
    zone: str
    categorie: str
    description: str = Field(min_length=5, max_length=600)
    gravite: int = Field(2, ge=1, le=4)
    source: str = "Chef de chantier"
    mesure: str = ""


class NearMissUpdate(BaseModel):
    statut: Literal["signale", "analyse", "traite"] | None = None
    cause: str | None = None
    action: str | None = None
    mesure: str | None = None


class Verdict(BaseModel):
    verdict: Literal["confirme", "fausse_alerte", "corrige"]


class BriefingSent(BaseModel):
    equipe: str = "tous"
    canal: Literal["lecture", "whatsapp", "impression"] = "lecture"


# ------------------------------------------------------------------ Routes : système
@app.get("/api/health")
def health():
    """État du PC sur place : version, mode hors ligne, modèle de langue local branché ou non, modèle de vision."""
    return {"ok": True, "version": VERSION, "hors_ligne": bool(os.getenv("SAFEAI_WEATHER_FIXTURE")),
            "llm": bool(os.getenv("SAFEAI_LLM_URL")), "images_conservees": False,
            "modele_vision": os.getenv("SAFEAI_PPE_REPO", "killuminati1/construction-ppe-yolov8"),
            "referentiel": len(CATALOGUE)}


USER = {"email": DEMO_EMAIL, "nom": "Salma · Responsable HSE", "entreprise": "Mon entreprise BTP"}


@app.middleware("http")
async def require_session(request: Request, call_next):
    """Toute l'API demande une session ouverte (cookie HttpOnly), sauf la connexion, l'état du PC et la doc."""
    path = request.url.path
    if path.startswith("/api/") and path not in PUBLIC:
        token = request.cookies.get(COOKIE) or request.headers.get("authorization", "").removeprefix("Bearer ").strip()
        if not DB.session(token):
            return JSONResponse({"detail": "Session expirée : reconnectez-vous."}, status_code=401)
    return await call_next(request)


@app.post("/api/auth/login")
def login(body: Login):
    ok = secrets.compare_digest(body.email.strip().lower(), DEMO_EMAIL) and secrets.compare_digest(body.password, DEMO_PASSWORD)
    if not ok:
        time.sleep(0.5)  # ralentit les essais en série
        raise HTTPException(401, "E-mail ou mot de passe incorrect")
    token = secrets.token_urlsafe(24)
    DB.new_session(token, DEMO_EMAIL)
    resp = JSONResponse({"token": token, "user": USER})
    resp.set_cookie(COOKIE, token, httponly=True, samesite="lax", max_age=12 * 3600)
    return resp


@app.get("/api/auth/me")
def me():
    return {"user": USER}


@app.post("/api/auth/logout")
def logout(request: Request):
    DB.end_session(request.cookies.get(COOKIE))
    resp = JSONResponse({"ok": True})
    resp.delete_cookie(COOKIE)
    return resp


# ------------------------------------------------------------------ Routes : chantiers et fiche
def _fiche_json(f):
    return {"etages": f.nb_etages, "effectif": f.effectif, "sous_traitants": f.nb_sous_traitants,
            "engins": f.nb_engins, "phases": list(f.phases), "temp_max": f.temp_max, "vent_max": f.vent_max,
            "quasi_accidents_7j": f.quasi_accidents_7j, "non_conformites": f.taux_non_conformite,
            "casques_manquants": f.casques_manquants, "echafaudages": f.echafaudages, "tremies": f.tremies,
            "profondeur_fouille": f.profondeur_fouille, "travaux_electriques": f.travaux_electriques,
            "travail_nuit": f.travail_nuit, "saison_ete": f.saison_ete, "nouveaux_ouvriers": f.nouveaux_ouvriers,
            "type_chantier": f.type_chantier}


@app.get("/api/sites")
def list_sites():
    out = []
    for s in all_sites().values():
        pts = points(s)
        out.append({k: s.get(k, "") for k in ("id", "nom", "ville", "adresse", "description")} |
                   {"danger": sum(p["status"] == "danger" for p in pts), "points": len(pts)})
    return out


@app.get("/api/sites/{site_id}")
def get_site(site_id: str):
    s = site_or_404(site_id)
    f = fiche(s)
    scores = zone_scores(f)
    pts = points(s)
    counts = {k: sum(p["status"] == k for p in pts) for k in ("securise", "attention", "danger", "a_verifier")}
    zones = []
    for z in s["zones"]:
        zp = [p for p in pts if p["zone"] == z["id"]]
        zones.append(z | {"label": ZONE_LABELS.get(z["id"], z["id"]), "score": scores.get(z["id"]),
                          "danger": sum(p["status"] == "danger" for p in zp), "points": len(zp)})
    return {k: s.get(k) for k in ("id", "nom", "ville", "adresse", "description", "lat", "lon", "building", "crane")} | {
        "fiche": _fiche_json(f), "fiche_saisie": asdict(s["fiche"]) | {"phases": list(s["fiche"].phases)},
        "region": s["region"], "scores": scores, "zones": zones, "counts": counts}


def slug(txt):
    t = unicodedata.normalize("NFKD", txt).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:40] or "chantier"


def _layout(b: Fiche):
    """Géométrie par défaut de la 3D du chantier pour un nouveau chantier (bâtiment, grue, zones)."""
    pit = b.profondeur_fouille if "fouilles" in b.phases else 0
    w, d = (34, 22) if pit else (30, 16)
    building = {"x": 0, "y": 0, "w": w, "d": d, "floors": max(1, b.nb_etages + 1), "built": max(1, b.nb_etages)}
    if pit:
        building |= {"pit": pit}
    crane = {"x": 38, "y": 8, "h": max(20, 3 * b.nb_etages + 15), "jib": 34, "angle": 200} if "levage_grue" in b.phases else None
    zones = []
    if "gros_oeuvre" in b.phases:
        zones.append({"id": "gros_oeuvre", "nom": "Bâtiment · gros œuvre", "rect": [-2, -2, w + 2, d + 2]})
    if "fouilles" in b.phases:
        zones.append({"id": "fouilles", "nom": "Fouille", "rect": [-2, -2, w + 2, d + 2]})
    if crane:
        zones.append({"id": "levage_grue", "nom": "Aire de la grue", "rect": [w + 2, -4, w + 16, d + 4]})
    zones.append({"id": "general", "nom": "Accès et stockage", "rect": [-10, d + 2, w + 16, d + 14]})
    return building, crane, zones


@app.post("/api/sites", status_code=201)
def create_site(b: Fiche):
    """Nouveau chantier depuis la fiche : le plan de prévention est prêt aussitôt."""
    sid = slug(b.nom)
    existing = all_sites()
    base, i = sid, 2
    while sid in existing:
        sid, i = f"{base}-{i}", i + 1
    building, crane, zones = _layout(b)
    lat, lon = W.CITIES.get(b.region, W.CITIES["casablanca"])
    phases_txt = " · ".join(ZONE_LABELS[p] for p in b.phases)
    data = {"id": sid, "nom": b.nom, "ville": b.ville, "region": b.region, "adresse": b.adresse or b.ville,
            "lat": lat, "lon": lon, "description": f"R+{b.nb_etages} · {phases_txt}", "building": building,
            "crane": crane, "zones": zones, "points": [], "fiche": _site_from(b)}
    DB.save_site(sid, data | {"fiche": asdict(data["fiche"])})
    DB.log(sid, "Responsable HSE", "chantier_cree", b.nom)
    STATE["devices"].setdefault(sid, [])
    return {"id": sid}


def _site_from(b: Fiche):
    return Site(nom=b.nom, region=b.region, nb_etages=b.nb_etages, effectif=b.effectif,
                nb_sous_traitants=b.nb_sous_traitants, phases=tuple(b.phases), echafaudages=b.echafaudages,
                tremies=b.tremies, profondeur_fouille=b.profondeur_fouille,
                travaux_electriques=b.travaux_electriques, travail_nuit=b.travail_nuit, nb_engins=b.nb_engins,
                saison_ete=b.saison_ete, nouveaux_ouvriers=b.nouveaux_ouvriers, type_chantier=b.type_chantier,
                quasi_accidents_7j=b.quasi_accidents_7j, taux_non_conformite=b.taux_non_conformite)


@app.put("/api/sites/{site_id}/fiche")
def update_fiche(site_id: str, b: Fiche):
    s = site_or_404(site_id)
    f = _site_from(b)
    if s.get("custom"):
        building, crane, zones = _layout(b)
        data = {k: s[k] for k in ("id", "lat", "lon", "points")} | {
            "nom": b.nom, "ville": b.ville, "region": b.region, "adresse": b.adresse or b.ville,
            "description": f"R+{b.nb_etages} · " + " · ".join(ZONE_LABELS[p] for p in b.phases),
            "building": building, "crane": crane, "zones": zones}
    else:
        data = {"nom": b.nom, "ville": b.ville, "adresse": b.adresse or s["adresse"]}
    DB.save_site(site_id, data | {"fiche": asdict(f)})
    DB.log(site_id, "Responsable HSE", "fiche_modifiee", b.nom)
    return {"ok": True}


@app.get("/api/sites/{site_id}/points")
def get_points(site_id: str):
    v = DB.verifications(site_id)
    return [p | {"verification": v.get(p["n"])} for p in points(site_or_404(site_id))]


@app.post("/api/sites/{site_id}/points/{n}/verify")
def verify_point(site_id: str, n: int, body: Verdict):
    """Le chef valide chaque constat : confirmé, fausse détection, ou corrigé sur place."""
    s = site_or_404(site_id)
    if not any(p["n"] == n for p in points(s)):
        raise HTTPException(404, "Point inconnu")
    DB.verify(site_id, n, body.verdict)
    return {"ok": True}


@app.get("/api/sites/{site_id}/checklist")
def checklist(site_id: str):
    """Checklist de vérification préparée automatiquement : constats regroupés (un par mesure et par zone),
    puis relance des mesures du jour pas encore confirmées. Une personne habilitée valide toujours."""
    s, _, _, _, _, rows, _ = plan_for(site_id)
    v = DB.verifications(site_id)
    groupes = {}
    for p in points(s):
        if p["status"] == "securise":
            continue
        k = (p["mesure"], p["zone"])
        groupes.setdefault(k, []).append(p)
    items = []
    for (code, zone), pts in groupes.items():
        pts.sort(key=lambda p: ["danger", "attention", "a_verifier"].index(p["status"]))
        extra = len(pts) - 1
        regroupes = f" (+{extra} constat{'s' if extra > 1 else ''} regroupé{'s' if extra > 1 else ''})" if extra else ""
        items.append({"type": "constat", "code": code, "zone": ZONE_LABELS.get(zone, zone), "points": [p["n"] for p in pts],
                      "titre": pts[0]["title"] + regroupes,
                      "lieu": pts[0]["label"], "statut": pts[0]["status"],
                      "verifie": all(p["n"] in v for p in pts)})
    relances = [{"type": "relance", "code": r["code"], "titre": r["mesure"], "responsable": r["responsable"]}
                for r in rows if r["aujourdhui"] and not r["fait"]]
    hors_champ = [p["label"] for p in points(s) if p["status"] == "a_verifier"]
    return {"constats": items, "relances": relances, "non_verifie": hors_champ,
            "doublons_regroupes": sum(len(i["points"]) - 1 for i in items)}


@app.get("/api/sites/{site_id}/risques")
def get_risques(site_id: str):
    """Les types de risques classés pour ce chantier, avec leurs facteurs. Jamais une probabilité d'accident."""
    s = site_or_404(site_id)
    f = fiche(s)
    return RQ.classer(f, zone_scores(f), constats(s), DB.near_misses(site_id))


@app.get("/api/model/test")
def model_test():
    """Test honnête du modèle : chantiers de test jamais vus, comparaison avec une base simple."""
    m = model()
    if "eval" not in m:
        m["eval"] = ME.evaluer(m["prep"], m["res"])
    return m["eval"]


@app.get("/api/sites/{site_id}/points/{n}")
def get_point(site_id: str, n: int):
    s = site_or_404(site_id)
    p = next((p for p in points(s) if p["n"] == n), None)
    if not p:
        raise HTTPException(404, "Point inconnu")
    m = CODES.get(p["mesure"])
    hist = []
    base = datetime.fromisoformat(p["observed_at"])
    seq = {"danger": ["attention", "attention", "danger"], "attention": ["securise", "attention", "attention"],
           "securise": ["attention", "securise", "securise"], "a_verifier": ["securise", "securise", "a_verifier"]}
    for i, st_ in enumerate(seq[p["status"]]):
        hist.append({"date": (base - timedelta(days=2 - i)).isoformat(timespec="minutes"), "status": st_})
    return p | {"mesure_detail": None if not m else {"code": m.code, "mesure": m.mesure, "risque": m.risque,
                                                      "obligatoire": m.obligatoire, "responsable": m.responsable,
                                                      "consigne": B.consigne(m.code)},
                "history": hist, "verification": DB.verifications(site_id).get(n)}


# ------------------------------------------------------------------ Routes : plan de prévention
@app.get("/api/sites/{site_id}/plan")
def get_plan(site_id: str):
    s, f, scores, plan, jour, rows, ms = plan_for(site_id)
    return {"rows": rows, "quadrants": [{"nom": q, "sous_titre": sub} for q, sub in QUADRANTS],
            "briefing": briefing(f, plan), "scores": scores, "catalogue": len(CATALOGUE),
            "possibles": len(rows), "du_jour": jour, "objectif_du_jour": MESURES_DU_JOUR,
            "validation": DB.validation(site_id), "calcule_en_ms": ms}


@app.post("/api/sites/{site_id}/plan/{code}/toggle")
def toggle_done(site_id: str, code: str):
    site_or_404(site_id)
    if code not in CODES:
        raise HTTPException(404, "Mesure inconnue")
    return {"code": code, "fait": DB.toggle(site_id, code)}


@app.post("/api/sites/{site_id}/plan/validate")
def validate_plan(site_id: str, body: Validation):
    """Le responsable HSE valide le plan du jour proposé par l'IA."""
    *_, jour, _, _ = plan_for(site_id)
    return DB.validate(site_id, body.par.strip(), body.commentaire.strip(), jour)


@app.delete("/api/sites/{site_id}/plan/validate")
def unvalidate_plan(site_id: str):
    site_or_404(site_id)
    DB.unvalidate(site_id, "Responsable HSE")
    return {"ok": True}


@app.get("/api/sites/{site_id}/plan.pdf")
def plan_pdf(site_id: str):
    from safeai.pdf_export import plan_pdf as make_pdf
    s, f, scores, plan, jour, _, _ = plan_for(site_id)
    pdf = make_pdf(f, plan, {ZONE_LABELS[k]: v for k, v in scores.items()}, briefing(f, plan),
                   du_jour=jour, validation=DB.validation(site_id))
    return Response(pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="plan_{site_id}_{today()}.pdf"'})


@app.get("/api/referentiel")
def referentiel():
    """Le référentiel complet des mesures (règles écrites, sans IA)."""
    return [{"code": m.code, "mesure": m.mesure, "risque": m.risque, "zone": m.zone, "gravite": m.gravite,
             "cout": m.cout, "obligatoire": m.obligatoire, "responsable": m.responsable,
             "equipes": list(m.equipes), "reference": m.reference, "type": m.type, "origine": m.origine,
             "consigne": B.consigne(m.code)} for m in CATALOGUE]


# ------------------------------------------------------------------ Routes : briefing du matin
class QuizAnswer(BaseModel):
    equipe: str = "tous"
    code: str
    choix: int = Field(ge=0, le=5)


@app.get("/api/sites/{site_id}/briefing")
def get_briefing(site_id: str, llm: bool = False):
    """Briefing du matin à partir des mesures du jour, une version par équipe, avec une question de vérification."""
    s, f, _, plan, jour, rows, _ = plan_for(site_id)
    b = B.briefing_du_matin(f, jour)
    if llm:
        txt = B.ameliorer_avec_llm(f, jour)
        if txt:
            b |= {"llm": txt, "source": "IA générative locale, à partir des mesures validées"}
    return b | {"envoyes": DB.briefings(site_id, today()), "chantier": s["nom"], "valide": DB.validation(site_id),
                "mesures": [r for r in rows if r["aujourdhui"]], "llm_disponible": bool(os.getenv("SAFEAI_LLM_URL")),
                "quiz": DB.quiz_stats(site_id)}


@app.post("/api/sites/{site_id}/briefing/sent")
def briefing_sent(site_id: str, body: BriefingSent):
    site_or_404(site_id)
    if body.equipe not in EQUIPES:
        raise HTTPException(400, "Équipe inconnue")
    DB.briefing_sent(site_id, body.equipe, body.canal)
    return {"ok": True}


@app.post("/api/sites/{site_id}/briefing/quiz")
def answer_quiz(site_id: str, body: QuizAnswer):
    """Réponse d'un ouvrier à la question de vérification (sans nom : on mesure la compréhension, pas la personne)."""
    site_or_404(site_id)
    if body.code not in CODES or body.equipe not in EQUIPES:
        raise HTTPException(400, "Mesure ou équipe inconnue")
    q = B.question(body.code)
    juste = body.choix == q["bonne"]
    DB.add_quiz(site_id, body.equipe, body.code, juste)
    return {"juste": juste, "bonne": q["bonne"], "consigne": B.CONSIGNES[body.code]}


# ------------------------------------------------------------------ Routes : presque-accidents
@app.get("/api/sites/{site_id}/near-misses")
def list_near_misses(site_id: str):
    site_or_404(site_id)
    return DB.near_misses(site_id)


@app.post("/api/sites/{site_id}/near-misses", status_code=201)
def add_near_miss(site_id: str, body: NearMiss):
    site_or_404(site_id)
    if body.mesure and body.mesure not in CODES:
        raise HTTPException(400, "Mesure inconnue")
    return DB.add_near_miss(site_id, body.model_dump())


@app.patch("/api/near-misses/{nid}")
def update_near_miss(nid: int, body: NearMissUpdate):
    out = DB.update_near_miss(nid, body.model_dump(exclude_none=True))
    if not out:
        raise HTTPException(404, "Presque-accident inconnu")
    return out


# ------------------------------------------------------------------ Routes : alertes, météo, appareils
@app.get("/api/sites/{site_id}/weather")
def get_weather(site_id: str):
    s = site_or_404(site_id)
    w = weather_for(s)
    if not w:
        return {"available": False}
    return {"available": True, **w, "alerts": [{"niveau": a, "titre": t, "texte": c} for a, t, c in W.alerts(w["today"])]}


def _alerts(site_id):
    s = site_or_404(site_id)
    out = []
    for p in points(s):
        if p["status"] in ("danger", "attention", "a_verifier"):
            lvl = {"danger": "urgent", "attention": "attention", "a_verifier": "info"}[p["status"]]
            out.append({"id": f"{site_id}-p{p['n']}", "niveau": lvl, "type": p["kind"], "point": p["n"],
                        "titre": f"Point n°{p['n']} · {p['title']}", "texte": p["description"],
                        "conseil": p["advice"], "lieu": p["label"], "date": p["observed_at"], "source": p["source"]})
    miss = last_ppe(site_id) or 0
    if miss:
        c = DB.constats(site_id, 1)[0]
        quoi = " et ".join(t for t, n in (("sans casque", c["sans_casque"]), ("sans gilet", c.get("sans_gilet") or 0)) if n)
        out.append({"id": f"{site_id}-ppe-{c['id']}", "niveau": "urgent", "type": "epi", "point": None,
                    "titre": f"EPI manquant : {quoi}", "texte": "Détecté par l'analyse de la dernière image. À vérifier sur place.",
                    "conseil": "Arrêter le travail concerné et équiper les personnes.", "lieu": s["nom"],
                    "date": c["a"], "source": "Analyse IA"})
    for nm in DB.near_misses(site_id):
        if nm["statut"] == "signale":
            out.append({"id": f"{site_id}-pa{nm['id']}", "niveau": "urgent" if nm["gravite"] >= 4 else "attention",
                        "type": "presque_accident", "point": None, "titre": f"Presque-accident à analyser · {nm['categorie']}",
                        "texte": nm["description"], "conseil": "Analyser la cause et décider d'une action.",
                        "lieu": ZONE_LABELS.get(nm["zone"], nm["zone"]), "date": nm["date"], "source": nm["source"]})
    w = weather_for(s)
    if w:
        for i, (lvl, t, c) in enumerate(W.alerts(w["today"])):
            out.append({"id": f"{site_id}-meteo{i}", "niveau": "urgent" if lvl == "critique" else "attention",
                        "type": "meteo", "point": None, "titre": t, "texte": c, "conseil": c, "lieu": s["ville"],
                        "date": datetime.now().isoformat(timespec="minutes"), "source": "Open-Meteo"})
    order = {"urgent": 0, "attention": 1, "info": 2}
    out.sort(key=lambda a: a["date"], reverse=True)
    out.sort(key=lambda a: order[a["niveau"]])
    lus = DB.read_ids()
    for a in out:
        a["lu"] = a["id"] in lus
        a["site"] = site_id
        a["site_nom"] = s["nom"]
    return out


@app.get("/api/sites/{site_id}/alerts")
def get_alerts(site_id: str):
    return _alerts(site_id)


@app.post("/api/alerts/{alert_id}/read")
def read_alert(alert_id: str):
    DB.read(alert_id)
    return {"ok": True}


@app.post("/api/sites/{site_id}/alerts/read-all")
def read_all(site_id: str):
    for a in _alerts(site_id):
        DB.read(a["id"])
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
    DB.log(site_id, "Responsable HSE", "appareil_ajoute", ident)
    return {"id": ident, "key": "sai_" + secrets.token_urlsafe(18)}


# ------------------------------------------------------------------ Routes : vision (caméras et constats)
@app.post("/api/sites/{site_id}/vision/ppe")
async def vision_ppe(site_id: str, file: UploadFile | None = File(None), source: str | None = None):
    """Casques sur une photo. L'image est analysée en mémoire puis effacée : seuls les comptages sont gardés."""
    from PIL import Image

    from safeai import ppe
    site_or_404(site_id)
    raw = await file.read() if file else (ROOT / "assets" / "demo_chantier.png").read_bytes()
    img = Image.open(io.BytesIO(raw)).convert("RGB")
    del raw
    img.thumbnail((1400, 1400))
    try:
        dets, ms = ppe.timed_detect(img)
    except ImportError:
        raise HTTPException(503, "Module vision non installé : pip install -r requirements-vision.txt") from None
    except Exception as err:
        raise HTTPException(503, f"Analyse indisponible ({type(err).__name__}) : "
                                 "connexion requise au premier lancement") from None
    s = ppe.summary(dets)
    DB.add_constat(site_id, s["personnes"], s["avec_casque"], s["sans_casque"],
                   source or ("photo envoyée" if file else "photo de démonstration"), s["avec_gilet"], s["sans_gilet"], ms)
    buf = io.BytesIO()
    ppe.annotate(img, dets).save(buf, "JPEG", quality=85)
    img.close()
    return s | {"image": "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode(),
                "image_conservee": False, "temps_ms": ms, "modele": ppe.model_name(),
                "detections": [{"label": d.label, "kind": d.kind, "conf": round(d.conf, 2), "missing": d.missing} for d in dets]}


@app.get("/api/sites/{site_id}/constats")
def get_constats(site_id: str):
    site_or_404(site_id)
    return DB.constats(site_id)


# ------------------------------------------------------------------ Routes : rapports et impact
def report_data(site_id):
    s, f, scores, plan, jour, rows, ms = plan_for(site_id)
    nms = DB.near_misses(site_id)
    traites = [n for n in nms if n["statut"] == "traite"]
    delais = [(datetime.fromisoformat(n["traite_le"]) - datetime.fromisoformat(n["date"])).total_seconds() / 3600
              for n in traites if n["traite_le"]]
    hist = {r["jour"]: r["n"] for r in DB.done_history(site_id, 14)}
    jours = [(datetime.now() - timedelta(days=13 - i)).date().isoformat() for i in range(14)]
    briefs = DB.briefings(site_id)
    jours_brief = {b["jour"] for b in briefs}
    pts = points(s)
    corriges = sum(1 for r in rows if r["fait"] and r["constat"])
    a_corriger = sum(1 for r in rows if r["constat"])
    return {
        "chantier": s["nom"], "date": today(),
        "plan": {"referentiel": len(CATALOGUE), "possibles": len(rows), "du_jour": len(jour),
                 "faites_du_jour": sum(r["fait"] for r in rows if r["aujourdhui"]),
                 "obligatoires": sum(r["obligatoire"] for r in rows), "calcule_en_ms": ms,
                 "valide": DB.validation(site_id)},
        "protections": {"constatees": a_corriger, "corrigees": corriges,
                        "points_danger": sum(p["status"] == "danger" for p in pts), "points": len(pts)},
        "presque_accidents": {"total": len(nms), "traites": len(traites),
                              "en_cours": sum(n["statut"] != "traite" for n in nms),
                              "delai_moyen_h": round(sum(delais) / len(delais), 1) if delais else None},
        "briefings": {"jours": len(jours_brief), "aujourdhui": today() in jours_brief, "total": len(briefs)},
        "temps_hse": {"minutes_par_plan": MINUTES_HSE_PAR_PLAN, "plans": len(jours_brief | ({today()} if DB.validation(site_id) else set())),
                      "hypothese": True},
        "constats": {"verifies": len(verifs := DB.verifications(site_id)),
                     "fausses_alertes": sum(v["verdict"] == "fausse_alerte" for v in verifs.values()),
                     "confirmes": sum(v["verdict"] in ("confirme", "corrige") for v in verifs.values())},
        "quiz": DB.quiz_stats(site_id),
        "historique": [{"jour": j, "mesures": hist.get(j, 0), "briefing": j in jours_brief} for j in jours],
        "journal": DB.journal(site_id, 30),
        "scores": scores,
    }


@app.get("/api/sites/{site_id}/report")
def get_report(site_id: str):
    return report_data(site_id)


@app.get("/api/sites/{site_id}/report.pdf")
def report_pdf(site_id: str):
    from safeai.pdf_export import report_pdf as make_pdf
    pdf = make_pdf(report_data(site_id))
    return Response(pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="rapport_{site_id}_{today()}.pdf"'})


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
        if path and f.is_file() and DIST in f.resolve().parents:
            return FileResponse(f)
        return FileResponse(DIST / "index.html")

