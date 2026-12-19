"""
SafeAI : contrôle du port du casque sur une photo de chantier (YOLOv8).

Modèle public : keremberke/yolov8n-hard-hat-detection (Hugging Face),
classes « Hardhat » et « NO-Hardhat », mAP@0.5 = 0.836 annoncé par l'auteur
sur son jeu de validation. Ce n'est pas une mesure faite sur des chantiers
marocains : le résultat doit être vérifié par le chef de chantier.

Les poids sont téléchargés une fois depuis Hugging Face, puis l'analyse
tourne en local : l'image n'est envoyée à aucun service.
"""
from dataclasses import dataclass

from PIL import Image, ImageDraw

PPE_REPO = "keremberke/yolov8n-hard-hat-detection"
PPE_FILE = "best.pt"
CONF = 0.35
OK_LABELS = {"hardhat", "helmet", "hard_hat"}
MISSING_LABELS = {"no-hardhat", "no_hardhat", "no-helmet", "no_helmet", "head"}


@dataclass
class Detection:
    label: str
    conf: float
    box: tuple  # x1, y1, x2, y2
    missing: bool


_MODEL = None


def load_model():
    """Charge le modèle une seule fois (téléchargement au premier appel)."""
    global _MODEL
    if _MODEL is None:
        from huggingface_hub import hf_hub_download
        from ultralytics import YOLO
        _MODEL = YOLO(hf_hub_download(PPE_REPO, PPE_FILE))
    return _MODEL


def parse(names, boxes):
    """Transforme la sortie YOLO (noms de classes + boîtes) en détections lisibles."""
    out = []
    for cls, conf, xyxy in boxes:
        label = str(names[int(cls)])
        key = label.lower()
        if key not in OK_LABELS | MISSING_LABELS or conf < CONF:
            continue
        out.append(Detection(label, float(conf), tuple(float(v) for v in xyxy), key in MISSING_LABELS))
    return out


def detect(img: Image.Image, model=None):
    model = model or load_model()
    res = model.predict(img, conf=CONF, verbose=False)[0]
    b = res.boxes
    rows = zip(b.cls.tolist(), b.conf.tolist(), b.xyxy.tolist())
    return parse(res.names, rows)


def summary(dets):
    ok = sum(not d.missing for d in dets)
    ko = sum(d.missing for d in dets)
    total = ok + ko
    return {"avec_casque": ok, "sans_casque": ko, "taux_conformite": (ok / total) if total else None}


def annotate(img: Image.Image, dets):
    out = img.copy()
    draw = ImageDraw.Draw(out)
    w = max(2, img.width // 300)
    for d in dets:
        color = (227, 6, 19) if d.missing else (36, 87, 214)
        draw.rectangle(d.box, outline=color, width=w)
        tag = f"{'SANS CASQUE' if d.missing else 'Casque'} {d.conf:.0%}"
        x, y = d.box[0], max(0, d.box[1] - 16)
        draw.rectangle((x, y, x + 8 * len(tag), y + 16), fill=color)
        draw.text((x + 3, y + 2), tag, fill="white")
    return out
