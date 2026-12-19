"""
SafeAI · stockage local (SQLite).

Tout reste sur le PC du chantier : un seul fichier `data/safeai.db` (ou `SAFEAI_DB`).
Aucune image n'est enregistrée : seules les décisions et les comptages sont gardés.

Tables
- mesures_faites   : mesures cochées « fait » (chantier, code, date, par qui)
- validations      : plan du jour validé par le responsable HSE (l'IA propose, le HSE décide)
- presque_accidents: registre des presque-accidents, du signalement au traitement
- briefings        : briefings du matin envoyés, par équipe
- constats_ia      : résultats des analyses d'images (comptages seulement, image effacée)
- verifications   : le chef confirme un constat ou le marque comme fausse détection
- quiz            : réponses aux questions de vérification du briefing (par équipe, sans nom)
- alertes_lues     : alertes marquées comme lues
- chantiers        : chantiers créés depuis la fiche chantier
- journal          : journal d'audit (qui a fait quoi, quand)
"""
import json
import os
import sqlite3
import threading
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SCHEMA = """
CREATE TABLE IF NOT EXISTS mesures_faites (site TEXT, code TEXT, jour TEXT, par TEXT, a TEXT,
    PRIMARY KEY (site, code, jour));
CREATE TABLE IF NOT EXISTS validations (site TEXT, jour TEXT, par TEXT, commentaire TEXT, codes TEXT, a TEXT,
    PRIMARY KEY (site, jour));
CREATE TABLE IF NOT EXISTS presque_accidents (id INTEGER PRIMARY KEY AUTOINCREMENT, site TEXT, date TEXT,
    zone TEXT, categorie TEXT, description TEXT, gravite INTEGER, source TEXT, statut TEXT, cause TEXT,
    action TEXT, mesure TEXT, cree_le TEXT, traite_le TEXT);
CREATE TABLE IF NOT EXISTS briefings (site TEXT, jour TEXT, equipe TEXT, canal TEXT, a TEXT);
CREATE TABLE IF NOT EXISTS constats_ia (id INTEGER PRIMARY KEY AUTOINCREMENT, site TEXT, a TEXT, personnes INTEGER,
    avec_casque INTEGER, sans_casque INTEGER, source TEXT);
CREATE TABLE IF NOT EXISTS verifications (site TEXT, point INTEGER, verdict TEXT, par TEXT, a TEXT,
    PRIMARY KEY (site, point));
CREATE TABLE IF NOT EXISTS quiz (site TEXT, jour TEXT, equipe TEXT, code TEXT, juste INTEGER, a TEXT);
CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY, email TEXT, cree_le TEXT, expire_le TEXT);
CREATE TABLE IF NOT EXISTS alertes_lues (id TEXT PRIMARY KEY, a TEXT);
CREATE TABLE IF NOT EXISTS chantiers (id TEXT PRIMARY KEY, data TEXT, cree_le TEXT);
CREATE TABLE IF NOT EXISTS journal (id INTEGER PRIMARY KEY AUTOINCREMENT, a TEXT, site TEXT, acteur TEXT,
    action TEXT, detail TEXT);
"""

STATUTS_PA = ("signale", "analyse", "traite")


def now():
    return datetime.now().isoformat(timespec="seconds")


def today():
    return datetime.now().date().isoformat()


