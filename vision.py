"""SafeAI : détection visuelle expérimentale, indépendante du score CSV."""
import io
import math
import os
import tempfile
from urllib.request import urlopen

from PIL import Image, ImageDraw, ImageOps, UnidentifiedImageError

MODEL_ID = "mobilescaffoldingcheck/6"
SAMPLE = "https://source.roboflow.com/R1OvQGm0RCEm6241UyAW/01RJdevg3dFKk6IWVWNV/thumb.jpg"
MODEL_PAGE = "https://universe.roboflow.com/combinedmobilescaffolding/mobilescaffoldingcheck/model/6"
MAX_IMAGE = 8_000_000
MAX_VIDEO = 24_000_000
LIMIT = 0.40  # Démo uniquement ; non calibré sur le terrain.


def sample_bytes():
    with urlopen(SAMPLE, timeout=8) as resp:
        data = resp.read(MAX_IMAGE + 1)
    return data


def open_image(data):
    if not data or len(data) > MAX_IMAGE:
        raise ValueError("Image vide ou supérieure à 8 Mo.")
    try:
        with Image.open(io.BytesIO(data)) as img:
            if img.format not in {"JPEG", "PNG", "WEBP"} or img.width * img.height > 22_000_000:
                raise ValueError("Choisis une image JPG, PNG ou WEBP de taille raisonnable.")
            img = ImageOps.exif_transpose(img).convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as err:
        raise ValueError("Cette image ne peut pas être lue.") from err
    img.thumbnail((1600, 1600))
    return img


def extract_frame(data, seconds, suffix):
    if not data or len(data) > MAX_VIDEO:
        raise ValueError("Vidéo vide ou supérieure à 24 Mo.")
    if suffix not in {".mp4", ".mov", ".webm"} or not math.isfinite(seconds) or seconds < 0:
        raise ValueError("Format ou instant vidéo non pris en charge.")
    import cv2
    with tempfile.TemporaryDirectory(prefix="safeai-video-") as tmp:
        path = os.path.join(tmp, "clip" + suffix)
        with open(path, "wb") as f:
            f.write(data)
        capture = cv2.VideoCapture(path)
        try:
            fps = capture.get(cv2.CAP_PROP_FPS)
            count = capture.get(cv2.CAP_PROP_FRAME_COUNT)
            if fps > 0 and count > 0 and seconds * fps >= count:
                raise ValueError("Cet instant dépasse la durée de la vidéo.")
            capture.set(cv2.CAP_PROP_POS_MSEC, seconds * 1000)
            ok, frame = capture.read()
            if not ok:
                raise ValueError("Image introuvable à cet instant. Essaie 0 seconde ou un autre MP4.")
            return Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        finally:
            capture.release()


def boxes(reply, w, h):
    if not isinstance(reply, dict) or not isinstance(reply.get("predictions"), list):
        raise ValueError("Réponse du modèle illisible ; aucune conclusion.")
    meta = reply.get("image")
    if not isinstance(meta, dict):
        meta = {}
    try:
        mw, mh = float(meta.get("width", w)), float(meta.get("height", h))
        if not all(math.isfinite(v) and v > 0 for v in (mw, mh)):
            raise ValueError()
    except (TypeError, ValueError):
        raise ValueError("Dimensions de la réponse non valides.")
    answer = []
    for p in reply["predictions"]:
        if not isinstance(p, dict):
            continue
        label = str(p.get("class", "")).casefold().replace("_", " ").replace("-", " ")
        if " ".join(label.split()) != "missing guardrail":
            continue
        try:
            score, x, y, width, height = (float(p[k]) for k in ("confidence", "x", "y", "width", "height"))
            if not all(map(math.isfinite, (score, x, y, width, height))) or not LIMIT <= score <= 1:
                continue
        except (KeyError, TypeError, ValueError):
            continue
        b = (max(0, (x-width/2)*w/mw), max(0, (y-height/2)*h/mh),
             min(w-1, (x+width/2)*w/mw), min(h-1, (y+height/2)*h/mh))
        if b[0] < b[2] and b[1] < b[3]:
            answer.append((b, score))
    return sorted(answer, key=lambda item: item[1], reverse=True)


