"""
SafeAI · briefing du matin en Darija.

Chaque mesure du référentiel a une consigne courte en Darija, écrite deux fois :
en lettres latines (comme on l'écrit sur WhatsApp) et en lettres arabes. Le briefing
du jour assemble les consignes des mesures du jour, par équipe.

Fonctionnement hors ligne par défaut : les phrases sont fixes et relues, donc le
briefing est prêt en moins d'une seconde, sans internet.

Option LLM (sur le PC du chantier) : si `SAFEAI_LLM_URL` pointe vers un serveur Ollama
local (ex. http://127.0.0.1:11434) qui sert un modèle Darija comme Atlas-Chat
(MBZUAI-Paris), SafeAI lui donne les règles des mesures du jour (RAG sur le référentiel)
et lui demande une version plus naturelle. Si le serveur ne répond pas, ou si sa réponse
n'est pas exploitable, on garde les phrases fixes : le briefing ne dépend jamais du LLM.

Les phrases doivent être relues par un locuteur natif sur le chantier pilote.
"""
import json
import os
from urllib.request import Request, urlopen

from safeai.prevention import CODES, EQUIPES

# code -> (latin, arabe)
CONSIGNES = {
    "H1": ("Ghattiw ga3 t-tqoub f d-dalle b l-lwa7 mqaddin, w 7ettu l-panneau.",
           "غطّيو كاع التقوب فالدال باللوح مقادّين، وحطّو البانو."),
    "H2": ("Ma tqerrbuch l-7arf d d-dalle 7ta ykun l-garde-corps m7tout.",
           "ما تقرّبوش لحرف ديال الدال حتى يكون الكارد كور محطوط."),
    "H3": ("Qbel ma ttel3o l-l-échafaudage, chofo l-garde-corps, l-plinthes w l-attaches.",
           "قبل ما تطلعو للشافوداج، شوفو الكارد كور، البلانت والربطات."),
    "H4": ("Ila khddemti 7da l-khawi, 3elleq l-harnais f point d'ancrage.",
           "إلا خدّمتي حدا الخاوي، علّق الهارنيس فبوان دانكراج."),
    "H5": ("L-filets t7t l-khedma f l-3lu khasshom ykuno m7toutin w mchdudin.",
           "الفيليات تحت الخدمة فالعلو خاصهم يكونو محطوطين ومشدودين."),
    "H6": ("S-sellum khasso ykun mrbbout w ytl3 metro fo9 l-7arf.",
           "السلّوم خاصو يكون مربوط ويطلع ميترو فوق الحرف."),
    "H9": ("Ma ttel3ouch l-chi échafaudage ma fihch l-fiche d réception.",
           "ما تطلعوش لشي شافوداج ما فيهش الفيش ديال الريسيبسيون."),
    "L1": ("Ma tdouzouch t7t l-grue. Z-zone msddouda melli kayrf3 l-charge.",
           "ما تدوزوش تحت الكرو. الزون مسدودة ملّي كيرفع الشارج."),
    "L2": ("Ila tl3 r-ri7 bzzaf, l-grue kat7bes. Ma kanrf3ouch.",
           "إلا طلع الريح بزاف، الكرو كتحبس. ما كنرفعوش."),
    "L3": ("Ghir chef de manœuvre wa7ed li kayhder m3a l-grutier.",
           "غير شاف دو مانوفر واحد اللي كيهضر مع الكروتيي."),
    "L4": ("L-grue w l-élingues khasshom l-contrôle d l-organisme. Chofo l-rapport.",
           "الكرو والإيلانك خاصهم الكونترول ديال المنظمة. شوفو الرابور."),
    "L5": ("Kol sba7, chof l-élingues, l-crochet w l-manilles qbel l-khedma.",
           "كل صباح، شوف الإيلانك، الكروشي والمانيي قبل الخدمة."),
    "L6": ("L-anémomètre khddam? Chof s-seuil mktoub f l-cabine.",
           "لانيموميتر خدّام؟ شوف السوي مكتوب فالكابين."),
    "L8": ("L-charge t9ila: kayn plan de levage mktoub qbel ma nrf3ouha.",
           "الشارج تقيلة: كاين بلان دو لوفاج مكتوب قبل ما نرفعوها."),
    "O1": ("Ma t7ettouch l-mwad 7da l-7arf, w l-plinthes khasshom ykuno.",
           "ما تحطّوش المواد حدا الحرف، والبلانت خاصهم يكونو."),
    "B1": ("Qbel ma t7eyyed l-coffrage, chof wach l-banches w l-étais tabtin.",
           "قبل ما تحيّد الكوفراج، شوف واش البانش والإيطي ثابتين."),
    "B2": ("7ettu l-capuchons 3la l-7did li tal3.",
           "حطّو الكابوشون على الحديد اللي طالع."),
    "F1": ("Ma tnzlouch l-fouille ila ma kanch l-blindage wla t-talus mzyan.",
           "ما تنزلوش للفوي إلا ما كانش البلانداج ولا التالوس مزيان."),
    "F2": ("7arf l-fouille msddoud b garde-corps. Ma tqerrbouch.",
           "حرف الفوي مسدود بكارد كور. ما تقرّبوش."),
    "F3": ("Tnzlo w ttl3o ghir b s-sellum li mrbbout.",
           "تنزلو وتطلعو غير بالسلّوم اللي مربوط."),
    "F4": ("T-trab w l-machinat b3ad 3la 7arf l-fouille b metro 3la l-a9al.",
           "التراب والماشينات بعاد على حرف الفوي بميترو على الأقل."),
    "F5": ("Qbel l-7fir, chofo l-plan d les réseaux: do w l-gaz t7t l-ard.",
           "قبل الحفير، شوفو البلان ديال الريزو: الضو والغاز تحت الأرض."),
    "F6": ("Mn b3d sh-shta, chofo l-7yout d l-fouille w jbdo l-ma qbel ma tnzlo.",
           "من بعد الشتا، شوفو الحيوط ديال الفوي وجبدو الما قبل ما تنزلو."),
    "E1": ("Trig d l-machinat bou7dha w trig d n-nas bou7dha.",
           "طريق الماشينات بوحدها وطريق الناس بوحدها."),
    "E2": ("Melli l-machina katrje3 lor, kayn wa7ed kaysignali. Lbso l-gilet.",
           "ملّي الماشينا كترجع لور، كاين واحد كيسينيالي. لبسو الجيلي."),
    "E3": ("Kol sba7: l-frein, l-bip d l-recul w l-mrayat qbel ma tkhddem l-machina.",
           "كل صباح: الفران، البيب ديال الركول والمرايات قبل ما تخدّم الماشينا."),
    "G1": ("L-casque, s-sebbat d s-sécurité w l-gilet dima 3likom.",
           "الكاسك، السبّاط ديال السيكوريتي والجيلي ديما عليكم."),
    "G2": ("Kol wa7ed jdid kaydouz l-accueil sécurité qbel ma ykhddem.",
           "كل واحد جديد كيدوز لاكاي سيكوريتي قبل ما يخدّم."),
    "G3": ("Kol l-équipes w s-sous-traitants kayt3arfo 3la l-plan dyal l-yum.",
           "كل الإيكيب والسو تريتون كيتعرفو على البلان ديال اليوم."),
    "G4": ("Kol sba7, 5 d9ay9 d briefing sécurité m3a l-équipe.",
           "كل صباح، خمس دقايق ديال البريفينغ سيكوريتي مع الإيكيب."),
    "G5": ("Ila w9e3 chi 7aja kadat tw9e3, gouloha l-chef. Hadchi kay7mi l-kol.",
           "إلا وقعات شي حاجة كادت توقع، قولوها للشاف. هادشي كيحمي الكل."),
    "G6": ("L-HSE ghadi ydir audit. Sl7o l-mochkil li tchaf.",
           "لاش إس إي غادي يدير أوديت. صلحو المشكل اللي تشاف."),
    "S1": ("L-boîte d l-is3afat f blastha, w n-numéro d l-urgence m3ell9.",
           "البواط ديال الإسعافات فبلاصتها، والنيميرو ديال الطوارئ معلّق."),
    "S2": ("L-extincteur 7da l-armoire électrique w l-poste d soudure.",
           "الإكستانكتور حدا لارموار إليكتريك والبوست ديال السودور."),
    "S3": ("L-ma d char7, l-mra7id w l-vestiaire khasshom ykuno n9iyin.",
           "الما ديال الشرب، المراحيض والفيستيير خاصهم يكونو نقيين."),
    "A2": ("Melli katgatti3, rch l-ma w lbs l-masque FFP2.",
           "ملّي كتقطّع، رش الما ولبس الماسك FFP2."),
    "C1": ("L-yum skhoun. Chrbo l-ma kol sa3a w rta7o f d-dell.",
           "اليوم سخون. شربو الما كل ساعة وارتاحو فالظل."),
    "C2": ("L-armoire fiha différentiel, w l-cables mrfou3in wla m7miyin.",
           "لارموار فيها ديفيرونسيال، والكابلات مرفوعين ولا محميين."),
    "C4": ("Ma tbranchiw walo. Ghir l-électricien li 3ndo l-habilitation.",
           "ما تبرانشيو والو. غير الإليكتريسيان اللي عندو الأبيليتاسيون."),
    "C3": ("F l-lil, l-blasa d l-khedma w t-tri9 khasshom ykuno mdouyin.",
           "فالليل، البلاصة ديال الخدمة والطريق خاصهم يكونو مضويين."),
    "N1": ("F l-lil: gilet classe 3 w lampe frontale dima.",
           "فالليل: جيلي كلاس 3 ولامب فرونطال ديما."),
}

