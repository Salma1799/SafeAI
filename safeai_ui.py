"""SafeAI : écrans métier (accueil, mon chantier, tableau de bord HSE) et charte graphique."""
import html
from pathlib import Path

import altair as alt

import numpy as np
import pandas as pd
import streamlit as st

import risk_engine as R
from prevention import QUADRANTS, Site, briefing, build_plan
from train_model import REGIONS, ZONES, generate_data

ASSETS = Path(__file__).parent / "assets"
LOGO = ASSETS / "logo.png"
NAVY, RED, YELLOW, BLUE = "#0B3A6E", "#E30613", "#FFC222", "#2457D6"
ZONE_LABELS = {"gros_oeuvre": "Gros œuvre", "levage_grue": "Levage (grue)", "fouilles": "Fouilles", "general": "Tout le chantier"}
QUAD_COLORS = ["#FDECEC", "#FFF4D6", "#EEF3FB", "#F3F4F6"]
QUAD_BORDERS = [RED, YELLOW, BLUE, "#9AA3B2"]

CSS = f"""
<style>
.block-container {{padding-top: 3.2rem; max-width: 1250px;}}
h1, h2, h3 {{color: {NAVY}; letter-spacing: -0.01em;}}
.sa-hero {{background: linear-gradient(120deg, {NAVY} 0%, #12294f 60%, #1b1f2a 100%); color: white;
  border-radius: 18px; padding: 28px 32px; margin-bottom: 18px;}}
.sa-hero h2 {{color: white; margin: 0 0 6px 0; font-size: 1.9rem;}}
.sa-hero p {{color: #dfe6f2; font-size: 1.05rem; margin: 0;}}
.sa-hero b {{color: {YELLOW};}}
.sa-card {{background: white; border: 2px solid {YELLOW}; border-radius: 14px; padding: 16px 18px; height: 100%;}}
.sa-card h4 {{margin: 0 0 6px 0; color: {NAVY};}}
.sa-card p {{margin: 0; color: #4A5163; font-size: 0.95rem;}}
.sa-step {{display:inline-block; background:{YELLOW}; color:#1B1F2A; font-weight:700; border-radius:8px;
  padding:2px 10px; font-size:0.8rem; margin-bottom:6px;}}
.sa-quad {{border-radius: 14px; padding: 12px 14px; margin-bottom: 10px; border-left: 0;}}
.sa-quad h4 {{margin: 0 0 2px 0; font-size: 1.02rem;}}
.sa-quad small {{color:#4A5163;}}
.sa-quad ul {{margin: 6px 0 0 0; padding-left: 18px;}}
.sa-quad li {{margin-bottom: 3px; font-size: 0.93rem;}}
.sa-tag {{display:inline-block; font-size:0.72rem; font-weight:700; padding:1px 7px; border-radius:6px;
  background:{NAVY}; color:white; margin-left:4px;}}
.sa-brief {{background:#F5F7FB; border:1px dashed {BLUE}; border-radius:12px; padding:14px 16px; white-space:pre-wrap;
  font-size:0.95rem;}}
div[data-testid="stMetric"] {{background:white; border:1px solid #E4EAF4; border-radius:12px; padding:10px 14px;}}
.stTabs [data-baseweb="tab-list"] {{gap: 6px;}}
.stTabs [data-baseweb="tab"] {{font-weight: 600;}}
</style>
"""


def apply_theme():
    st.markdown(CSS, unsafe_allow_html=True)
    if LOGO.exists():
        try:
            st.logo(str(LOGO), size="large")
        except TypeError:
            st.logo(str(LOGO))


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
    rows = []
    for zone in site.phases:
        rows.append({
            "chantier_id": site.nom, "region": site.region, "zone": zone, "heure": 14,
            "temp_c": site.temp_max, "vent_kmh": site.vent_max, "nb_engins": site.nb_engins,
            "nb_sous_traitants": site.nb_sous_traitants, "heures_poste": 7.0,
            "nb_quasi_accidents_7j": site.quasi_accidents_7j,
            "taux_non_conformite_paq": site.taux_non_conformite / 100,
        })
    if not rows:
        return {}
    new = R.prepare_new(pd.DataFrame(rows), prep)
    p = res["model"].predict(new[prep["feats"]])
    s = R.to_score(p, res["ref"])
    return {z: float(v) for z, v in zip(site.phases, s)}


