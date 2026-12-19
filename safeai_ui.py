"""
SafeAI : écrans métier et charte graphique.

Design inspiré du dashboard TaxiFlow (tuiles à gros chiffres, graphiques Plotly
sobres, en-tête avec pastille) et des projets open source de sécurité chantier
(détection d'EPI YOLOv8, alertes partagées à l'équipe).
"""
import base64
import html
import io
from pathlib import Path
from urllib.parse import quote

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import risk_engine as R
import weather as W
from prevention import CATALOGUE, QUADRANTS, Site, briefing, build_plan
from train_model import REGIONS, ZONES, generate_data

ASSETS = Path(__file__).parent / "assets"
LOGO = ASSETS / "logo.png"
LOGO_LIGHT = ASSETS / "logo_light.png"
SIDEBAR = "#0B1F3A"
DEMO_IMG = ASSETS / "demo_chantier.png"
NAVY, RED, YELLOW, BLUE, INK, MUTED = "#0B3A6E", "#E30613", "#FFC222", "#2457D6", "#1B1F2A", "#6B7385"
ZONE_LABELS = {"gros_oeuvre": "Gros œuvre", "levage_grue": "Levage (grue)", "fouilles": "Fouilles",
               "general": "Tout le chantier"}
QUAD_STYLE = [("#FDECEC", RED), ("#FFF6DD", YELLOW), ("#EEF3FB", BLUE), ("#F4F5F7", "#9AA3B2")]
FACTOR_LABELS = {
    "heures_poste": "Heures de poste cumulées", "nb_engins": "Engins en circulation",
    "nb_quasi_accidents_7j": "Presque-accidents (7 j)", "taux_non_conformite_paq": "Non-conformités",
    "temp_c": "Température", "vent_kmh": "Vent", "nb_sous_traitants": "Sous-traitants",
    "heure": "Heure de la journée", "zone": "Zone", "region": "Ville",
}

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');
html, body, [class*="css"], .stApp {{ font-family: 'Inter', 'Segoe UI', sans-serif; }}
.stApp {{ background: #F6F7FA; }}
header[data-testid="stHeader"] {{ background: transparent; height: 0; }}
h1, h2, h3, h4, .dtitle, .ph-title, .bignum {{ font-family: 'Plus Jakarta Sans', 'Inter', sans-serif; }}
/* Barre latérale sombre, menu groupé (inspiré de Smart AgriTwin) */
section[data-testid="stSidebar"] {{ background: {SIDEBAR}; border-right: 0; }}
section[data-testid="stSidebar"] * {{ color: #C9D3E3; }}
[data-testid="stSidebarNav"] a {{ border-radius: 8px; margin: 1px 6px; }}
[data-testid="stSidebarNav"] a:hover {{ background: rgba(255,255,255,.06); }}
[data-testid="stSidebarNav"] a[aria-current="page"] {{ background: rgba(227,6,19,.16); }}
[data-testid="stSidebarNav"] a[aria-current="page"] span {{ color: white !important; font-weight: 600; }}
[data-testid="stNavSectionHeader"], [data-testid="stSidebarNav"] header {{ color: #7F8CA3 !important;
  text-transform: uppercase; font-size: 11px !important; letter-spacing: .08em; font-weight: 700; }}
[data-testid="stSidebarNav"] [data-testid="stIconMaterial"] {{ color: #9FB0C8; }}
section[data-testid="stSidebar"] .stButton button {{ background: transparent; border: 1px solid rgba(255,255,255,.18); }}
section[data-testid="stSidebar"] .stButton button:hover {{ border-color: {RED}; background: rgba(227,6,19,.12); }}
.sb-user {{ border-top: 1px solid rgba(255,255,255,.08); padding-top: 12px; margin-top: 8px; font-size: 12.5px; }}
.sb-user b {{ color: white; display:block; font-size: 13.5px; }}
.sb-pill {{ display:inline-block; background: rgba(255,194,34,.15); color: {YELLOW} !important; border-radius: 4px;
  padding: 0 6px; font-size: 10.5px; font-weight: 700; margin-left: 4px; }}
/* En-tête de page */
.ph {{ display:flex; align-items:flex-end; justify-content:space-between; gap: 12px; margin: 4px 0 14px 0; }}
.ph-title {{ font-size: 1.7rem; font-weight: 800; color: {INK}; line-height: 1.15; }}
.ph-sub {{ color:{MUTED}; font-size: 0.95rem; margin-top: 2px; }}
/* Cartes à icône et barre (inspiré des cartes AgriTwin) */
.kcard {{ background:white; border:1px solid #E4E8EF; border-radius: 14px; padding: 14px 16px;
  box-shadow: 0 1px 2px rgba(27,31,42,.04), 0 1px 3px rgba(27,31,42,.05); height: 100%; }}
.kcard .k-top {{ display:flex; align-items:center; justify-content:space-between; }}
.kcard .k-lbl {{ color:{MUTED}; font-size: 13px; font-weight: 600; }}
.kcard .k-ico {{ width: 34px; height: 34px; border-radius: 10px; display:flex; align-items:center; justify-content:center;
  font-size: 17px; }}
.kcard .k-val {{ font-family: 'Plus Jakarta Sans', sans-serif; font-size: 30px; font-weight: 700; color:{INK}; margin-top: 6px; }}
.kcard .k-val small {{ font-size: 15px; color:{MUTED}; font-weight: 500; margin-left: 3px; }}
.kcard .k-sub {{ color:{MUTED}; font-size: 12.5px; margin-top: 2px; }}
.kbar {{ height: 6px; background: #EEF1F5; border-radius: 6px; margin-top: 10px; overflow: hidden; }}
.kbar > div {{ height: 100%; border-radius: 6px; }}
/* Alertes */
.alert {{ display:flex; gap: 12px; background:white; border:1px solid #E4E8EF; border-radius: 12px; padding: 12px 14px;
  margin-bottom: 8px; }}
.alert .a-ico {{ width: 38px; height: 38px; min-width: 38px; border-radius: 10px; display:flex; align-items:center;
  justify-content:center; font-size: 18px; }}
.alert .a-t {{ font-weight: 600; color:{INK}; }}
.alert .a-c {{ color:#3F4656; font-size: 0.92rem; }}
.alert .a-s {{ color:{MUTED}; font-size: 0.78rem; margin-top: 2px; }}
.lvl {{ font-size: 10.5px; font-weight: 700; border-radius: 4px; padding: 0 6px; margin-left: 6px; }}
.lvl.critique {{ background:#FDECEC; color:{RED}; }} .lvl.attention {{ background:#FFF4D6; color:#9A6B00; }}
.lvl.info {{ background:#EAF1FD; color:{BLUE}; }}
.todo li {{ margin-bottom: 6px; }}
.block-container {{ padding-top: 1.4rem; padding-bottom: 2rem; max-width: 1280px; }}
h1, h2, h3, h4, h5 {{ color: {INK}; letter-spacing: -0.01em; }}
.dhead {{ display:flex; align-items:center; gap:14px; flex-wrap: wrap; }}
.dhead img {{ height: 46px; }}
.dtitle {{ color:{INK}; font-size: 22px; font-weight: 700; }}
.chip {{ font-size: 11px; font-weight:600; color: {NAVY}; border: 1px solid {NAVY}; border-radius: 4px; padding: 1px 7px; }}
.chip.red {{ color:{RED}; border-color:{RED}; }}
.meta {{ color:{MUTED}; font-size: 12.5px; margin-top: 2px; }}
div[data-testid="stVerticalBlockBorderWrapper"] {{ background: white; border-radius: 10px; }}
.ptitle {{ color: {INK}; font-size: 14px; font-weight: 600; margin: 0 0 2px 2px; }}
.psub {{ color: {MUTED}; font-size: 12px; margin: 0 0 6px 2px; }}
.bignum {{ color: {INK}; font-size: 44px; font-weight: 300; line-height: 1.05; margin: 10px 0 4px 4px; }}
.bignum small {{ font-size: 18px; color: {MUTED}; margin-left: 4px; }}
.bignum.red {{ color:{RED}; }} .bignum.blue {{ color:{BLUE}; }} .bignum.navy {{ color:{NAVY}; }}
.bigsub {{ color: {MUTED}; font-size: 12.5px; margin: 0 0 6px 6px; }}
.hero {{ background: linear-gradient(120deg, {NAVY} 0%, #12294f 55%, {INK} 100%); color: white;
  border-radius: 14px; padding: 26px 30px; }}
.hero h2 {{ color: white; margin: 0 0 8px 0; font-size: 1.85rem; font-weight: 700; }}
.hero p {{ color: #dfe6f2; font-size: 1.02rem; margin: 0; max-width: 820px; }}
.hero b {{ color: {YELLOW}; }}
.step {{ display:inline-block; background:{YELLOW}; color:{INK}; font-weight:700; border-radius:6px;
  padding:1px 9px; font-size:0.78rem; margin-bottom:6px; }}
.quad {{ border-radius: 10px; padding: 12px 14px; margin-bottom: 10px; }}
.quad h4 {{ margin: 0; font-size: 1rem; }}
.quad .q-sub {{ color:{MUTED}; font-size: 0.8rem; }}
.quad ul {{ margin: 6px 0 0 0; padding-left: 18px; }}
.quad li {{ margin-bottom: 3px; font-size: 0.9rem; }}
.quad li small {{ color:{MUTED}; }}
.tag {{ display:inline-block; font-size:0.68rem; font-weight:700; padding:0 6px; border-radius:4px;
  background:{NAVY}; color:white; margin-left:4px; vertical-align: 1px; }}
.brief {{ background:#F7F9FD; border:1px dashed {BLUE}; border-radius:10px; padding:12px 14px; font-size:0.92rem; }}
.stTabs [data-baseweb="tab-list"] {{ gap: 20px; border-bottom: 1px solid #E1E5EC; }}
.stTabs [data-baseweb="tab"] {{ color: {MUTED}; font-size: 14.5px; padding: 6px 2px; background: transparent; }}
.stTabs [aria-selected="true"] {{ color: {INK} !important; font-weight: 600; }}
.stTabs [data-baseweb="tab-highlight"] {{ background-color: {RED}; }}
</style>
"""


# ----------------------------------------------------------------- Briques visuelles
def apply_theme():
    st.markdown(CSS, unsafe_allow_html=True)


def header():
    logo = ""
    if LOGO.exists():
        logo = f'<img src="data:image/png;base64,{base64.b64encode(LOGO.read_bytes()).decode()}">'
    st.markdown(
        f'<div class="dhead">{logo}<span class="dtitle">Plateforme de prévention chantier</span>'
        '<span class="chip">IA sur place · hors ligne</span><span class="chip red">Prototype</span></div>'
        '<div class="meta">Le bon plan de sécurité, pour chaque chantier · Hackathon AI for Impact, '
        "Lenovo × Enactus Morocco</div>", unsafe_allow_html=True)


def title(text, sub=None):
    st.markdown(f"<div class='ptitle'>{text}</div>" + (f"<div class='psub'>{sub}</div>" if sub else ""),
                unsafe_allow_html=True)


def big_number(label, value, unit="", sub="", tone=""):
    with st.container(border=True):
        title(label)
        st.markdown(f"<div class='bignum {tone}'>{value}<small>{unit}</small></div><div class='bigsub'>{sub}</div>",
                    unsafe_allow_html=True)


def chart(fig, height=300):
    fig.update_layout(height=height, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="Inter, Segoe UI, sans-serif", color=MUTED, size=12),
                      margin=dict(l=10, r=40, t=10, b=10), showlegend=False, separators=", ",
                      hoverlabel=dict(bgcolor="white", font_color=INK))
    fig.update_xaxes(showgrid=False, zeroline=False)
    fig.update_yaxes(gridcolor="#EEF0F4", zeroline=False)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def hbar(labels, values, color, suffix=""):
    fig = go.Figure(go.Bar(x=values, y=labels, orientation="h", marker_color=color, marker_line_width=0,
                           text=[f"{v:.1f}{suffix}" for v in values], textposition="outside", cliponaxis=False))
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(showticklabels=False)
    return fig


def page_header(title_txt, sub=""):
    st.markdown(f'<div class="ph"><div><div class="ph-title">{title_txt}</div>'
                f'<div class="ph-sub">{sub}</div></div></div>', unsafe_allow_html=True)


def kcard(label, value, unit="", sub="", icon="📊", tint=BLUE, pct=None):
    """Carte à icône colorée et barre de progression (style des cartes Smart AgriTwin)."""
    bar = ""
    if pct is not None:
        bar = f'<div class="kbar"><div style="width:{max(0, min(100, pct)):.0f}%; background:{tint}"></div></div>'
    st.markdown(
        f'<div class="kcard"><div class="k-top"><span class="k-lbl">{label}</span>'
        f'<span class="k-ico" style="background:{tint}1F; color:{tint}">{icon}</span></div>'
        f'<div class="k-val">{value}<small>{unit}</small></div><div class="k-sub">{sub}</div>{bar}</div>',
        unsafe_allow_html=True)


def sidebar_extras():
    u = st.session_state.get("user", {})
    with st.sidebar:
        st.markdown(f'<div class="sb-user"><b>{html.escape(u.get("entreprise", "Mon entreprise BTP"))}</b>'
                    f'{html.escape(u.get("nom", "Responsable HSE"))} · <span class="sb-pill">Prototype</span></div>',
                    unsafe_allow_html=True)


# ----------------------------------------------------------- Modèle de référence
@st.cache_resource(show_spinner="Préparation du modèle de risque…")
def reference_model():
    """Modèle entraîné sur le jeu de chantiers d'exemple (simulé)."""
    df = generate_data()
    prep = R.prepare(df, "target_incident", "chantier_id")
    res = R.run_analysis(prep, with_learning_curve=False)
    return df, prep, res


def zone_scores(site: Site):
    """Score de risque 0-100 par zone, prédit par le modèle pour les conditions du chantier."""
    _, prep, res = reference_model()
    rows = [{"chantier_id": site.nom, "region": site.region, "zone": z, "heure": 14, "temp_c": site.temp_max,
             "vent_kmh": site.vent_max, "nb_engins": site.nb_engins, "nb_sous_traitants": site.nb_sous_traitants,
             "heures_poste": 7.0, "nb_quasi_accidents_7j": site.quasi_accidents_7j,
             "taux_non_conformite_paq": site.taux_non_conformite / 100} for z in site.phases]
    if not rows:
        return {}
    new = R.prepare_new(pd.DataFrame(rows), prep)
    s = R.to_score(res["model"].predict(new[prep["feats"]]), res["ref"])
    return {z: float(v) for z, v in zip(site.phases, s)}


@st.cache_data(ttl=3600, show_spinner=False)
def site_weather(city):
    return W.today(city)


def current_plan():
    """Chantier courant (ou chantier d'exemple), scores par zone et plan."""
    site = st.session_state.get("site") or Site(nom="Résidence Al Amal", phases=("gros_oeuvre", "levage_grue"),
                                                 nb_etages=5, effectif=45, temp_max=34, vent_max=30, quasi_accidents_7j=2,
                                                 taux_non_conformite=12,
                                                 casques_manquants=st.session_state.get("ppe_missing", 0))
    scores = zone_scores(site)
    return site, scores, build_plan(site, scores)


ALERT_ICONS = {"EPI": "⛑️", "Météo": "🌦️", "Mesure du jour": "📋", "Chantier": "🏗️", "Modèle": "📈"}
LVL_TINT = {"critique": RED, "attention": "#C98A00", "info": BLUE}


def all_alerts():
    site, scores, plan = current_plan()
    out = []
    miss = st.session_state.get("ppe_missing", 0)
    if miss:
        out.append(("critique", "EPI", f"{miss} personne(s) sans casque",
                    "Arrêter le travail concerné et équiper les personnes avant de reprendre.", "Caméra · page Caméras"))
    for lvl, t, c in W.alerts(site_weather(site.region)):
        out.append((lvl, "Météo", t, c, f"Open-Meteo · {site.region.capitalize()}"))
    for z, sc in scores.items():
        if sc >= 85:
            out.append(("critique", "Chantier", f"Risque élevé · {ZONE_LABELS[z]} ({sc:.0f}/100)",
                        "Renforcer la supervision de cette zone aujourd'hui.", f"Modèle · {site.nom}"))
    done = st.session_state.get("done", set())
    for _, r in plan[(plan["_q"] == 0) & (~plan["Code"].isin(done))].iterrows():
        out.append(("attention", "Mesure du jour", r["Mesure"], f"{r['Risque']} · responsable : {r['Responsable']}",
                    f"Plan · {site.nom}"))
    _, prep, res = reference_model()
    d = prep["d"].assign(p=res["oof"]).groupby(prep["group"])["p"].mean().sort_values(ascending=False).head(3)
    for ch, p in d.items():
        out.append(("info", "Modèle", f"Chantier {ch} à surveiller", f"Risque prédit {p * 100:.1f} %, parmi les plus élevés.",
                    "Tableau de bord HSE"))
    return out


def alert_html(a):
    lvl, typ, t, c, src = a
    tint = LVL_TINT[lvl]
    return (f'<div class="alert"><div class="a-ico" style="background:{tint}1A">{ALERT_ICONS.get(typ, "⚠️")}</div>'
            f'<div><div class="a-t">{html.escape(t)}<span class="lvl {lvl}">{lvl.capitalize()}</span></div>'
            f'<div class="a-c">{html.escape(c)}</div><div class="a-s">{typ} · {html.escape(src)}</div></div></div>')


# ------------------------------------------------------------------- Aujourd'hui
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre",
        "décembre"]


def today_page():
    from datetime import date
    import site_pages as SP
    d = date.today()
    site, scores, plan = current_plan()
    SP.bell(all_alerts())
    page_header("Bonjour 👋", f"{JOURS[d.weekday()].capitalize()} {d.day} {MOIS[d.month - 1]} {d.year} · "
                f"chantier {html.escape(site.nom)}, {site.region.capitalize()}")
    if "site" not in st.session_state:
        st.info("Exemple affiché. Remplissez la fiche dans **Mon chantier** pour votre propre chantier.")
    w = site_weather(site.region)
    today = plan[plan["_q"] == 0]
    done = st.session_state.get("done", set())
    n_today_done = int(today["Code"].isin(done).sum())
    c = st.columns(4)
    with c[0]:
        if w:
            kcard("Météo du jour", f"{w['temp_max']:.0f}", "°C", f"{w['label']} · rafales {w['rafales']:.0f} km/h",
                  w["icon"], "#C98A00")
        else:
            kcard("Météo du jour", "—", "", "Open-Meteo indisponible hors connexion", "🌤️", "#C98A00")
    with c[1]:
        top = max(scores.items(), key=lambda kv: kv[1])
        kcard("Zone la plus exposée", f"{top[1]:.0f}", "/100", ZONE_LABELS[top[0]], "🏗️", RED, top[1])
    with c[2]:
        kcard("Mesures du jour faites", n_today_done, f"/ {len(today)}", "urgentes et peu coûteuses", "✅", BLUE,
              100 * n_today_done / max(1, len(today)))
    with c[3]:
        n_crit = sum(a[0] == "critique" for a in all_alerts())
        kcard("Alertes critiques", n_crit, "", "voir la page Alertes", "🚨", RED)
    st.write("")
    left, right = st.columns([1.2, 1])
    with left, st.container(border=True):
        title("À faire aujourd'hui", "Les mesures urgentes et peu coûteuses, dans l'ordre")
        items = "".join(f"<li>{'✅ <s>' if r['Code'] in done else ''}{html.escape(r['Mesure'])}"
                        f"{'</s>' if r['Code'] in done else ''} <small style='color:{MUTED}'>· {html.escape(r['Responsable'])}"
                        "</small></li>" for _, r in today.iterrows())
        st.markdown(f"<ol class='todo'>{items}</ol>", unsafe_allow_html=True)
        st.caption("Plan complet, suivi des mesures et PDF : page Mon chantier.")
    with right:
        SP.site_plan_card(scores)
    with st.container(border=True):
        title("Dernières alertes", "Caméra, météo, modèle et plan")
        for a in sorted(all_alerts(), key=lambda a: ["critique", "attention", "info"].index(a[0]))[:4]:
            st.markdown(alert_html(a), unsafe_allow_html=True)


def alerts_page():
    import site_pages as SP
    alerts = sorted(all_alerts(), key=lambda a: ["critique", "attention", "info"].index(a[0]))
    SP.bell(alerts)
    page_header("Alertes", "Ce qui demande une action, du plus grave au moins grave")
    choix = st.segmented_control("Filtrer", ["Toutes", "Critiques", "EPI", "Météo", "Mesures du jour", "Chantiers"],
                                 default="Toutes", label_visibility="collapsed")
    keep = {"Toutes": lambda a: True, "Critiques": lambda a: a[0] == "critique", "EPI": lambda a: a[1] == "EPI",
            "Météo": lambda a: a[1] == "Météo", "Mesures du jour": lambda a: a[1] == "Mesure du jour",
            "Chantiers": lambda a: a[1] in ("Chantier", "Modèle")}[choix or "Toutes"]
    shown = [a for a in alerts if keep(a)]
    if not shown:
        st.success("Aucune alerte dans cette catégorie.")
    for a in shown:
        st.markdown(alert_html(a), unsafe_allow_html=True)


# ------------------------------------------------------------------- Accueil
def home():
    page_header("À propos de SafeAI", "Pourquoi SafeAI, et comment il aide le chef de chantier et le responsable HSE")
    st.markdown(
        '<div class="hero"><h2>Le bon plan de sécurité, pour chaque chantier</h2>'
        "<p>SafeAI analyse votre chantier, identifie ses risques et vous donne le plan de prévention "
        "en quelques minutes, en commençant par <b>les mesures les plus urgentes et les moins coûteuses</b>.</p></div>",
        unsafe_allow_html=True)
    st.write("")
    c = st.columns(3)
    with c[0]:
        big_number("Décès liés au travail au Maroc", "≈ 2 000", "/ an",
                   "Bureau international du travail, cité par le CESE", "red")
    with c[1]:
        big_number("Entreprises du BTP qui déclarent leurs accidents", "26", "%",
                   "13 000 sur 50 000 · CETEMCO (Salama II)", "navy")
    with c[2]:
        big_number("Emplois créés dans le BTP en un an", "+74 000", "", "HCP, T2 2024 → T2 2025", "blue")

    st.markdown("#### Comment SafeAI aide")
    c = st.columns(3)
    cards = [("Voir", "Caméras, drone et photos du chef : SafeAI repère les casques manquants et les zones à risque.",
              "Caméras"),
             ("Prédire", "Un modèle entraîné sur des chantiers passés estime le risque de chaque zone selon la météo, "
              "les engins et l'organisation.", "Tableau de bord HSE"),
             ("Agir", "Un plan classé par urgence et par coût, un PDF à signer et un briefing à partager à l'équipe.",
              "Mon chantier")]
    for col, (h, p, tab) in zip(c, cards):
        with col, st.container(border=True):
            st.markdown(f'<span class="step">{h}</span><br>{p}<div class="psub" style="margin-top:8px">'
                        f"Page {tab}</div>", unsafe_allow_html=True)
    st.caption("Prototype de hackathon : les données d'exemple sont simulées. SafeAI propose, le responsable HSE décide.")


# --------------------------------------------------------------- Mon chantier
def _site_form():
    with st.form("fiche"):
        title("Fiche du chantier", "Ce que le chef de chantier sait ce matin")
        c1, c2, c3 = st.columns([1.2, 1, 1.4])
        nom = c1.text_input("Nom du chantier", "Résidence Al Amal")
        region = c2.selectbox("Ville", REGIONS, format_func=str.capitalize)
        phases = c3.multiselect("Phases en cours", ZONES, default=["gros_oeuvre", "levage_grue"],
                                format_func=lambda z: ZONE_LABELS[z])
        c1, c2, c3, c4 = st.columns(4)
        etages = c1.number_input("Étages (R+)", 0, 40, 5)
        effectif = c2.number_input("Ouvriers sur site", 1, 1000, 45)
        st_ = c3.number_input("Sous-traitants", 0, 30, 3)
        engins = c4.number_input("Engins en circulation", 0, 30, 2)
        c1, c2, c3, c4 = st.columns(4)
        w = site_weather(st.session_state.get("site_region", "casablanca"))
        temp = c1.slider("Température max (°C)", 5, 48, int(round(w["temp_max"])) if w else 34)
        vent = c2.slider("Vent max (km/h)", 0, 90, int(round(w["rafales"])) if w else 30)
        quasi = c3.number_input("Presque-accidents (7 j)", 0, 50, 2)
        nc = c4.slider("Non-conformités (%)", 0, 60, 12)
        c1, c2, c3, c4, c5 = st.columns(5)
        tremies = c1.checkbox("Trémies ouvertes", True)
        echaf = c2.checkbox("Échafaudages", True)
        elec = c3.checkbox("Électricité provisoire", True)
        nuit = c4.checkbox("Travail de nuit", False)
        prof = c5.number_input("Fouilles (m)", 0.0, 20.0, 0.0, step=0.5)
        if w:
            st.markdown(f"<div class='psub'>{w['icon']} Météo du jour (Open-Meteo) : {w['label'].lower()}, "
                        f"{w['temp_max']:.0f} °C, rafales {w['rafales']:.0f} km/h. Les curseurs sont préremplis.</div>",
                        unsafe_allow_html=True)
        casques = st.session_state.get("ppe_missing", 0)
        if casques:
            st.markdown(f"<div class='psub'>📷 La caméra a signalé <b>{casques} personne(s) sans casque</b> : "
                        "la mesure EPI passe en priorité.</div>", unsafe_allow_html=True)
        ok = st.form_submit_button("Générer le plan de prévention", type="primary", use_container_width=True)
    if ok:
        st.session_state["site"] = Site(nom, region, int(etages), int(effectif), int(st_), tuple(phases), echaf,
                                        tremies, float(prof), elec, nuit, float(temp), float(vent), int(engins),
                                        int(quasi), float(nc), int(casques))
        st.session_state["site_region"] = region
        st.session_state.pop("done", None)
    return st.session_state.get("site")


def _quadrant(i, items):
    (name, sub), (bg, border) = QUADRANTS[i], QUAD_STYLE[i]
    tag = '<span class="tag">Obligatoire</span>'
    lis = "".join(f"<li>{html.escape(r['Mesure'])}{tag if r['Obligatoire'] else ''} "
                  f"<small>· {html.escape(r['Responsable'])}</small></li>" for _, r in items.iterrows())
    lis = lis or "<li><small>Aucune mesure</small></li>"
    return (f'<div class="quad" style="background:{bg}; border:1.5px solid {border}"><h4>{name} '
            f'<small style="color:{MUTED}">· {len(items)}</small></h4><div class="q-sub">{sub}</div><ul>{lis}</ul></div>')


def _matrix(plan):
    """Matrice criticité × coût : chaque bulle regroupe les mesures d'une même case."""
    g = (plan.groupby(["_cout", "Criticité", "_q"])
         .agg(n=("Code", "size"), codes=("Code", ", ".join),
              mesures=("Mesure", lambda m: "<br>".join("• " + x for x in m)))
         .reset_index())
    fig = go.Figure(go.Scatter(
        x=g["_cout"], y=g["Criticité"], mode="markers+text", text=g["n"],
        textfont=dict(color="white", size=12, family="Inter"),
        marker=dict(size=13 + 4 * g["n"], color=[QUAD_STYLE[q][1] for q in g["_q"]], opacity=0.9,
                    line=dict(color="white", width=2)),
        customdata=g[["mesures"]].values, hovertemplate="%{customdata[0]}<extra></extra>"))
    fig.add_hline(y=11.5, line_dash="dot", line_color="#C9D1DC")
    fig.add_vline(x=1.5, line_dash="dot", line_color="#C9D1DC")
    for x, y, t in [(1, 16.8, "À faire aujourd'hui"), (2.5, 16.8, "À planifier vite"),
                    (1, 0.6, "Routine"), (2.5, 0.6, "À évaluer")]:
        fig.add_annotation(x=x, y=y, text=t, showarrow=False, font=dict(size=11, color=MUTED))
    fig.update_xaxes(tickvals=[1, 2, 3], ticktext=["Coût faible", "Moyen", "Élevé"], range=[0.5, 3.5])
    fig.update_yaxes(title="Criticité", range=[0, 17.8], dtick=4)
    return fig


def mon_chantier():
    page_header("Mon chantier", "Remplissez la fiche : SafeAI estime le risque de chaque zone et classe les mesures, "
                "urgentes et peu coûteuses d'abord")
    site = _site_form()
    if site is None:
        st.info("Remplissez la fiche puis cliquez sur « Générer le plan de prévention ».")
        return
    if not site.phases:
        st.warning("Choisissez au moins une phase en cours.")
        return
    scores = zone_scores(site)
    plan = build_plan(site, scores)
    today = plan[plan["_q"] == 0]

    st.markdown(f"#### Résultat pour « {html.escape(site.nom)} »")
    cols = st.columns(len(scores) + 2)
    for col, (z, s) in zip(cols, scores.items()):
        tone, lvl = ("red", "élevé") if s >= 85 else (("navy", "modéré") if s >= 60 else ("blue", "faible"))
        with col:
            big_number(f"Risque · {ZONE_LABELS[z]}", f"{s:.0f}", "/100", f"Niveau {lvl}, estimé par le modèle", tone)
    with cols[-2]:
        big_number("Mesures retenues", len(plan), "", f"sur {len(CATALOGUE)} au catalogue")
    with cols[-1]:
        big_number("À faire aujourd'hui", len(today), "", "urgentes et peu coûteuses", "red")

    left, right = st.columns([1.35, 1])
    with left:
        a, b = st.columns(2)
        q = [plan[plan["_q"] == i] for i in range(4)]
        a.markdown(_quadrant(0, q[0]), unsafe_allow_html=True)
        b.markdown(_quadrant(1, q[1]), unsafe_allow_html=True)
        a.markdown(_quadrant(2, q[2]), unsafe_allow_html=True)
        b.markdown(_quadrant(3, q[3]), unsafe_allow_html=True)
    with right, st.container(border=True):
        title("Matrice criticité × coût", "Le chiffre = nombre de mesures ; survolez une bulle pour les lire")
        chart(_matrix(plan), height=380)

    txt = briefing(site, plan)
    left, right = st.columns([1.35, 1])
    with left, st.container(border=True):
        title("Suivi du plan", "Cochez les mesures faites : l'avancement apparaît dans le tableau de bord")
        done = st.session_state.get("done", set())
        ed = plan[["Priorité", "Mesure", "Criticité", "Coût", "Ordre de grandeur", "Responsable"]].copy()
        ed.insert(0, "Fait", [c in done for c in plan["Code"]])
        out = st.data_editor(ed, hide_index=True, use_container_width=True, height=330, key="editor",
                             disabled=[c for c in ed.columns if c != "Fait"],
                             column_config={"Fait": st.column_config.CheckboxColumn(width="small")})
        st.session_state["done"] = set(plan.loc[out["Fait"].values, "Code"])
        n_done = len(st.session_state["done"])
        st.progress(n_done / len(plan), text=f"{n_done} / {len(plan)} mesures faites")
        st.session_state["plan_status"] = (site.nom, n_done, len(plan),
                                           int(today["Code"].isin(st.session_state["done"]).sum()), len(today))
    with right, st.container(border=True):
        title("Briefing du matin", "À lire à l'équipe ou à partager")
        st.markdown(f'<div class="brief">{html.escape(txt).replace(chr(10), "<br>")}</div>', unsafe_allow_html=True)
        st.write("")
        b1, b2 = st.columns(2)
        b1.link_button("Partager sur WhatsApp", f"https://wa.me/?text={quote(txt)}", use_container_width=True)
        b2.download_button("Briefing (TXT)", txt.encode("utf-8"), "briefing.txt", "text/plain",
                           use_container_width=True)

    from pdf_export import plan_pdf
    pdf = plan_pdf(site, plan, {ZONE_LABELS[k]: v for k, v in scores.items()}, txt)
    c1, c2, _ = st.columns([1, 1, 2])
    c1.download_button("📄 Plan de prévention (PDF)", pdf, f"plan_{site.nom.replace(' ', '_')}.pdf",
                       "application/pdf", type="primary", use_container_width=True)
    c2.download_button("Plan (CSV)", plan.drop(columns=["_q", "_cout"]).to_csv(index_label="Rang").encode("utf-8-sig"),
                       "plan_prevention.csv", "text/csv", use_container_width=True)
    with st.expander("Comment SafeAI classe les mesures ?"):
        st.markdown(
            "- **Criticité = gravité × probabilité** (1 à 16), comme dans un document unique d'évaluation des risques.\n"
            "- La **probabilité** augmente avec les conditions du chantier (étages, vent, chaleur, engins…), "
            "avec le **score du modèle** pour la zone et avec les **casques manquants** vus par la caméra.\n"
            "- Une mesure est **urgente** si sa criticité est ≥ 12, ou si elle est obligatoire pour un risque très grave.\n"
            "- Ensuite on croise avec le **coût** : urgent et peu coûteux = *à faire aujourd'hui*.\n"
            "- Coûts : ordres de grandeur indicatifs. Le plan doit être validé par le responsable HSE.")


# --------------------------------------------------------- Tableau de bord HSE
def dashboard():
    page_header("Tableau de bord HSE", "Tous vos chantiers : où regarder en premier, et pourquoi")
    custom = st.session_state.get("result") is not None and st.session_state.get("prep") is not None
    if custom:
        prep, res = st.session_state["prep"], st.session_state["result"]
        src = "votre dataset (page Modèle)"
    else:
        _, prep, res = reference_model()
        src = "jeu de 60 chantiers d'exemple (simulé)"
    st.markdown(f"<div class='psub'>Données : {src}</div>", unsafe_allow_html=True)
    d, g, t = prep["d"].copy(), prep["group"], prep["target"]
    d["proba"] = res["oof"]
    agg = d.groupby(g).agg(incidents=(t, "sum"), obs=(t, "mean"), pred=("proba", "mean"))
    rank = agg["pred"].rank(pct=True)
    agg["Niveau"] = np.where(rank >= 0.8, "🔴 Prioritaire", np.where(rank >= 0.5, "🟠 À surveiller", "🟢 Standard"))

    status = st.session_state.get("plan_status")
    c = st.columns(4)
    with c[0]:
        big_number("Chantiers suivis", len(agg), "", "dans le portefeuille")
    with c[1]:
        big_number("Chantiers prioritaires", int((agg["Niveau"] == "🔴 Prioritaire").sum()), "",
                   "20 % les plus exposés", "red")
    with c[2]:
        big_number("Taux d'incident", f"{d[t].mean() * 100:.1f}", "%", f"{int(agg['incidents'].sum())} incidents")
    with c[3]:
        if status:
            nom, n_done, n_tot, t_done, t_tot = status
            big_number(f"Plan · {nom}", n_done, f"/ {n_tot}", f"mesures faites · {t_done}/{t_tot} du jour", "blue")
        else:
            big_number("Plan du jour", "—", "", "générez-le dans Mon chantier", "blue")

    left, right = st.columns([1.5, 1])
    with left, st.container(border=True):
        title("Chantiers à voir en premier", "Risque prédit sur des chantiers jamais vus par le modèle")
        top = agg.sort_values("pred", ascending=False).head(12).reset_index()
        top["Risque prédit (%)"] = (top["pred"] * 100).round(1)
        top["Taux observé (%)"] = (top["obs"] * 100).round(1)
        st.dataframe(top[[g, "Niveau", "Risque prédit (%)", "Taux observé (%)", "incidents"]]
                     .rename(columns={g: "Chantier", "incidents": "Incidents"}), hide_index=True,
                     use_container_width=True, height=440,
                     column_config={"Risque prédit (%)": st.column_config.ProgressColumn(
                         format="%.1f", min_value=0, max_value=float(top["Risque prédit (%)"].max()))})
    with right:
        cat = next((c for c in prep["cats"] if "zone" in c.lower()), prep["cats"][0] if prep["cats"] else None)
        if cat:
            with st.container(border=True):
                title(f"Risque moyen par {cat}", "Probabilité d'incident prédite, en %")
                z = d.groupby(cat, observed=True)["proba"].mean().mul(100).sort_values(ascending=False)
                chart(hbar([ZONE_LABELS.get(str(i), str(i)) for i in z.index], z.values, RED, " %"), height=150)
        with st.container(border=True):
            title("Ce qui fait monter le risque", "Poids de chaque facteur dans le modèle, en %")
            imp = res["importance"].head(6).mul(100)
            chart(hbar([FACTOR_LABELS.get(i, i) for i in imp.index], imp.values, NAVY, " %"), height=220)


# ------------------------------------------------------------------ Vision EPI
def vision_page():
    from vision import vision_tab
    page_header("Caméras", "Ce que voient les caméras, le drone et les photos du chef de chantier")
    v1, v2 = st.tabs(["⛑️ Casques (YOLOv8)", "🪜 Garde-corps d'échafaudage (Roboflow)"])
    with v1:
        ppe_section()
    with v2:
        vision_tab(st)


def ppe_section():
    import ppe
    from PIL import Image

    with st.container(border=True):
        title("Contrôle des casques (YOLOv8)",
              f"Modèle public {ppe.PPE_REPO} · tourne en local, l'image n'est envoyée à aucun service")
        src = st.radio("Image", ["Photo de démonstration", "Ma photo"], horizontal=True, key="ppe_src")
        up = st.file_uploader("Photo (JPG, PNG)", type=["jpg", "jpeg", "png"], key="ppe_up") if src == "Ma photo" else None
        if src == "Photo de démonstration" and DEMO_IMG.exists():
            st.image(str(DEMO_IMG), width=420, caption="Photo de démonstration (image générée pour le pitch)")
        if not st.button("Analyser les casques", type="primary", key="ppe_go",
                         disabled=(src == "Ma photo" and up is None)):
            return
        img = Image.open(io.BytesIO(up.getvalue()) if up else DEMO_IMG).convert("RGB")
        img.thumbnail((1400, 1400))
        try:
            with st.spinner("Chargement du modèle et analyse…"):
                dets = ppe.detect(img)
        except ImportError:
            st.error("Installe d'abord les dépendances vision : pip install -r requirements-vision.txt")
            return
        except Exception as err:  # téléchargement ou inférence impossible
            st.error(f"Analyse indisponible ({type(err).__name__}). Le premier lancement télécharge le modèle "
                     "depuis Hugging Face : vérifie la connexion.")
            return
        s = ppe.summary(dets)
        st.session_state["ppe_missing"] = s["sans_casque"]
        c = st.columns(3)
        with c[0]:
            big_number("Avec casque", s["avec_casque"], "", "têtes détectées", "blue")
        with c[1]:
            big_number("Sans casque", s["sans_casque"], "", "à vérifier sur place", "red" if s["sans_casque"] else "")
        with c[2]:
            rate = "—" if s["taux_conformite"] is None else f"{s['taux_conformite'] * 100:.0f}"
            big_number("Conformité casque", rate, "" if s["taux_conformite"] is None else "%", "sur cette image")
        st.image(ppe.annotate(img, dets), use_container_width=True)
        if s["sans_casque"]:
            st.warning("Le plan de Mon chantier tiendra compte des casques manquants : régénérez-le.")
        st.caption("Résultat indicatif d'un modèle public (mAP@0.5 = 0.836 annoncé par son auteur), "
                   "pas encore évalué sur des chantiers marocains. Le chef de chantier vérifie toujours.")
