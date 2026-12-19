"""
SafeAI · labo expert (Streamlit) : import de données réelles et réglage du modèle.
L'application principale est l'interface web (api/ + web/).
Lancer depuis la racine du dépôt :  python -m streamlit run labo/plateforme.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import streamlit as st  # noqa: E402

import safeai_ui as UI  # noqa: E402
import site_pages as SP  # noqa: E402
from expert import expert_page  # noqa: E402

st.set_page_config(page_title="SafeAI", page_icon="assets/logo.png", layout="wide")
UI.apply_theme()

if not SP.login_gate():
    st.stop()

st.logo(str(UI.LOGO_LIGHT), size="large", icon_image=str(UI.LOGO_LIGHT))
pages = {
    "Pilotage": [
        st.Page(UI.today_page, title="Aujourd'hui", icon=":material/today:", url_path="aujourdhui", default=True),
        st.Page(UI.mon_chantier, title="Mon chantier", icon=":material/construction:", url_path="mon-chantier"),
    ],
    "Surveillance": [
        st.Page(UI.alerts_page, title="Alertes", icon=":material/notifications_active:", url_path="alertes"),
        st.Page(UI.vision_page, title="Caméras", icon=":material/videocam:", url_path="cameras"),
        st.Page(SP.devices_page, title="Appareils", icon=":material/sensors:", url_path="appareils"),
        st.Page(UI.dashboard, title="Tableau de bord HSE", icon=":material/monitoring:", url_path="tableau-de-bord"),
    ],
    "Gestion": [
        st.Page(expert_page, title="Modèle (expert)", icon=":material/model_training:", url_path="modele"),
        st.Page(UI.home, title="À propos de SafeAI", icon=":material/info:", url_path="a-propos"),
    ],
}
nav = st.navigation(pages)
UI.sidebar_extras()
SP.logout_button()
nav.run()
