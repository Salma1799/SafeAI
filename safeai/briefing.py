"""
SafeAI · briefing du matin.

Le briefing reprend les mesures du plan du jour **validées par le chef de chantier**
et les dit avec des mots simples, à l'oral. Chaque équipe reçoit seulement les consignes
qui la concernent, et chaque consigne a une **question de vérification** : on demande à
un ouvrier de répondre, pour être sûr que la consigne est comprise.

Fonctionnement hors ligne par défaut : les phrases sont fixes et relues.

Option IA générative (sur le PC du chantier) : si `SAFEAI_LLM_URL` pointe vers un serveur
Ollama local, SafeAI lui donne les mesures validées et leurs règles (et rien d'autre) et lui
demande une version plus naturelle. Si le serveur ne répond pas, ou si sa réponse n'est pas
exploitable, on garde les phrases fixes. Les alertes urgentes utilisent toujours un texte fixe,
jamais un texte généré.
"""
import json
import os
from urllib.request import Request, urlopen

from safeai.prevention import CODES, EQUIPES

# Consigne orale, courte, à dire à l'équipe.
CONSIGNES = {
    "H1": "Un trou dans la dalle ? On le couvre avec des planches fixées et on pose le panneau. On ne passe pas à côté sans le signaler.",
    "H2": "On ne s'approche pas du bord de la dalle tant que le garde-corps n'est pas posé.",
    "H3": "Avant de monter sur l'échafaudage, on regarde le garde-corps, les plinthes et les attaches.",
    "H4": "Près du vide, le harnais est accroché à un point d'ancrage. Toujours.",
    "H5": "Les filets sous la zone de travail en hauteur doivent être en place et tendus.",
    "H6": "L'échelle est attachée, en bon état, et dépasse d'un mètre au-dessus du palier.",
    "H9": "On ne monte pas sur un échafaudage sans sa fiche de réception affichée.",
    "L1": "On ne passe jamais sous la charge de la grue. La zone est balisée pendant le levage.",
    "L2": "Si le vent dépasse le seuil, la grue s'arrête. On ne lève pas.",
    "L3": "Un seul chef de manœuvre parle au grutier.",
    "L4": "La grue et les élingues ont leur contrôle par l'organisme agréé. Le rapport est disponible.",
    "L5": "Chaque matin, le grutier contrôle les élingues, le crochet et les manilles avant de travailler.",
    "L6": "L'anémomètre marche et le seuil d'arrêt est écrit dans la cabine.",
    "L8": "Charge lourde ou inhabituelle : un plan de levage écrit avant de la lever.",
    "O1": "On ne pose pas de matériaux près du bord, et les plinthes sont en place.",
    "B1": "Avant de décoffrer, on vérifie que les banches et les étais tiennent.",
    "B2": "Les fers en attente ont leurs capuchons.",
    "F1": "On ne descend pas dans une fouille profonde sans blindage ou talus correct.",
    "F2": "Le bord de la fouille est fermé par un garde-corps. On ne s'en approche pas.",
    "F3": "On descend et on remonte de la fouille uniquement par l'échelle fixée.",
    "F4": "La terre et les engins restent à plus d'un mètre du bord de la fouille.",
    "F5": "Avant de creuser, on regarde le plan des réseaux enterrés : électricité, gaz, eau.",
    "F6": "Après la pluie, on contrôle les parois et on pompe l'eau avant de descendre.",
    "E1": "Les engins ont leur chemin, les piétons ont le leur. On ne les mélange pas.",
    "E2": "Quand un engin recule, un signaleur guide. Gilet haute visibilité pour tout le monde.",
    "E3": "Chaque matin, le conducteur vérifie freins, alarme de recul et rétroviseurs.",
    "G1": "Casque, chaussures de sécurité et gilet, toute la journée.",
    "G2": "Chaque nouveau reçoit l'accueil sécurité et ses EPI avant de commencer.",
    "G3": "Toutes les équipes et les sous-traitants connaissent le plan du jour.",
    "G4": "Cinq minutes de briefing chaque matin, avec une question pour vérifier.",
    "G5": "Si quelque chose a failli arriver, on le dit au chef. Ce n'est pas pour punir, c'est pour corriger.",
    "G6": "Un audit HSE est prévu : on corrige les écarts déjà relevés.",
    "S1": "La trousse de secours est en place, le secouriste est connu et le numéro d'urgence est affiché.",
    "S2": "Un extincteur près des armoires électriques et des postes de soudure.",
    "S3": "Eau potable, toilettes et vestiaires propres et en nombre suffisant.",
    "A2": "Pendant les découpes, on arrose et on porte le masque FFP2.",
    "C1": "Il fait chaud : de l'eau chaque heure, des pauses à l'ombre, les travaux lourds le matin.",
    "C2": "L'armoire électrique a son différentiel et les câbles sont protégés ou en hauteur.",
    "C4": "On ne branche rien soi-même : seul l'électricien habilité fait les raccordements.",
    "C3": "La nuit, les zones de travail et de passage sont éclairées.",
    "N1": "La nuit : gilet classe 3 et lampe frontale.",
}

