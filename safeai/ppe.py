"""
SafeAI · contrôle des EPI sur une image de chantier (YOLOv8) : personnes, casques, gilets.

Modèle par défaut : killuminati1/construction-ppe-yolov8 (Hugging Face, licence Apache-2.0),
19 classes dont Worker, Hard_hat, No-Helmet, Vest, No-Vest. Son auteur annonce mAP@0.5 ≈ 0,76,
précision ≈ 0,81 et rappel ≈ 0,72 sur son propre jeu de validation (~13 000 images).
Repli : keremberke/yolov8n-hard-hat-detection (casques seulement, mAP@0.5 = 0,836 annoncé).
Autre modèle : variable SAFEAI_PPE_REPO (dépôt Hugging Face) et SAFEAI_PPE_FILE (fichier .pt).

Ce ne sont pas des mesures faites sur des chantiers marocains : le détecteur signale, il ne
certifie pas (une boîte autour d'un casque ne prouve pas qu'il est attaché). Le chef valide
chaque constat. Les poids sont téléchargés une fois, puis l'analyse tourne en local :
l'image n'est envoyée à aucun service.
"""
import os
import time
from dataclasses import dataclass

from PIL import Image, ImageDraw

PPE_REPO = os.getenv("SAFEAI_PPE_REPO", "killuminati1/construction-ppe-yolov8")
PPE_FILE = os.getenv("SAFEAI_PPE_FILE", "best.pt")
FALLBACK = ("keremberke/yolov8n-hard-hat-detection", "best.pt")
CONF = 0.35

# nom de classe (en minuscules) -> type de détection
KINDS = {
    "hardhat": "casque", "helmet": "casque", "hard_hat": "casque", "hard-hat": "casque",
    "no-hardhat": "sans_casque", "no_hardhat": "sans_casque", "no-helmet": "sans_casque", "no_helmet": "sans_casque",
    "head": "sans_casque",
    "vest": "gilet", "safety vest": "gilet", "safety-vest": "gilet",
    "no-vest": "sans_gilet", "no_vest": "sans_gilet", "no-safety vest": "sans_gilet",
    "worker": "personne", "person": "personne",
}
LABEL_FR = {"casque": "Casque", "sans_casque": "SANS CASQUE", "gilet": "Gilet", "sans_gilet": "SANS GILET",
            "personne": "Personne"}


@dataclass
class Detection:
    label: str
    conf: float
    box: tuple  # x1, y1, x2, y2
    missing: bool
    kind: str = "casque"


_MODEL = {}


def _weights(repo, fichier):
    from huggingface_hub import hf_hub_download
    try:
        return hf_hub_download(repo, fichier)
    except Exception:
        from huggingface_hub import list_repo_files
        pts = [f for f in list_repo_files(repo) if f.endswith(".pt")]
        if not pts:
            raise
        return hf_hub_download(repo, pts[0])


def load_model():
    """Charge le modèle une seule fois (téléchargement au premier appel), avec un modèle de repli."""
    if "m" not in _MODEL:
        from ultralytics import YOLO
        try:
            path, repo = _weights(PPE_REPO, PPE_FILE), PPE_REPO
        except Exception:
            path, repo = _weights(*FALLBACK), FALLBACK[0]
        _MODEL.update(m=YOLO(path), repo=repo)
    return _MODEL["m"]


def model_name():
    return _MODEL.get("repo", PPE_REPO)


def parse(names, boxes):
    """Transforme la sortie YOLO (noms de classes + boîtes) en détections lisibles."""
    out = []
    for cls, conf, xyxy in boxes:
        label = str(names[int(cls)])
        kind = KINDS.get(label.lower())
        if kind is None or conf < CONF:
            continue
        out.append(Detection(label, float(conf), tuple(float(v) for v in xyxy), kind.startswith("sans_"), kind))
    return out


def detect(img: Image.Image, model=None):
    """Détections sur une image. Renvoie aussi le temps de calcul (une alerte en retard est une alerte manquée)."""
    model = model or load_model()
    res = model.predict(img, conf=CONF, verbose=False)[0]
    b = res.boxes
    rows = zip(b.cls.tolist(), b.conf.tolist(), b.xyxy.tolist())
    return parse(res.names, rows)


def summary(dets):
    n = {k: sum(d.kind == k for d in dets) for k in ("casque", "sans_casque", "gilet", "sans_gilet", "personne")}
    total = n["casque"] + n["sans_casque"]
    return {"avec_casque": n["casque"], "sans_casque": n["sans_casque"], "avec_gilet": n["gilet"],
            "sans_gilet": n["sans_gilet"],
            "personnes": max(n["personne"], total, n["gilet"] + n["sans_gilet"]),
            "taux_conformite": (n["casque"] / total) if total else None}


def timed_detect(img: Image.Image):
    t0 = time.perf_counter()
    dets = detect(img)
    return dets, round((time.perf_counter() - t0) * 1000)


def annotate(img: Image.Image, dets):
    out = img.copy()
    draw = ImageDraw.Draw(out)
    w = max(2, img.width // 300)
    for d in dets:
        color = (227, 6, 19) if d.missing else (150, 150, 150) if d.kind == "personne" else (36, 87, 214)
        draw.rectangle(d.box, outline=color, width=w)
        tag = f"{LABEL_FR.get(d.kind, d.label)} {d.conf:.0%}"
        x, y = d.box[0], max(0, d.box[1] - 16)
        draw.rectangle((x, y, x + 8 * len(tag), y + 16), fill=color)
        draw.text((x + 3, y + 2), tag, fill="white")
    return out