FACTOR_LABELS = {
    "heures_poste": "Heures de poste cumulées", "nb_engins": "Engins en circulation",
    "nb_quasi_accidents_7j": "Presque-accidents (7 j)", "taux_non_conformite_paq": "Non-conformités",
    "temp_c": "Température", "vent_kmh": "Vent", "nb_sous_traitants": "Sous-traitants",
    "heure": "Heure de la journée", "zone": "Zone", "region": "Ville",
}


def _hbar(df, cat, val, color):
    return (alt.Chart(df).mark_bar(color=color, cornerRadiusEnd=4)
            .encode(x=alt.X(f"{val}:Q", title=val), y=alt.Y(f"{cat}:N", sort="-x", title=None, axis=alt.Axis(labelLimit=220)),
                    tooltip=[cat, val])
            .properties(height=36 * len(df) + 30))


# ------------------------------------------------------------------- Accueil
def home():
    st.markdown(
        '<div class="sa-hero"><h2>Le bon plan de sécurité, pour chaque chantier</h2>'
        "<p>SafeAI analyse votre chantier, identifie ses risques et vous donne le plan de prévention "
        "en quelques minutes, en commençant par <b>les mesures les plus urgentes et les moins coûteuses</b>.</p></div>",
        unsafe_allow_html=True,
    )
    cols = st.columns(3)
    cards = [
        ("1 · Voir", "Caméras, drone et photos du chef de chantier : SafeAI repère les EPI manquants et les zones à risque."),
        ("2 · Prédire", "Un modèle entraîné sur des chantiers passés estime le risque de chaque zone selon la météo, les engins et l'organisation."),
        ("3 · Agir", "Un plan d'action classé par urgence et par coût, et un briefing du matin prêt à lire à l'équipe."),
    ]
    for c, (h, p) in zip(cols, cards):
        c.markdown(f'<div class="sa-card"><h4>{h}</h4><p>{p}</p></div>', unsafe_allow_html=True)
    st.write("")
    st.markdown("#### Par où commencer ?")
    a, b, c = st.columns(3)
    a.markdown('<span class="sa-step">Chef de chantier</span><br>Onglet **🏗️ Mon chantier** : remplissez la fiche, '
               "obtenez le plan du jour et le briefing.", unsafe_allow_html=True)
    b.markdown('<span class="sa-step">Responsable HSE</span><br>Onglet **📊 Tableau de bord** : voyez les chantiers '
               "prioritaires et ce qui fait monter le risque.", unsafe_allow_html=True)
    c.markdown('<span class="sa-step">Équipe technique</span><br>Onglet **🧪 Modèle (expert)** : importez vos données '
               "et mesurez honnêtement la qualité des prévisions.", unsafe_allow_html=True)
    st.caption("Prototype de hackathon. Les données d'exemple sont simulées. SafeAI propose, le responsable HSE décide.")


# --------------------------------------------------------------- Mon chantier
def _site_form() -> Site:
    with st.form("fiche"):
        st.markdown("##### Fiche du chantier")
        c1, c2, c3 = st.columns(3)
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
        temp = c1.slider("Température max prévue (°C)", 5, 48, 34)
        vent = c2.slider("Vent max prévu (km/h)", 0, 90, 30)
        quasi = c3.number_input("Presque-accidents (7 derniers jours)", 0, 50, 2)
        nc = c4.slider("Non-conformités constatées (%)", 0, 60, 12)
        c1, c2, c3, c4, c5 = st.columns(5)
        tremies = c1.checkbox("Trémies ouvertes", True)
        echaf = c2.checkbox("Échafaudages", True)
        elec = c3.checkbox("Électricité provisoire", True)
        nuit = c4.checkbox("Travail de nuit", False)
        prof = c5.number_input("Profondeur des fouilles (m)", 0.0, 20.0, 0.0, step=0.5)
        ok = st.form_submit_button("Générer le plan de prévention", type="primary", use_container_width=True)
    site = Site(nom, region, int(etages), int(effectif), int(st_), tuple(phases), echaf, tremies, float(prof),
                elec, nuit, float(temp), float(vent), int(engins), int(quasi), float(nc))
    if ok:
        st.session_state["site"] = site
    return st.session_state.get("site")