class Store:
    def __init__(self, path: str | None = None):
        path = path or os.getenv("SAFEAI_DB") or str(ROOT / "data" / "safeai.db")
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.lock = threading.Lock()
        with self.lock:
            self.db.executescript(SCHEMA)
            for col in ("sans_gilet INTEGER DEFAULT 0", "avec_gilet INTEGER DEFAULT 0", "ms INTEGER"):
                try:  # base créée par une version précédente
                    self.db.execute(f"ALTER TABLE constats_ia ADD COLUMN {col}")
                except sqlite3.OperationalError:
                    pass
            self.db.commit()
        self._seed()

    # ------------------------------------------------------------ outils
    def _x(self, sql, args=()):
        with self.lock:
            cur = self.db.execute(sql, args)
            self.db.commit()
            return cur

    def _all(self, sql, args=()):
        with self.lock:
            return [dict(r) for r in self.db.execute(sql, args).fetchall()]

    def log(self, site, acteur, action, detail=""):
        self._x("INSERT INTO journal (a, site, acteur, action, detail) VALUES (?,?,?,?,?)",
                (now(), site, acteur, action, detail))

    def journal(self, site, limit=50):
        return self._all("SELECT * FROM journal WHERE site=? ORDER BY id DESC LIMIT ?", (site, limit))

    # ------------------------------------------------------------ mesures du jour
    def done(self, site, jour=None):
        return {r["code"] for r in self._all("SELECT code FROM mesures_faites WHERE site=? AND jour=?",
                                             (site, jour or today()))}

    def toggle(self, site, code, par="Chef de chantier"):
        if code in self.done(site):
            self._x("DELETE FROM mesures_faites WHERE site=? AND code=? AND jour=?", (site, code, today()))
            self.log(site, par, "mesure_rouverte", code)
            return False
        self._x("INSERT INTO mesures_faites VALUES (?,?,?,?,?)", (site, code, today(), par, now()))
        self.log(site, par, "mesure_faite", code)
        return True

    def done_history(self, site, jours=30):
        start = (datetime.now() - timedelta(days=jours)).date().isoformat()
        return self._all("SELECT jour, COUNT(*) n FROM mesures_faites WHERE site=? AND jour>=? GROUP BY jour",
                         (site, start))

    # ------------------------------------------------------------ validation HSE
    def validation(self, site, jour=None):
        r = self._all("SELECT * FROM validations WHERE site=? AND jour=?", (site, jour or today()))
        if not r:
            return None
        return r[0] | {"codes": json.loads(r[0]["codes"])}

    def validate(self, site, par, commentaire, codes):
        self._x("INSERT OR REPLACE INTO validations VALUES (?,?,?,?,?,?)",
                (site, today(), par, commentaire, json.dumps(codes), now()))
        self.log(site, par, "plan_valide", ", ".join(codes))
        return self.validation(site)

    def unvalidate(self, site, par):
        self._x("DELETE FROM validations WHERE site=? AND jour=?", (site, today()))
        self.log(site, par, "validation_annulee")

    # ------------------------------------------------------------ presque-accidents
    def near_misses(self, site):
        return self._all("SELECT * FROM presque_accidents WHERE site=? ORDER BY date DESC, id DESC", (site,))

    def near_miss(self, nid):
        r = self._all("SELECT * FROM presque_accidents WHERE id=?", (nid,))
        return r[0] if r else None

    def add_near_miss(self, site, d, par="Chef de chantier"):
        cur = self._x("""INSERT INTO presque_accidents (site, date, zone, categorie, description, gravite, source,
            statut, cause, action, mesure, cree_le) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                      (site, d.get("date") or now(), d["zone"], d["categorie"], d["description"],
                       int(d.get("gravite", 2)), d.get("source", "Chef de chantier"), "signale",
                       d.get("cause", ""), d.get("action", ""), d.get("mesure", ""), now()))
        self.log(site, par, "presque_accident_signale", d["description"][:80])
        return self.near_miss(cur.lastrowid)

    def update_near_miss(self, nid, d, par="Responsable HSE"):
        old = self.near_miss(nid)
        if not old:
            return None
        statut = d.get("statut", old["statut"])
        traite = old["traite_le"] or (now() if statut == "traite" else None)
        if statut != "traite":
            traite = None
        self._x("UPDATE presque_accidents SET statut=?, cause=?, action=?, mesure=?, traite_le=? WHERE id=?",
                (statut, d.get("cause", old["cause"]), d.get("action", old["action"]),
                 d.get("mesure", old["mesure"]), traite, nid))
        self.log(old["site"], par, f"presque_accident_{statut}", f"#{nid}")
        return self.near_miss(nid)

    # ------------------------------------------------------------ briefings, constats, alertes
    def briefing_sent(self, site, equipe, canal):
        self._x("INSERT INTO briefings VALUES (?,?,?,?,?)", (site, today(), equipe, canal, now()))
        self.log(site, "Chef de chantier", "briefing_envoye", f"{equipe} · {canal}")

    def briefings(self, site, jour=None):
        if jour:
            return self._all("SELECT * FROM briefings WHERE site=? AND jour=? ORDER BY a DESC", (site, jour))
        return self._all("SELECT * FROM briefings WHERE site=? ORDER BY a DESC", (site,))

    def add_constat(self, site, personnes, avec, sans, source, avec_gilet=0, sans_gilet=0, ms=None):
        self._x("""INSERT INTO constats_ia (site, a, personnes, avec_casque, sans_casque, source, avec_gilet, sans_gilet, ms)
            VALUES (?,?,?,?,?,?,?,?,?)""", (site, now(), personnes, avec, sans, source, avec_gilet, sans_gilet, ms))
        self.log(site, "Analyse IA", "image_analysee",
                 f"{sans} sans casque, {sans_gilet} sans gilet sur {personnes} · image effacée")

    def verify(self, site, point, verdict, par="Chef de chantier"):
        self._x("INSERT OR REPLACE INTO verifications VALUES (?,?,?,?,?)", (site, point, verdict, par, now()))
        self.log(site, par, f"constat_{verdict}", f"point n°{point}")

    def verifications(self, site):
        return {r["point"]: r for r in self._all("SELECT * FROM verifications WHERE site=?", (site,))}

    def add_quiz(self, site, equipe, code, juste):
        self._x("INSERT INTO quiz VALUES (?,?,?,?,?,?)", (site, today(), equipe, code, int(juste), now()))

    def quiz_stats(self, site, jour=None):
        rows = self._all("SELECT juste FROM quiz WHERE site=? AND jour=?", (site, jour or today()))
        return {"reponses": len(rows), "justes": sum(r["juste"] for r in rows)}

    def constats(self, site, limit=20):
        return self._all("SELECT * FROM constats_ia WHERE site=? ORDER BY id DESC LIMIT ?", (site, limit))

    def read(self, aid):
        self._x("INSERT OR IGNORE INTO alertes_lues VALUES (?,?)", (aid, now()))

    def read_ids(self):
        return {r["id"] for r in self._all("SELECT id FROM alertes_lues")}

    # ------------------------------------------------------------ sessions
    def new_session(self, token, email, heures=12):
        self._x("INSERT INTO sessions VALUES (?,?,?,?)",
                (token, email, now(), (datetime.now() + timedelta(hours=heures)).isoformat(timespec="seconds")))

    def session(self, token):
        r = self._all("SELECT * FROM sessions WHERE token=? AND expire_le>?", (token or "", now()))
        return r[0] if r else None

    def end_session(self, token):
        self._x("DELETE FROM sessions WHERE token=?", (token or "",))

    # ------------------------------------------------------------ chantiers créés
    def save_site(self, sid, data):
        self._x("INSERT OR REPLACE INTO chantiers VALUES (?,?,?)", (sid, json.dumps(data), now()))

    def custom_sites(self):
        return {r["id"]: json.loads(r["data"]) for r in self._all("SELECT * FROM chantiers ORDER BY cree_le")}

    # ------------------------------------------------------------ données de démonstration
    def _seed(self):
        if self._all("SELECT id FROM presque_accidents LIMIT 1"):
            return
        d = lambda j, h=9: (datetime.now() - timedelta(days=j)).replace(hour=h, minute=20, second=0).isoformat()  # noqa: E731
        demo = [
            ("al-amal", d(1, 10), "gros_oeuvre", "Chute d'objet", "Un serre-joint est tombé du R+4 près de l'accès sud.",
             3, "Chef de chantier", "analyse", "Pas de plinthe sur l'échafaudage façade sud.", "Poser les plinthes.", "O1"),
            ("al-amal", d(3, 15), "levage_grue", "Charge en mouvement",
             "Un ouvrier est passé sous une palette de parpaings en cours de levage.", 4, "Caméra CAM_GRUE",
             "traite", "Zone de levage non balisée ce jour-là.", "Rubalise + chef de manœuvre posté.", "L1"),
            ("al-amal", d(5, 8), "general", "Électrique", "Rallonge écrasée par une brouette dans l'allée principale.",
             2, "Ouvrier", "traite", "Câble au sol dans le passage.", "Câble passé en aérien.", "C2"),
            ("al-amal", d(0, 8), "gros_oeuvre", "Chute de hauteur",
             "Un coffreur a posé le pied au bord de la trémie du R+2, non couverte.", 4, "Chef d'équipe", "signale",
             "", "", "H1"),
            ("anfa-parking", d(2, 11), "fouilles", "Éboulement", "Petit éboulement de terre en tête de talus nord.",
             4, "Drone DRONE_01", "analyse", "Talus trop raide après la pluie.", "Retaluter ou blinder.", "F1"),
            ("anfa-parking", d(4, 14), "general", "Engin", "La pelle a reculé à moins de 2 m d'un piéton sur la rampe.",
             4, "Caméra CAM_RAMPE", "signale", "", "", "E2"),
        ]
        for site, date, zone, cat, desc, g, src, statut, cause, action, mesure in demo:
            traite = (datetime.fromisoformat(date) + timedelta(hours=26)).isoformat() if statut == "traite" else None
            self._x("""INSERT INTO presque_accidents (site, date, zone, categorie, description, gravite, source, statut,
                cause, action, mesure, cree_le, traite_le) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (site, date, zone, cat, desc, g, src, statut, cause, action, mesure, date, traite))
        for j, codes in ((1, ["H1", "L1", "G1", "G4", "H3"]), (2, ["L1", "G4", "H9"]), (3, ["H1", "G4", "L5", "G1"])):
            jour = (datetime.now() - timedelta(days=j)).date().isoformat()
            for c in codes:
                self._x("INSERT OR IGNORE INTO mesures_faites VALUES (?,?,?,?,?)",
                        ("al-amal", c, jour, "Chef de chantier", jour + "T09:00:00"))
            self._x("INSERT INTO briefings VALUES (?,?,?,?,?)", ("al-amal", jour, "tous", "lecture", jour + "T07:35:00"))
