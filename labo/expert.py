"""SafeAI : espace expert (import de données, mesure honnête du modèle, nouveaux chantiers)."""
import numpy as np
import pandas as pd
import streamlit as st

from safeai import risk_engine as R
from safeai.train_model import generate_data


# ------------------------------------------------------------------ Outils
def guess(cols, keywords, default=0):
    for kw in keywords:
        for i, c in enumerate(cols):
            if kw in c.lower():
                return i
    return default


def verdict(auc):
    if np.isnan(auc):
        return "non calculable"
    if auc < 0.6:
        return "faible (peu mieux que le hasard)"
    if auc < 0.7:
        return "modeste"
    if auc < 0.8:
        return "correct"
    return "bon"


def reset_results():
    for k in ("result",):
        st.session_state.pop(k, None)


def csv_bytes(df):
    return df.to_csv(index=False).encode("utf-8-sig")



def expert_page():
    from safeai_ui import page_header
    page_header("Modèle (expert)", "Pour l'équipe technique : importer des données de chantiers, mesurer honnêtement "
                "la qualité des prévisions et améliorer le modèle")
    with st.expander("Seuils des profils de risque (score 0-100)"):
        s1, s2 = st.columns(2)
        T_HAUT = s1.slider("HAUT si score ≥", 50, 99, 90)
        T_MOYEN = s2.slider("MODÉRÉ si score ≥", 10, T_HAUT - 1, min(70, T_HAUT - 1))
    tabs = st.tabs(["1️⃣ Données", "2️⃣ Mesurer les prévisions", "3️⃣ Chantiers et prévention",
                    "4️⃣ Nouveaux chantiers", "ℹ️ Méthode"])

    # ===================================================================== 1. Données
    with tabs[0]:
        c1, c2 = st.columns([2, 1])
        with c1:
            up = st.file_uploader("Importe ton dataset (CSV ou Excel)", type=["csv", "xlsx", "xls"], key="up_main")
            if up is not None:
                key = (up.name, up.size)
                if st.session_state.get("_src") != key:
                    try:
                        st.session_state["df"] = R.read_table(up)
                        st.session_state["_src"] = key
                        reset_results()
                    except Exception as e:
                        st.error(f"Lecture impossible : {e}")
        with c2:
            st.write("")
            if st.button("Utiliser le jeu d'exemple (simulé)", key="btn_sample"):
                st.session_state["df"] = generate_data()
                st.session_state["_src"] = "exemple"
                reset_results()
            st.download_button("Télécharger un modèle de fichier CSV",
                               csv_bytes(generate_data().head(30)), "modele_dataset.csv", "text/csv")

        with st.expander("Quel format de fichier ?"):
            st.markdown(
                "- **1 ligne = 1 observation** (un chantier, une zone, un créneau ou une journée).\n"
                "- Une colonne qui **identifie le chantier** (ex. `chantier_id`).\n"
                "- Une colonne **à prédire** : incident ou quasi-accident (`0/1` ou `oui/non`). "
                "Si c'est un nombre (ex. nombre d'accidents), tu choisiras un seuil.\n"
                "- Toutes les autres colonnes sont des **variables explicatives** (météo, engins, heures, "
                "effectif, sous-traitants, non-conformités...), détectées automatiquement.\n"
                "- Une colonne **date** est facultative : le mois, le jour de semaine et l'heure en sont extraits.\n"
                "- Idéal : au moins 15 chantiers et 100 incidents."
            )

        df = st.session_state.get("df")
        if df is None:
            st.info("Importe un fichier ou clique sur « Utiliser le jeu d'exemple » pour commencer.")
        else:
            st.markdown(f"**Aperçu** : {len(df):,} lignes · {df.shape[1]} colonnes")
            st.dataframe(df.head(50), width="stretch", height=230)
            cols = list(df.columns)
            a, b, c = st.columns(3)
            group_col = a.selectbox("Colonne qui identifie le chantier", cols, index=guess(cols, ["chantier", "site", "projet"]))
            t_idx = guess([x for x in cols if x != group_col], ["target", "incident", "accident", "cible"])
            target_opts = [x for x in cols if x != group_col]
            target_col = b.selectbox("Colonne à prédire (incident)", target_opts, index=t_idx)
            date_opts = ["(aucune)"] + [x for x in cols if x not in (group_col, target_col)]
            d_idx = guess(date_opts[1:], ["date", "timestamp"], default=-1) + 1
            date_sel = c.selectbox("Colonne date (facultatif)", date_opts, index=max(d_idx, 0))
            date_col = None if date_sel == "(aucune)" else date_sel
            exclude = st.multiselect("Colonnes à ignorer (identifiants, texte libre, colonnes qui « trichent »)",
                                     [x for x in cols if x not in (group_col, target_col)])
            threshold = None
            if not R.target_is_binary(df[target_col]):
                threshold = st.number_input("La cible n'est pas 0/1 : incident si valeur ≥", value=1.0)

            sig = (st.session_state.get("_src"), group_col, target_col, date_col, tuple(exclude), threshold)
            try:
                prep = R.prepare(df, target_col, group_col, date_col, exclude, threshold)
                if st.session_state.get("_sig") != sig:
                    st.session_state["_sig"] = sig
                    reset_results()
                st.session_state["prep"] = prep
                d = prep["d"]
                k1, k2, k3, k4 = st.columns(4)
                k1.metric("Lignes", f"{len(d):,}")
                k2.metric("Chantiers", d[group_col].nunique())
                k3.metric("Incidents", int(d[target_col].sum()))
                k4.metric("Taux d'incident", f"{d[target_col].mean():.1%}")
                st.success(f"{len(prep['feats'])} variables explicatives utilisées : " + ", ".join(prep["feats"]))
                if prep["dropped"]:
                    st.caption("Ignorées automatiquement : " + " · ".join(f"{c} ({why})" for c, why in prep["dropped"]))
                for w in R.quality_warnings(prep):
                    st.warning(w)
                for col, a_ in R.leak_check(prep):
                    st.error(f"⚠️ **Fuite de données probable** : « {col} » prédit presque parfaitement la cible "
                             f"(AUC seule = {a_:.2f}). Si cette colonne n'est connue qu'après l'incident, "
                             "ajoute-la aux colonnes à ignorer.")
                st.info("Étape suivante : onglet **2️⃣ Mesurer les prévisions**.")
            except Exception as e:
                st.session_state.pop("prep", None)
                st.error(str(e))

    # ============================================================ 2. Mesurer les prévisions
    with tabs[1]:
        prep = st.session_state.get("prep")
        if prep is None:
            st.info("Prépare d'abord tes données dans l'onglet 1.")
        else:
            lc = st.checkbox("Calculer aussi la courbe d'apprentissage (un peu plus long)", value=True)
            if st.button("▶️ Lancer l'analyse", type="primary", key="btn_run"):
                with st.spinner("Entraînement et validation par chantier..."):
                    try:
                        st.session_state["result"] = R.run_analysis(prep, with_learning_curve=lc)
                    except Exception as e:
                        st.error(str(e))
            res = st.session_state.get("result")
            if res is None:
                st.info("Clique sur « Lancer l'analyse ».")
            else:
                m, bm = res["metrics"], res["base_metrics"]
                if not res["grouped"]:
                    st.warning("Moins de 3 chantiers : la validation n'est PAS faite « hors chantier » "
                               "(résultats optimistes).")
                st.subheader("Qualité des prévisions sur des chantiers jamais vus")
                k1, k2, k3 = st.columns(3)
                k1.metric("AUC (discrimination)", f"{m['auc']:.3f}", f"{m['auc'] - bm['auc']:+.3f} vs modèle simple")
                k2.metric("Brier (probabilités)", f"{m['brier']:.4f}",
                          f"{m['brier'] - m['brier_naive']:+.4f} vs taux moyen", delta_color="inverse")
                k3.metric("Précision moyenne", f"{m['ap']:.3f}", f"taux de base {m['base_rate']:.1%}", delta_color="off")
                st.markdown(f"**Verdict : {verdict(m['auc'])}.** L'AUC mesure la capacité à classer les situations "
                            "à risque au-dessus des autres (0,5 = hasard, 1 = parfait).")

                comp = pd.DataFrame({
                    "Modèle": ["LightGBM (arbres)", "Régression logistique (simple)"],
                    "AUC": [m["auc"], bm["auc"]], "Brier": [m["brier"], bm["brier"]],
                    "Précision moyenne": [m["ap"], bm["ap"]],
                }).round(3)
                st.dataframe(comp, hide_index=True, width="stretch")

                st.subheader("Que faire pour améliorer ?")
                tips = []
                if bm["auc"] >= m["auc"] - 0.01:
                    tips.append("Le modèle simple fait **aussi bien** que LightGBM : avec peu de données, garde le "
                                "plus simple et plus explicable. Le gain viendra de **meilleures variables**.")
                if m["auc"] < 0.65:
                    tips.append("Pouvoir de prédiction faible : il manque probablement des variables explicatives "
                                "(effectif, météo, type de travaux, ancienneté, planning...) ou des données.")
                if m["brier"] >= m["brier_naive"]:
                    tips.append("Les probabilités ne sont pas meilleures qu'un taux moyen constant : "
                                "utilise le **classement** des risques, pas la valeur de la probabilité.")
                cv = res["curve"]
                if cv is not None and len(cv) >= 2:
                    gain = cv["AUC"].iloc[-1] - cv["AUC"].iloc[0]
                    tips.append("La courbe d'apprentissage **monte encore** : ajouter des chantiers va améliorer le modèle."
                                if gain > 0.02 else
                                "La courbe d'apprentissage **stagne** : ajoute plutôt de nouvelles variables que de nouveaux chantiers.")
                fa = pd.Series(res["fold_auc"]).dropna()
                if len(fa) > 1 and fa.max() - fa.min() > 0.15:
                    tips.append("Les performances varient beaucoup d'un groupe de chantiers à l'autre : "
                                "les chantiers sont hétérogènes, il faut plus de chantiers.")
                if not tips:
                    tips.append("Résultats cohérents. Valide sur de nouveaux chantiers (onglet 4).")
                for t in tips:
                    st.markdown("- " + t)

                g1, g2 = st.columns(2)
                with g1:
                    st.markdown("**Calibration** : probabilité prédite vs fréquence observée (la diagonale = idéal)")
                    if res["calib"] is not None:
                        st.line_chart(res["calib"].set_index("Prédit")[["Observé", "Idéal"]])
                with g2:
                    st.markdown("**Variables qui pèsent le plus dans le modèle**")
                    st.bar_chart(res["importance"].head(10))
                if cv is not None:
                    st.markdown("**Courbe d'apprentissage** : AUC sur des chantiers jamais vus selon le nombre de "
                                "chantiers utilisés pour apprendre")
                    st.line_chart(cv.set_index("Chantiers pour l'entraînement"))
                st.markdown("**AUC par groupe de chantiers (validation croisée)**")
                st.bar_chart(pd.Series(res["fold_auc"], index=[f"Groupe {i + 1}" for i in range(len(res["fold_auc"]))]))

    # ======================================================= 3. Chantiers et prévention
    with tabs[2]:
        prep, res = st.session_state.get("prep"), st.session_state.get("result")
        if prep is None or res is None:
            st.info("Lance d'abord l'analyse dans l'onglet 2.")
        else:
            d, gcol, tcol = prep["d"].copy(), prep["group"], prep["target"]
            d["proba"] = res["oof"]
            d["score"] = R.to_score(d["proba"].values, res["ref"])
            d["haut"] = d["score"] >= T_HAUT
            agg = d.groupby(gcol).agg(
                Lignes=(tcol, "size"), Incidents=(tcol, "sum"), obs=(tcol, "mean"),
                pred=("proba", "mean"), part_haut=("haut", "mean"), Score_max=("score", "max"))
            agg["Taux observé (%)"] = (agg["obs"] * 100).round(1)
            agg["Risque prédit (%)"] = (agg["pred"] * 100).round(1)
            agg["Créneaux HAUT (%)"] = (agg["part_haut"] * 100).round(0)
            agg["Écart observé − prédit (pts)"] = (agg["Taux observé (%)"] - agg["Risque prédit (%)"]).round(1)
            rank = agg["pred"].rank(pct=True)
            agg["Niveau"] = np.where(rank >= 0.8, "🔴 Prioritaire", np.where(rank >= 0.5, "🟠 À surveiller", "🟢 Standard"))
            agg = agg.sort_values("pred", ascending=False)
            table = agg[["Niveau", "Lignes", "Incidents", "Taux observé (%)", "Risque prédit (%)",
                         "Créneaux HAUT (%)", "Score_max", "Écart observé − prédit (pts)"]].reset_index()
            table["Score_max"] = table["Score_max"].round(0)

            st.subheader("Classement des chantiers (prévisions hors chantier)")
            st.dataframe(table, hide_index=True, width="stretch", height=300)
            st.download_button("Télécharger le classement (CSV)", csv_bytes(table), "classement_chantiers.csv", "text/csv")
            st.caption("Un grand écart (observé bien au-dessus du prédit) signale un chantier où le modèle sous-estime "
                       "le risque : il manque une variable propre à ce chantier.")
            st.markdown("**Risque prédit vs taux observé (20 chantiers les plus exposés)**")
            st.bar_chart(table.set_index(gcol)[["Taux observé (%)", "Risque prédit (%)"]].head(20))

            st.divider()
            st.subheader("Analyse d'un chantier et prévention")
            ch = st.selectbox("Chantier", list(table[gcol]), key="sel_chantier")
            rows = d[d[gcol] == ch]
            contrib = R.contributions(res["model"], rows[prep["feats"]])
            factors = R.top_factors(contrib.mean(), 3)
            r = agg.loc[ch]
            a1, a2, a3 = st.columns(3)
            a1.metric("Niveau", r["Niveau"])
            a2.metric("Risque prédit moyen", f"{r['Risque prédit (%)']:.1f} %")
            a3.metric("Taux d'incident observé", f"{r['Taux observé (%)']:.1f} %")
            if factors:
                st.markdown("**Facteurs qui augmentent le plus le risque sur ce chantier, et actions de prévention :**")
                for f in factors:
                    if f in prep["nums"]:
                        ctx = f"moyenne {rows[f].mean():.2f} ici contre {d[f].mean():.2f} sur l'ensemble"
                    else:
                        ctx = f"valeur la plus fréquente : {rows[f].mode().iloc[0]}"
                    st.markdown(f"- **{f}** ({ctx}) → {R.advice_for(f)}")
            else:
                st.success("Aucun facteur n'augmente le risque de ce chantier au-dessus de la moyenne.")
            if prep["cats"]:
                by = st.selectbox("Détailler le risque de ce chantier par", prep["cats"], key="sel_by")
                det = (rows.groupby(by, observed=True)
                       .agg(Lignes=(tcol, "size"), Incidents=(tcol, "sum"), Risque_prédit=("proba", "mean"))
                       .assign(Risque_prédit=lambda x: (x["Risque_prédit"] * 100).round(1))
                       .rename(columns={"Risque_prédit": "Risque prédit (%)"})
                       .sort_values("Risque prédit (%)", ascending=False))
                st.dataframe(det, width="stretch")
            st.caption("Ces actions sont des pistes générales de prévention liées aux variables détectées. "
                       "Elles ne remplacent pas l'analyse du responsable HSE.")

    # ========================================================= 4. Nouveaux chantiers
    with tabs[3]:
        prep, res = st.session_state.get("prep"), st.session_state.get("result")
        if prep is None or res is None:
            st.info("Lance d'abord l'analyse dans l'onglet 2.")
        else:
            st.markdown("Importe un fichier de **nouveaux chantiers** avec les mêmes colonnes. Le modèle ne les a "
                        "jamais vus : si le fichier contient aussi la colonne cible, c'est la mesure la plus honnête "
                        "de sa qualité réelle.")
            up2 = st.file_uploader("Fichier de nouveaux chantiers (CSV ou Excel)", type=["csv", "xlsx", "xls"], key="up_new")
            if up2 is not None:
                try:
                    new_raw = R.read_table(up2)
                    new = R.prepare_new(new_raw, prep)
                    p = res["model"].predict(new[prep["feats"]])
                    score = R.to_score(p, res["ref"])
                    out = new_raw.copy()
                    out["proba_incident"] = p.round(4)
                    out["score_risque"] = score.round(1)
                    out["profil"] = R.profile(score, T_HAUT, T_MOYEN)
                    st.success(f"{len(out):,} lignes scorées.")
                    prof = pd.Series(out["profil"]).value_counts()
                    p1, p2, p3 = st.columns(3)
                    p1.metric("🔴 HAUT", int(prof.get("HAUT", 0)))
                    p2.metric("🟠 MODÉRÉ", int(prof.get("MODÉRÉ", 0)))
                    p3.metric("🟢 FAIBLE", int(prof.get("FAIBLE", 0)))
                    st.dataframe(out.sort_values("score_risque", ascending=False).head(200), hide_index=True,
                                 width="stretch", height=300)
                    st.download_button("Télécharger les prévisions (CSV)", csv_bytes(out), "previsions.csv", "text/csv")

                    has_target = prep["target"] in new_raw.columns
                    if has_target:
                        thr = st.session_state.get("_sig", (None,) * 6)[5]
                        try:
                            y_new = R.make_target(new_raw[prep["target"]], thr)
                            ok = y_new.notna().values
                            y_new = y_new[ok].astype(int).values
                            if len(np.unique(y_new)) > 1:
                                mm = R.metrics(y_new, p[ok])
                                st.subheader("Mesure sur ces nouveaux chantiers")
                                q1, q2, q3 = st.columns(3)
                                q1.metric("AUC", f"{mm['auc']:.3f}", f"vs {res['metrics']['auc']:.3f} en validation")
                                q2.metric("Brier", f"{mm['brier']:.4f}", f"{mm['brier'] - mm['brier_naive']:+.4f} vs taux moyen",
                                          delta_color="inverse")
                                q3.metric("Taux d'incident réel", f"{mm['base_rate']:.1%}")
                                st.markdown(f"**Verdict : {verdict(mm['auc'])}.**")
                                cal = R.calibration_table(y_new, p[ok])
                                if cal is not None:
                                    st.line_chart(cal.set_index("Prédit")[["Observé", "Idéal"]])
                            else:
                                st.info("La colonne cible ne contient qu'une seule valeur : mesure impossible.")
                        except ValueError as e:
                            st.info(str(e))

                        st.divider()
                        st.markdown("**Boucle d'amélioration** : ajoute ces chantiers à ton dataset, puis relance "
                                    "l'analyse (onglet 2) pour voir si les prévisions progressent.")
                        if st.button("➕ Ajouter ces chantiers au dataset d'entraînement", key="btn_append"):
                            base_df = st.session_state["df"]
                            overlap = set(base_df[prep["group"]].astype(str)) & set(new_raw[prep["group"]].astype(str))
                            st.session_state["df"] = pd.concat([base_df, new_raw], ignore_index=True)
                            reset_results()
                            msg = f"Dataset passé à {len(st.session_state['df']):,} lignes. Relance l'analyse dans l'onglet 2."
                            if overlap:
                                msg += f" Attention : {len(overlap)} identifiant(s) de chantier existaient déjà."
                            st.success(msg)
                except ValueError as e:
                    st.error(str(e))
                except Exception as e:
                    st.error(f"Erreur : {e}")

    # ======================================================================== 5. Méthode
    with tabs[4]:
        st.markdown(
            """
    ### Comment ça marche
    - **Modèle** : LightGBM (arbres de décision boostés), comparé à une **régression logistique** simple.
    - **Validation « hors chantier »** : les chantiers sont répartis en groupes ; le modèle est testé sur des chantiers
      qu'il n'a jamais vus. C'est ce qui évite les résultats trop optimistes.
    - **Early stopping** sur un sous-ensemble interne : l'évaluation n'est pas faussée.
    - **Mesures** : AUC (classement des risques), Brier (qualité des probabilités), calibration (fiabilité du « 30 % »).
    - **Score 0-100** : rang du risque prédit par rapport aux autres situations. Les profils HAUT / MODÉRÉ / FAIBLE
      dépendent des seuils réglables dans la barre latérale.
    - **Facteurs de risque** : contributions du modèle (par chantier), traduites en actions de prévention.
    - **Courbe d'apprentissage** : montre si ajouter des chantiers améliore vraiment le modèle.

    ### Limites à dire clairement
    - Un modèle statistique **n'établit pas de causalité** : il repère des associations dans les données fournies.
    - La qualité dépend des données : peu de chantiers ou d'incidents = résultats instables.
    - Les conseils de prévention sont **génériques** et ne remplacent ni le responsable HSE ni la réglementation.
    - Si les données sont simulées, les performances ne prouvent rien sur le terrain.
    - Les données de personnes (localisation, identité) exigent consentement et cadre de confidentialité.
    """
        )