def _quadrant_html(title, subtitle, items, bg, border):
    tag = '<span class="sa-tag">Obligatoire</span>'
    lis = "".join(
        f"<li>{r['Mesure']}{tag if r['Obligatoire'] else ''} <small>({r['Responsable']})</small></li>"
        for _, r in items.iterrows()
    ) or "<li><small>Aucune mesure</small></li>"
    return (f'<div class="sa-quad" style="background:{bg}; border:2px solid {border}">'
            f"<h4>{title} <small>· {len(items)}</small></h4><small>{subtitle}</small><ul>{lis}</ul></div>")


def mon_chantier():
    st.markdown("### 🏗️ Mon chantier")
    st.caption("Remplissez la fiche : SafeAI estime le risque de chaque zone et classe les mesures, "
               "urgentes et peu coûteuses d'abord.")
    site = _site_form()
    if site is None:
        st.info("Remplissez la fiche puis cliquez sur « Générer le plan de prévention ».")
        return
    if not site.phases:
        st.warning("Choisissez au moins une phase en cours.")
        return
    scores = zone_scores(site)
    plan = build_plan(site, scores)

    st.markdown(f"#### Résultat pour « {site.nom} »")
    k = st.columns(len(scores) + 2)
    for col, (z, s) in zip(k, scores.items()):
        niveau = "🔴 Élevé" if s >= 85 else ("🟠 Modéré" if s >= 60 else "🟢 Faible")
        col.metric(f"Risque · {ZONE_LABELS[z]}", f"{s:.0f}/100", niveau, delta_color="off")
    today = plan[plan["Priorité"] == QUADRANTS[0][0]]
    k[-2].metric("Mesures retenues", len(plan))
    k[-1].metric("À faire aujourd'hui", len(today))

    st.markdown("#### Plan de prévention : par où commencer")
    q = [plan[plan["Priorité"] == t] for t, _ in QUADRANTS]
    a, b = st.columns(2)
    a.markdown(_quadrant_html(*QUADRANTS[0], q[0], QUAD_COLORS[0], QUAD_BORDERS[0]), unsafe_allow_html=True)
    b.markdown(_quadrant_html(*QUADRANTS[1], q[1], QUAD_COLORS[1], QUAD_BORDERS[1]), unsafe_allow_html=True)
    a, b = st.columns(2)
    a.markdown(_quadrant_html(*QUADRANTS[2], q[2], QUAD_COLORS[2], QUAD_BORDERS[2]), unsafe_allow_html=True)
    b.markdown(_quadrant_html(*QUADRANTS[3], q[3], QUAD_COLORS[3], QUAD_BORDERS[3]), unsafe_allow_html=True)

    left, right = st.columns([3, 2])
    with left:
        st.markdown("##### Détail des mesures")
        show = plan[["Priorité", "Mesure", "Risque", "Criticité", "Coût", "Ordre de grandeur", "Obligatoire", "Responsable"]]
        st.dataframe(show, width="stretch", height=320)
        st.download_button("Télécharger le plan (CSV)", show.to_csv(index_label="Rang").encode("utf-8-sig"),
                           f"plan_prevention_{site.nom.replace(' ', '_')}.csv", "text/csv")
    with right:
        st.markdown("##### Briefing du matin")
        txt = briefing(site, plan)
        safe = html.escape(txt).replace("\n", "<br>")
        st.markdown(f'<div class="sa-brief">{safe}</div>', unsafe_allow_html=True)
        st.download_button("Télécharger le briefing (TXT)", txt.encode("utf-8"), "briefing.txt", "text/plain")
    with st.expander("Comment SafeAI classe les mesures ?"):
        st.markdown(
            "- **Criticité = gravité × probabilité** (1 à 16), comme dans un document unique d'évaluation des risques.\n"
            "- La **probabilité** augmente avec les conditions du chantier (étages, vent, chaleur, engins…) "
            "et avec le **score du modèle** pour la zone.\n"
            "- Une mesure est **urgente** si sa criticité est ≥ 12, ou si elle est obligatoire pour un risque très grave.\n"
            "- Ensuite on croise avec le **coût** : urgent et peu coûteux = *à faire aujourd'hui*.\n"
            "- Coûts : ordres de grandeur indicatifs. Le plan doit être validé par le responsable HSE."
        )


