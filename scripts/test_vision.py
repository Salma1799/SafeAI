"""
Tester le modèle de vision (personnes, casques, gilets) sur des images, en dehors de l'interface.

    pip install -r requirements-vision.txt
    python scripts/test_vision.py                    # photo de démo
    python scripts/test_vision.py photo1.jpg dossier/ # vos photos de chantier

Le premier lancement télécharge les poids depuis Hugging Face (Internet requis une fois),
ensuite tout tourne en local. Pour chaque image : détections, temps de calcul, et une copie
annotée dans data/vision_test/ (à effacer après le test : ce sont vos images).
"""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PIL import Image  # noqa: E402

from safeai import ppe  # noqa: E402


def images(args):
    if not args:
        yield ROOT / "assets" / "demo_chantier.png"
        return
    for a in map(Path, args):
        if a.is_dir():
            yield from sorted(p for p in a.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png"})
        else:
            yield a


def main():
    out = ROOT / "data" / "vision_test"
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    ppe.load_model()
    print(f"Modèle : {ppe.model_name()} (chargé en {time.perf_counter() - t0:.1f} s)\n")
    total = {"sans_casque": 0, "sans_gilet": 0, "personnes": 0}
    for path in images(sys.argv[1:]):
        img = Image.open(path).convert("RGB")
        img.thumbnail((1400, 1400))
        dets, ms = ppe.timed_detect(img)
        s = ppe.summary(dets)
        for k in total:
            total[k] += s[k]
        ppe.annotate(img, dets).save(out / f"{path.stem}_annote.jpg", quality=85)
        print(f"{path.name}: {s['personnes']} personne(s), {s['sans_casque']} sans casque, {s['sans_gilet']} sans gilet "
              f"· {ms} ms")
        for d in dets:
            print(f"   - {d.label:<12} {d.conf:.0%}")
    print(f"\nTotal : {total} · images annotées dans {out}")
    print("Rappel : le détecteur signale, il ne certifie pas. Comparez avec ce que vous voyez sur les photos.")


if __name__ == "__main__":
    main()