# Questions de vérification écrites à la main pour les consignes les plus fréquentes.
# (question, réponses possibles, index de la bonne réponse)
QUESTIONS = {
    "H1": ("Tu vois un trou dans la dalle sans couvercle. Que fais-tu ?",
           ["Je le contourne et je continue", "Je le couvre ou je le signale tout de suite au chef", "J'attends la fin de la journée"], 1),
    "L1": ("La grue lève une palette au-dessus du passage. Tu peux passer dessous ?",
           ["Oui, si je vais vite", "Non, jamais sous une charge", "Oui, avec un casque"], 1),
    "G1": ("Quels équipements portes-tu toute la journée ?",
           ["Seulement le casque", "Casque, chaussures de sécurité et gilet", "Rien quand il fait chaud"], 1),
    "H3": ("Avant de monter sur l'échafaudage, que regardes-tu ?",
           ["Le garde-corps, les plinthes et les attaches", "Rien, il a été monté hier", "Seulement l'échelle"], 0),
    "L2": ("Le vent est très fort. Que fait la grue ?",
           ["Elle continue plus doucement", "Elle s'arrête si le seuil est dépassé", "Elle lève seulement les petites charges"], 1),
    "E1": ("Où marches-tu quand les camions manœuvrent ?",
           ["Sur le chemin des piétons", "Sur la piste des engins, c'est plus court", "Derrière le camion"], 0),
    "F2": ("Le bord de la fouille n'a pas de garde-corps. Que fais-tu ?",
           ["Je reste loin et je préviens le chef", "Je regarde en bas pour vérifier", "Je saute pour descendre"], 0),
    "C1": ("Il fait 38 °C. Que fais-tu ?",
           ["Je bois de l'eau chaque heure et je fais des pauses à l'ombre", "Je retire mon casque", "Je travaille plus vite pour finir"], 0),
    "C2": ("Une rallonge est écrasée dans le passage. Que fais-tu ?",
           ["Je la répare moi-même", "Je préviens l'électricien habilité", "Je la laisse"], 1),
    "G4": ("À quoi sert le briefing du matin ?",
           ["À connaître les dangers et les mesures du jour", "À noter les retards", "À rien"], 0),
}

FAMILLES_RISQUE = ["Chute de hauteur", "Chute de charge", "Heurt par engin", "Électrisation", "Ensevelissement",
                   "Coup de chaleur", "Blessure à la tête et aux pieds"]

OUVERTURE = "Bonjour à tous. Voici les consignes de sécurité d'aujourd'hui :"
CHALEUR = "Il va faire chaud ({t} °C) : buvez de l'eau chaque heure."
GRUE = "Personne ne passe sous la charge de la grue."
CLOTURE = "Casque et gilet toute la journée. Si vous voyez un danger, dites-le au chef. On rentre tous à la maison ce soir."