# --------------------------------------------------------- Tableau de bord HSE
def dashboard():
    st.markdown("### 📊 Tableau de bord HSE")
    custom = st.session_state.get("result") is not None and st.session_state.get("prep") is not None
    if custom:
        prep, res = st.session_state["prep"], st.session_state["result"]
        st.caption("Données : votre dataset (onglet 🧪 Modèle).")
    else:
        _, prep, res = reference_model()
        st.caption("Données : jeu de chantiers d'exemple (simulé). Importez vos données dans l'onglet 🧪 Modèle.")
    d, g, t = prep["d"].copy(), prep["group"], prep["target"]
    d["proba"] = res["oof"]
    agg = d.groupby(g).agg(incidents=(t, "sum"), obs=(t, "mean"), pred=("proba", "mean"))
    rank = agg["pred"].rank(pct=True)
    agg["Niveau"] = np.where(rank >= 0.8, "🔴 Prioritaire", np.where(rank >= 0.5, "🟠 À surveiller", "🟢 Standard"))

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Chantiers suivis", len(agg))
    k2.metric("Chantiers prioritaires", int((agg["Niveau"] == "🔴 Prioritaire").sum()))
    k3.metric("Incidents enregistrés", int(agg["incidents"].sum()))
    k4.metric("Taux d'incident", f"{d[t].mean():.1%}")

    a, b = st.columns([3, 2])
    with a:
        st.markdown("##### Chantiers à voir en premier")
        top = agg.sort_values("pred", ascending=False).head(10).reset_index()
        top["Risque prédit (%)"] = (top["pred"] * 100).round(1)
        top["Taux observé (%)"] = (top["obs"] * 100).round(1)
        st.dataframe(top[[g, "Niveau", "Risque prédit (%)", "Taux observé (%)", "incidents"]]
                     .rename(columns={"incidents": "Incidents", g: "Chantier"}), hide_index=True, width="stretch", height=380)
    with b:
        cat = next((c for c in prep["cats"] if "zone" in c.lower()), prep["cats"][0] if prep["cats"] else None)
        if cat:
            st.markdown(f"##### Risque moyen par {cat}")
            z = d.groupby(cat, observed=True)["proba"].mean().mul(100).round(1).reset_index()
            z.columns = ["Catégorie", "Risque (%)"]
            z["Catégorie"] = z["Catégorie"].astype(str).map(lambda v: ZONE_LABELS.get(v, v))
            st.altair_chart(_hbar(z, "Catégorie", "Risque (%)", RED), use_container_width=True)
        st.markdown("##### Ce qui fait le plus monter le risque")
        imp = res["importance"].head(6).mul(100).round(1).reset_index()
        imp.columns = ["Facteur", "Poids (%)"]
        imp["Facteur"] = imp["Facteur"].map(lambda v: FACTOR_LABELS.get(v, v))
        st.altair_chart(_hbar(imp, "Facteur", "Poids (%)", NAVY), use_container_width=True)
    st.caption("Risque prédit : estimation sur des chantiers jamais vus par le modèle (validation par chantier).")