def annotate(img, predictions):
    out = img.copy()
    draw = ImageDraw.Draw(out)
    for b, score in predictions:
        draw.rectangle(b, outline="#f43f36", width=max(3, img.width//200))
        x, y = b[0], max(0, b[1]-18)
        draw.rectangle((x, y, min(img.width-1, x+74), y+16), fill="#81211d")
        draw.text((x+4, y+2), f"A verifier", fill="white")
    return out


def run_model(img, cloud=False, secret=None):
    from inference_sdk import InferenceConfiguration, InferenceHTTPClient
    endpoint = "http://127.0.0.1:9001"
    if cloud:
        if os.getenv("SAFEAI_ALLOW_CLOUD") != "1" or not secret:
            raise ValueError("Le cloud n'est pas activé sur ce serveur.")
        endpoint = "https://serverless.roboflow.com"
    with tempfile.TemporaryDirectory(prefix="safeai-vision-") as tmp:
        path = os.path.join(tmp, "frame.jpg")
        clean = img.convert("RGB")
        clean.thumbnail((1600, 1600))
        clean.save(path, quality=93)
        client = InferenceHTTPClient(api_url=endpoint, api_key=secret or None)
        client = client.configure(InferenceConfiguration(
            api_key_transport="header", confidence_threshold=LIMIT, disable_active_learning=True
        ))
        return boxes(client.infer(path, model_id=MODEL_ID), clean.width, clean.height)


def vision_tab(st):
    st.header("Vision : repérer un garde-corps manquant")
    st.caption("Prototype expérimental. Un seul risque, sur un échafaudage mobile. "
               "Aucune décision de sécurité ni alerte terrain automatique.")
    source = st.radio("Image à analyser", ["Exemple public", "Ma photo", "Une image de ma vidéo"], horizontal=True)
    media = None
    seconds = 0.0
    if source == "Exemple public":
        st.markdown(f"Pas besoin de vidéo : vous pouvez essayer une [image publique du jeu d'essai]({MODEL_PAGE}). "
                    "Elle n'est pas un test indépendant du modèle.")
    elif source == "Ma photo":
        media = st.file_uploader("Photo (JPG, PNG ou WEBP)", type=["jpg", "jpeg", "png", "webp"], key="vision_photo")
    else:
        media = st.file_uploader("Courte vidéo (MP4, MOV, WEBM), 24 Mo max", type=["mp4", "mov", "webm"], key="vision_clip")
        seconds = st.number_input("Seconde à analyser", min_value=0.0, max_value=300.0, value=0.0, step=0.5)
        st.caption("Le prototype analyse une image au moment choisi, pas toutes les secondes de la vidéo.")
    cloud_allowed = os.getenv("SAFEAI_ALLOW_CLOUD") == "1"
    cloud = st.toggle("Utiliser Roboflow Cloud (optionnel)", value=False) if cloud_allowed else False
    key = os.getenv("ROBOFLOW_API_KEY")
    agree = False
    if cloud:
        agree = st.checkbox("J'autorise l'envoi de cette image à Roboflow et j'ai vérifié mon quota sans frais.")
        st.caption("Un clic envoie une seule image, pas la vidéo complète.")
    else:
        st.caption("Mode local : nécessite Roboflow Inference Server sur ce PC (port 9001). "
                   "L'image n'est pas envoyée au cloud par SafeAI.")
    if not st.button("Analyser l'image", type="primary", key="vision_analyze",
                     disabled=(source != "Exemple public" and media is None) or (cloud and (not agree or not key))):
        return
    try:
        if source == "Exemple public":
            img = open_image(sample_bytes())
        elif source == "Ma photo":
            img = open_image(media.getvalue())
        else:
            img = extract_frame(media.getvalue(), seconds, os.path.splitext(media.name.lower())[1])
            img.thumbnail((1600, 1600))
    except (OSError, ValueError, ImportError) as err:
        st.error(str(err) if isinstance(err, ValueError) else
                 "Image ou vidéo inaccessible. Vérifie le fichier, la connexion ou les dépendances vidéo.")
        return
    st.image(img, caption="Image analysée", width=600)
    try:
        with st.spinner("Analyse de l'image…"):
            detections = run_model(img, cloud, key)
    except (ImportError, ModuleNotFoundError):
        st.error("Connecteur manquant : installe requirements-vision.txt, puis relance SafeAI.")
        return
    except Exception:
        st.error("Analyse indisponible : vérifie que le moteur est démarré et que ce modèle y est accessible. "
                 "Aucun résultat n'a été produit.")
        return
    if detections:
        st.warning(f"{len(detections)} zone(s) à vérifier : garde-corps potentiellement manquant.")
        st.image(annotate(img, detections), caption="Repères proposés par le modèle", width=600)
    else:
        st.info("Aucun garde-corps manquant détecté sur cette image. Ce résultat ne signifie pas que la zone est sûre.")