OUVERTURE = ("Sba7 l-khir a l-équipe. Hada l-plan d s-sécurité d l-yum:",
             "صباح الخير أ الإيكيب. هادا البلان ديال السيكوريتي ديال اليوم:")
CHALEUR = ("L-yum skhoun ({t} daraja). Chrbo l-ma kol sa3a.",
           "اليوم سخون ({t} درجة). شربو الما كل ساعة.")
GRUE = ("Ma tdouzouch t7t l-grue.", "ما تدوزوش تحت الكرو.")
CLOTURE = ("L-casque w l-gilet dima. Ila chfti chi khatar, gol l-chef. Nrj3o kamlin l-dar b slama.",
           "الكاسك والجيلي ديما. إلا شفتي شي خطر، قول للشاف. نرجعو كاملين للدار بالسلامة.")

assert set(CONSIGNES) == set(CODES), "chaque mesure du référentiel doit avoir sa consigne en Darija"


def consigne(code: str) -> dict:
    lat, ar = CONSIGNES[code]
    return {"code": code, "latin": lat, "arabe": ar}


def _equipes_du_jour(codes):
    vues = []
    for c in codes:
        for e in CODES[c].equipes:
            if e != "tous" and e not in vues:
                vues.append(e)
    return vues


def briefing_darija(site, codes: list[str]) -> dict:
    """Briefing du jour : texte commun + une carte par équipe (seulement les consignes qui la concernent)."""
    corps = [consigne(c) for c in codes]
    extra = []
    if site.temp_max >= 32:
        extra.append({"code": "chaleur", "latin": CHALEUR[0].format(t=round(site.temp_max)),
                      "arabe": CHALEUR[1].format(t=round(site.temp_max))})
    if "levage_grue" in site.phases and "L1" not in codes:
        extra.append({"code": "grue", "latin": GRUE[0], "arabe": GRUE[1]})

    def texte(items, i):
        lignes = [OUVERTURE[i]] + [f"{n}. {it['latin' if i == 0 else 'arabe']}" for n, it in enumerate(items, 1)]
        return "\n".join(lignes + [CLOTURE[i]])

    tout = corps + extra
    equipes = []
    for e in _equipes_du_jour(codes):
        mine = [consigne(c) for c in codes if e in CODES[c].equipes or "tous" in CODES[c].equipes]
        equipes.append({"id": e, "nom": EQUIPES[e], "consignes": mine,
                        "latin": texte(mine, 0), "arabe": texte(mine, 1)})
    return {"consignes": tout, "latin": texte(tout, 0), "arabe": texte(tout, 1), "equipes": equipes,
            "source": "phrases relues (hors ligne)"}


