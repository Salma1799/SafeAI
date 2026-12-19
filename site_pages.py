"""
SafeAI : pages inspirées de la structure de Smart AgriTwin.

- Connexion en deux parties (illustration + formulaire, compte de démonstration).
- Page Appareils : caméras, drone et capteurs du chantier, statut en ligne, ajout d'un appareil
  avec une clé affichée une seule fois (comme la page Capteurs d'AgriTwin).
- Plan du chantier : zones colorées par niveau de risque et emplacement des appareils
  (comme la carte des palmiers d'AgriTwin).
- Cloche d'alertes en haut à droite, avec lecture à voix haute des alertes critiques.
"""
import base64
import html
import json
import secrets
from datetime import datetime, timedelta

import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

import safeai_ui as UI

DEMO_EMAIL = "demo@safeai.ma"
DEMO_PASSWORD = "safeai-2026"

DEVICE_TYPES = {"Caméra fixe": "📹", "Drone": "🛸", "Téléphone du chef": "📱", "Capteur de vent": "🌬️"}

# Plan simplifié du chantier : chaque zone est un rectangle (x0, y0, x1, y1) en mètres.
ZONE_SHAPES = {
    "gros_oeuvre": (5, 5, 45, 35),
    "levage_grue": (45, 5, 75, 35),
    "fouilles": (5, 35, 45, 55),
    "general": (45, 35, 75, 55),
}


# ------------------------------------------------------------------- Connexion
def login_gate():
    """Affiche la page de connexion tant que l'utilisateur n'est pas connecté. Retourne True si connecté."""
    if st.session_state.get("user"):
        return True
    st.markdown("<style>section[data-testid='stSidebar']{display:none}</style>", unsafe_allow_html=True)
    left, right = st.columns([1.15, 1], gap="large")
    with left:
        img = UI.ASSETS / "demo_chantier.png"
        if img.exists():
            b64 = base64.b64encode(img.read_bytes()).decode()
            st.markdown(
                f'<div style="border-radius:18px; overflow:hidden; position:relative; margin-top:8px">'
                f'<img src="data:image/png;base64,{b64}" style="width:100%; display:block; filter:brightness(.82)">'
                '<div style="position:absolute; inset:auto 0 0 0; padding:60px 26px 22px 26px; color:white; '
                'background:linear-gradient(180deg, rgba(11,31,58,0) 0%, rgba(11,31,58,.92) 70%)">'
                '<div style="font-family:Plus Jakarta Sans, sans-serif; font-size:1.6rem; font-weight:800">'
                "Le bon plan de sécurité, pour chaque chantier</div>"
                '<div style="opacity:.9">Voir les risques, prédire, agir : urgent et peu coûteux d\'abord.</div>'
                "</div></div>", unsafe_allow_html=True)
    with right:
        st.write("")
        if UI.LOGO.exists():
            st.image(str(UI.LOGO), width=230)
        st.markdown("<div class='ph-title' style='margin-top:6px'>Connexion</div>"
                    "<div class='ph-sub'>Espace chef de chantier et responsable HSE</div>", unsafe_allow_html=True)
        with st.form("login"):
            email = st.text_input("E-mail", value=DEMO_EMAIL)
            pwd = st.text_input("Mot de passe", type="password", placeholder="••••••••")
            ok = st.form_submit_button("Se connecter", type="primary", use_container_width=True)
        st.caption(f"Compte de démonstration : **{DEMO_EMAIL}** / **{DEMO_PASSWORD}**")
        if ok:
            if email.strip().lower() == DEMO_EMAIL and pwd == DEMO_PASSWORD:
                st.session_state["user"] = {"email": email, "nom": "Responsable HSE", "entreprise": "Mon entreprise BTP"}
                st.rerun()
            else:
                st.error("E-mail ou mot de passe incorrect.")
    return False


def logout_button():
    with st.sidebar:
        if st.button("Se déconnecter", icon=":material/logout:", use_container_width=True):
            st.session_state.pop("user", None)
            st.rerun()


# ------------------------------------------------------------------- Appareils
def _default_devices():
    now = datetime.now()
    return [
        {"id": "CAM_ENTREE", "type": "Caméra fixe", "zone": "general", "pos": (60, 50), "vu": now - timedelta(seconds=40)},
        {"id": "CAM_GRUE", "type": "Caméra fixe", "zone": "levage_grue", "pos": (70, 12), "vu": now - timedelta(seconds=25)},
        {"id": "DRONE_01", "type": "Drone", "zone": "gros_oeuvre", "pos": (25, 20), "vu": now - timedelta(hours=3)},
        {"id": "TEL_CHEF", "type": "Téléphone du chef", "zone": "gros_oeuvre", "pos": (12, 30), "vu": now - timedelta(minutes=12)},
    ]


def devices():
    if "devices" not in st.session_state:
        st.session_state["devices"] = _default_devices()
    return st.session_state["devices"]


def status(dev, minutes=30):
    return "en ligne" if datetime.now() - dev["vu"] <= timedelta(minutes=minutes) else "hors ligne"


def _ago(t):
    s = int((datetime.now() - t).total_seconds())
    if s < 60:
        return f"il y a {s} s"
    if s < 3600:
        return f"il y a {s // 60} min"
    return f"il y a {s // 3600} h"