assert set(CONSIGNES) == set(CODES), "chaque mesure du référentiel doit avoir sa consigne orale"


def question(code: str) -> dict:
    """Question de vérification : écrite à la main si elle existe, sinon « contre quoi cette consigne nous protège »."""
    if code in QUESTIONS:
        q, choix, ok = QUESTIONS[code]
        return {"question": q, "choix": choix, "bonne": ok}
    vrai = CODES[code].risque
    autres = [r for r in FAMILLES_RISQUE if r != vrai][:2]
    pos = sum(map(ord, code)) % 3  # position stable, pas toujours la première
    choix = autres[:pos] + [vrai] + autres[pos:]
    return {"question": f"« {CONSIGNES[code]} » Cette consigne nous protège surtout de quoi ?", "choix": choix, "bonne": pos}


def consigne(code: str) -> dict:
    return {"code": code, "texte": CONSIGNES[code], "verification": question(code)}


def _equipes_du_jour(codes):
    vues = []
    for c in codes:
        for e in CODES[c].equipes:
            if e != "tous" and e not in vues:
                vues.append(e)
    return vues


def briefing_du_matin(site, codes: list[str]) -> dict:
    """Briefing du jour : texte commun + une version par équipe (seulement les consignes qui la concernent)."""
    corps = [consigne(c) for c in codes]
    extra = []
    if site.temp_max >= 32:
        extra.append(CHALEUR.format(t=round(site.temp_max)))
    if "levage_grue" in site.phases and "L1" not in codes:
        extra.append(GRUE)

    def texte(items):
        lignes = [OUVERTURE] + [f"{n}. {it['texte']}" for n, it in enumerate(items, 1)] + extra
        return "\n".join(lignes + [CLOTURE])

    equipes = []
    for e in _equipes_du_jour(codes):
        mine = [consigne(c) for c in codes if e in CODES[c].equipes or "tous" in CODES[c].equipes]
        equipes.append({"id": e, "nom": EQUIPES[e], "consignes": mine, "texte": texte(mine)})
    return {"consignes": corps, "texte": texte(corps), "equipes": equipes, "source": "phrases fixes relues (hors ligne)"}


def contexte_regles(codes: list[str]) -> str:
    """Les mesures validées et leurs règles, seule source donnée au modèle de langue."""
    out = []
    for c in codes:
        m = CODES[c]
        out.append(f"- [{c}] {m.mesure} (risque : {m.risque} ; {'obligatoire' if m.obligatoire else 'recommandé'} ; "
                   f"{m.reference}). Consigne validée : {CONSIGNES[c]}")
    return "\n".join(out)


def ameliorer_avec_llm(site, codes: list[str], timeout: float = 20.0) -> str | None:
    """Version plus naturelle du briefing par un modèle de langue local (Ollama). None si indisponible."""
    url = os.getenv("SAFEAI_LLM_URL")
    if not url or not codes or not url.startswith(("http://", "https://")):
        return None
    prompt = ("Tu es l'assistant sécurité d'un chantier au Maroc. Écris un briefing oral en français très simple, "
              "6 phrases au plus, uniquement à partir de ces mesures validées, sans rien ajouter :\n"
              f"{contexte_regles(codes)}\nChantier : {site.nom}.")
    body = json.dumps({"model": os.getenv("SAFEAI_LLM_MODEL", "llama3.2"), "prompt": prompt,
                       "stream": False, "options": {"temperature": 0.2}}).encode()
    try:
        req = Request(url.rstrip("/") + "/api/generate", data=body,  # noqa: S310 (schéma http(s) vérifié)
                      headers={"Content-Type": "application/json"})
        with urlopen(req, timeout=timeout) as r:  # noqa: S310 (URL locale choisie par l'administrateur)
            txt = (json.loads(r.read()).get("response") or "").strip()
    except Exception:
        return None
    return txt if 20 <= len(txt) <= 1500 else None