def contexte_rag(codes: list[str]) -> str:
    """Les règles des mesures du jour, données au LLM comme seule source (RAG sur le référentiel)."""
    out = []
    for c in codes:
        m = CODES[c]
        out.append(f"- [{c}] {m.mesure} (risque : {m.risque} ; {'obligatoire' if m.obligatoire else 'recommandé'} ; "
                   f"{m.reference}). Consigne validée : {CONSIGNES[c][0]}")
    return "\n".join(out)


def ameliorer_avec_llm(site, codes: list[str], timeout: float = 20.0) -> str | None:
    """Version plus naturelle du briefing par un LLM Darija local (Ollama). None si indisponible."""
    url = os.getenv("SAFEAI_LLM_URL")
    if not url or not codes or not url.startswith(("http://", "https://")):
        return None
    prompt = ("Nta mosa3id dyal s-sécurité f chantier f l-Maghrib. Kteb briefing qsir b d-darija (7rouf latiniya), "
              "6 jmal 3la l-aktar, ghir b had l-9wa3id, bla ma tzid walo:\n"
              f"{contexte_rag(codes)}\nChantier: {site.nom}.")
    body = json.dumps({"model": os.getenv("SAFEAI_LLM_MODEL", "atlas-chat-2b"), "prompt": prompt,
                       "stream": False, "options": {"temperature": 0.2}}).encode()
    try:
        req = Request(url.rstrip("/") + "/api/generate", data=body,  # noqa: S310 (schéma http(s) vérifié)
                      headers={"Content-Type": "application/json"})
        with urlopen(req, timeout=timeout) as r:  # noqa: S310 (URL locale choisie par l'administrateur)
            txt = (json.loads(r.read()).get("response") or "").strip()
    except Exception:
        return None
    return txt if 20 <= len(txt) <= 1500 else None