def devices_page():
    UI.page_header("Appareils", "Caméras, drone et téléphones qui envoient des images à SafeAI")
    devs = devices()
    on = sum(status(d) == "en ligne" for d in devs)
    c = st.columns(3)
    with c[0]:
        UI.kcard("Appareils en ligne", on, f"/ {len(devs)}", "ont envoyé une image il y a moins de 30 min", "📡",
                 UI.BLUE, 100 * on / max(1, len(devs)))
    with c[1]:
        UI.kcard("Caméras fixes", sum(d["type"] == "Caméra fixe" for d in devs), "", "entrée, grue, zones à risque", "📹", UI.NAVY)
    with c[2]:
        UI.kcard("Drone", sum(d["type"] == "Drone" for d in devs), "", "vols de contrôle (autorisation requise)", "🛸", "#C98A00")
    st.write("")
    left, right = st.columns([1.3, 1])
    with left, st.container(border=True):
        UI.title("Liste des appareils")
        for d in devs:
            stt = status(d)
            dot = "#2E9D46" if stt == "en ligne" else "#9AA3B2"
            st.markdown(
                f'<div class="alert"><div class="a-ico" style="background:#EEF3FB">{DEVICE_TYPES.get(d["type"], "📷")}</div>'
                f'<div style="flex:1"><div class="a-t">{html.escape(d["id"])} '
                f'<span style="color:{dot}; font-size:12px; font-weight:700; margin-left:6px">● {stt}</span></div>'
                f'<div class="a-c">{d["type"]} · {UI.ZONE_LABELS.get(d["zone"], d["zone"])}</div>'
                f'<div class="a-s">Dernière image : {_ago(d["vu"])}</div></div></div>', unsafe_allow_html=True)
    with right, st.container(border=True):
        UI.title("Ajouter un appareil", "Une clé est créée : elle n'est affichée qu'une seule fois")
        with st.form("add_dev", clear_on_submit=True):
            ident = st.text_input("Identifiant", placeholder="CAM_FOUILLE")
            typ = st.selectbox("Type", list(DEVICE_TYPES))
            zone = st.selectbox("Zone surveillée", list(UI.ZONE_LABELS), format_func=lambda z: UI.ZONE_LABELS[z])
            ok = st.form_submit_button("Ajouter", type="primary", use_container_width=True)
        if ok:
            ident = ident.strip().upper().replace(" ", "_")
            if not ident or any(d["id"] == ident for d in devs):
                st.error("Identifiant vide ou déjà utilisé.")
            else:
                x0, y0, x1, y1 = ZONE_SHAPES[zone]
                devs.append({"id": ident, "type": typ, "zone": zone, "pos": ((x0 + x1) / 2, (y0 + y1) / 2),
                             "vu": datetime.now() - timedelta(days=1)})
                st.success(f"{ident} ajouté. Copiez sa clé maintenant :")
                st.code("sai_" + secrets.token_urlsafe(18), language=None)
                st.caption("La clé est un mot de passe : ne la publiez pas. Clé perdue : supprimez puis recréez l'appareil.")


# ------------------------------------------------------------- Plan du chantier
def site_plan_figure(scores, devs):
    fig = go.Figure()
    for zone, (x0, y0, x1, y1) in ZONE_SHAPES.items():
        sc = scores.get(zone)
        color = "#E5E8EE" if sc is None else (UI.RED if sc >= 85 else ("#F2B705" if sc >= 60 else "#3A7BD5"))
        fig.add_shape(type="rect", x0=x0, y0=y0, x1=x1, y1=y1, line=dict(color="white", width=3),
                      fillcolor=color, opacity=0.22 if sc is not None else 0.6, layer="below")
        label = UI.ZONE_LABELS[zone] + ("" if sc is None else f"<br><b>{sc:.0f}/100</b>")
        fig.add_annotation(x=(x0 + x1) / 2, y=y0 + 5, text=label, showarrow=False,
                           font=dict(size=12, color=UI.INK))
    xs = [d["pos"][0] for d in devs]
    ys = [d["pos"][1] for d in devs]
    fig.add_trace(go.Scatter(
        x=xs, y=ys, mode="markers+text", text=[DEVICE_TYPES.get(d["type"], "📷") for d in devs],
        textfont=dict(size=18), marker=dict(size=30, color="white", line=dict(color=UI.NAVY, width=2)),
        customdata=[[d["id"], d["type"], status(d)] for d in devs],
        hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]} · %{customdata[2]}<extra></extra>"))
    fig.update_xaxes(visible=False, range=[0, 80])
    fig.update_yaxes(visible=False, range=[60, 0], scaleanchor="x")
    return fig


def site_plan_card(scores):
    with st.container(border=True):
        UI.title("Plan du chantier", "Zones colorées selon le risque du jour · appareils installés (survolez-les)")
        UI.chart(site_plan_figure(scores, devices()), height=340)


# --------------------------------------------------------- Cloche et voix
def bell(alerts):
    """Cloche en haut à droite : nombre d'alertes, et lecture à voix haute des alertes critiques."""
    crit = [a for a in alerts if a[0] == "critique"]
    texts = [f"{a[2]}. {a[3]}" for a in crit][:5]
    components.html(f"""
<div style="display:flex; justify-content:flex-end; align-items:center; gap:10px; font-family:Inter, sans-serif">
  <button id="voice" style="border:1px solid #D5DBE5; background:white; border-radius:999px; padding:6px 12px;
    font-size:13px; cursor:pointer; color:#1B1F2A">🔊 Lire les alertes</button>
  <div style="position:relative; font-size:22px">🔔
    <span style="position:absolute; top:-6px; right:-10px; background:#E30613; color:white; border-radius:999px;
      font-size:11px; font-weight:700; padding:1px 6px">{len(alerts)}</span></div>
</div>
<script>
const msgs = {json.dumps(texts, ensure_ascii=False)};
document.getElementById("voice").onclick = () => {{
  const synth = window.speechSynthesis; if (!synth) return; synth.cancel();
  const all = msgs.length ? msgs : ["Aucune alerte critique pour le moment."];
  all.forEach(t => {{ const u = new SpeechSynthesisUtterance(t); u.lang = "fr-FR"; synth.speak(u); }});
}};
</script>""", height=44)
