"""
Moteur d'analyse de risque chantier.
Lecture des données, préparation, validation croisée PAR CHANTIER,
comparaison à une baseline, courbe d'apprentissage, facteurs de risque
et conseils de prévention.
"""
import re
import unicodedata

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import GroupKFold, StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

SEED = 42

ADVICE = [
    (("temp", "chaleur", "canicule"),
     "Chaleur : pauses d'hydratation, travaux lourds tôt le matin, EPI respirants, zones d'ombre."),
    (("vent", "rafale"),
     "Vent : suspendre le levage et les travaux en hauteur au-dessus du seuil de vent des équipements."),
    (("pluie", "precip", "meteo"),
     "Météo : adapter le planning aux épisodes de pluie, sols glissants, drainage des fouilles."),
    (("engin", "machine", "vehicule", "camion", "grue"),
     "Engins : séparer circulation engins et piétons, baliser, signaleur, limiter les engins par zone."),
    (("poste", "fatigue", "duree", "cumul"),
     "Fatigue : limiter les heures cumulées, pauses imposées, rotation des équipes."),
    (("quasi",),
     "Quasi-accidents : analyser les causes, faire un retour d'expérience en causerie sécurité."),
    (("conform", "paq", "ecart", "non_conf"),
     "Non-conformités : audit HSE/qualité ciblé et suivi des actions correctives."),
    (("sous_trait", "soustrait", "entreprise", "interim"),
     "Co-activité : accueil sécurité, plan de prévention commun, coordination des sous-traitants."),
    (("effectif", "ouvrier", "personne", "equipe"),
     "Effectif : adapter l'encadrement et la supervision à la taille des équipes."),
    (("anciennete", "experience", "formation"),
     "Compétences : renforcer la formation et le compagnonnage des profils les moins expérimentés."),
    (("heure", "creneau", "jour", "mois", "saison"),
     "Période : renforcer la supervision aux créneaux et périodes les plus exposés."),
    (("zone", "levage", "fouille", "oeuvre", "hauteur"),
     "Zone à risque : balisage, accès contrôlé, permis de travail spécifique."),
]


# ------------------------------------------------------------------ Lecture
def _ascii(s):
    return unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()


def clean_name(c):
    c = re.sub(r"[^0-9a-zA-Z_]+", "_", _ascii(c).strip()).strip("_")
    return c or "col"


def read_table(file):
    name = getattr(file, "name", "").lower()
    if name.endswith((".xlsx", ".xls")):
        df = pd.read_excel(file)
    else:
        df = pd.read_csv(file, sep=None, engine="python")
    seen, cols = {}, []
    for c in df.columns:
        n = clean_name(c)
        if n in seen:
            seen[n] += 1
            n = f"{n}_{seen[n]}"
        else:
            seen[n] = 0
        cols.append(n)
    df.columns = cols
    return df


# ------------------------------------------------------------ Préparation
_YESNO = {"1": 1, "0": 0, "oui": 1, "non": 0, "yes": 1, "no": 0, "true": 1, "false": 0,
          "vrai": 1, "faux": 0, "o": 1, "n": 0, "1.0": 1, "0.0": 0}


def make_target(s, threshold=None):
    if s.dtype == bool:
        out = s.astype(float)
    elif pd.api.types.is_numeric_dtype(s):
        out = pd.to_numeric(s, errors="coerce")
    else:
        out = s.astype(str).str.strip().str.lower().map(_YESNO)
        if out.isna().all():
            out = pd.to_numeric(s, errors="coerce")
    vals = set(out.dropna().unique())
    if not vals <= {0, 1}:
        if threshold is None:
            raise ValueError("La cible n'est pas binaire : choisis un seuil (incident si valeur >= seuil).")
        out = (out >= threshold).astype(float).where(out.notna())
    return out


def target_is_binary(s):
    try:
        make_target(s)
        return True
    except ValueError:
        return False


def add_date_features(d, date_col):
    if not date_col or date_col not in d.columns:
        return d
    dt = pd.to_datetime(d[date_col], errors="coerce", dayfirst=True)
    if dt.notna().mean() > 0.5:
        d["date_mois"] = dt.dt.month
        d["date_jour_semaine"] = dt.dt.dayofweek
        if dt.dt.hour.nunique() > 1:
            d["date_heure"] = dt.dt.hour
    return d


def prepare(df, target, group, date_col=None, exclude=(), threshold=None):
    d = df.copy()
    d[target] = make_target(d[target], threshold)
    d = d[d[target].notna() & d[group].notna()].reset_index(drop=True)
    d[target] = d[target].astype(int)
    d[group] = d[group].astype(str)
    d = add_date_features(d, date_col)

    skip = {target, group, *exclude}
    if date_col:
        skip.add(date_col)
    nums, cats, dropped = [], [], []
    for c in list(d.columns):
        if c in skip:
            continue
        s = d[c]
        if s.dtype == bool:
            d[c] = s.astype(int)
            s = d[c]
        if pd.api.types.is_numeric_dtype(s):
            if s.nunique(dropna=True) <= 1:
                dropped.append((c, "constante"))
            elif s.is_unique and s.is_monotonic_increasing and (s.dropna() % 1 == 0).all():
                dropped.append((c, "identifiant / index"))
            else:
                nums.append(c)
        else:
            n = s.nunique(dropna=True)
            if n <= 1:
                dropped.append((c, "constante"))
            elif n > 30 or n / max(len(s), 1) > 0.5:
                dropped.append((c, "texte libre ou identifiant (trop de valeurs distinctes)"))
            else:
                d[c] = pd.Categorical(s.astype("object").where(s.notna(), "inconnu").astype(str))
                cats.append(c)
    feats = cats + nums
    if not feats:
        raise ValueError("Aucune variable explicative utilisable.")
    return {
        "d": d, "feats": feats, "nums": nums, "cats": cats, "dropped": dropped,
        "target": target, "group": group, "date_col": date_col,
        "categories": {c: list(d[c].cat.categories) for c in cats},
    }


def quality_warnings(prep):
    d, y = prep["d"], prep["d"][prep["target"]]
    w = []
    n_g = d[prep["group"]].nunique()
    if len(d) < 300:
        w.append(f"Seulement {len(d)} lignes : les résultats seront instables.")
    if n_g < 8:
        w.append(f"Seulement {n_g} chantiers : la validation « hors chantier » est peu fiable (idéal : 15 et plus).")
    if y.sum() < 30:
        w.append(f"Seulement {int(y.sum())} incidents : trop peu pour bien apprendre (idéal : 100 et plus).")
    if y.mean() > 0.5:
        w.append("Plus de la moitié des lignes sont des incidents : vérifie le sens de la colonne cible.")
    return w


def leak_check(prep):
    d, y, out = prep["d"], prep["d"][prep["target"]], []
    if y.nunique() < 2:
        return out
    for c in prep["nums"]:
        s = d[c]
        ok = s.notna()
        if ok.sum() < 20 or y[ok].nunique() < 2:
            continue
        try:
            a = roc_auc_score(y[ok], s[ok])
        except ValueError:
            continue
        if a > 0.95 or a < 0.05:
            out.append((c, max(a, 1 - a)))
    return out


# ------------------------------------------------------------- Modélisation
def params_for(n):
    return dict(objective="binary", metric="binary_logloss", learning_rate=0.05, num_leaves=15,
                min_child_samples=int(np.clip(n / 100, 5, 30)), bagging_fraction=0.8,
                bagging_freq=1, feature_fraction=0.8, seed=SEED, verbose=-1)


def make_splits(y, g, n_splits=5):
    n_g = len(np.unique(g))
    if n_g >= 3:
        return list(GroupKFold(n_splits=min(n_splits, n_g)).split(np.zeros(len(y)), y, groups=g)), True
    return list(StratifiedKFold(5, shuffle=True, random_state=SEED).split(np.zeros(len(y)), y)), False


def _fit_early(X, y, g, tr, cats, grouped, params, rounds=500):
    n_g = len(np.unique(g[tr]))
    if grouped and n_g >= 3:
        a, b = next(GroupKFold(n_splits=min(5, n_g)).split(tr, y[tr], groups=g[tr]))
        in_tr, in_es = tr[a], tr[b]
    elif not grouped:
        a, b = next(StratifiedKFold(5, shuffle=True, random_state=SEED).split(tr, y[tr]))
        in_tr, in_es = tr[a], tr[b]
    else:
        in_tr, in_es = tr, None
    dtr = lgb.Dataset(X.iloc[in_tr], y[in_tr], categorical_feature=cats)
    if in_es is None:
        m = lgb.train(params, dtr, num_boost_round=150)
        return m, 150
    des = lgb.Dataset(X.iloc[in_es], y[in_es], categorical_feature=cats, reference=dtr)
    m = lgb.train(params, dtr, num_boost_round=rounds, valid_sets=[des],
                  callbacks=[lgb.early_stopping(30, verbose=False)])
    return m, (m.best_iteration or m.current_iteration())


def metrics(y, p):
    y = np.asarray(y)
    two = len(np.unique(y)) > 1
    return {
        "auc": roc_auc_score(y, p) if two else np.nan,
        "ap": average_precision_score(y, p) if two else np.nan,
        "brier": brier_score_loss(y, p),
        "brier_naive": brier_score_loss(y, np.full(len(y), y.mean())),
        "base_rate": float(y.mean()),
    }


def calibration_table(y, p, bins=8):
    try:
        frac, mean = calibration_curve(y, p, n_bins=bins, strategy="quantile")
        return pd.DataFrame({"Prédit": mean, "Observé": frac, "Idéal": mean})
    except ValueError:
        return None


def baseline_oof(prep, splits):
    d, feats = prep["d"], prep["feats"]
    X = d[feats].copy()
    for c in prep["cats"]:
        X[c] = X[c].astype(str)
    y = d[prep["target"]].values
    oof = np.full(len(d), np.nan)
    for tr, va in splits:
        pre = ColumnTransformer([
            ("n", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), prep["nums"]),
            ("c", make_pipeline(SimpleImputer(strategy="most_frequent"),
                                OneHotEncoder(handle_unknown="ignore")), prep["cats"]),
        ])
        clf = make_pipeline(pre, LogisticRegression(max_iter=1000))
        clf.fit(X.iloc[tr], y[tr])
        oof[va] = clf.predict_proba(X.iloc[va])[:, 1]
    return oof


def learning_curve(prep, seeds=3, fracs=(0.25, 0.5, 0.75, 1.0)):
    d, feats, cats = prep["d"], prep["feats"], prep["cats"]
    g = d[prep["group"]].values
    y = d[prep["target"]].values
    X = d[feats]
    groups = np.unique(g)
    if len(groups) < 8:
        return None
    params = params_for(len(d))
    recs = []
    for s in range(seeds):
        perm = np.random.default_rng(SEED + s).permutation(groups)
        n_test = max(2, int(0.25 * len(groups)))
        test_g, pool = perm[:n_test], perm[n_test:]
        te = np.isin(g, test_g)
        if len(np.unique(y[te])) < 2:
            continue
        for f in fracs:
            k = max(2, int(round(f * len(pool))))
            tr = np.isin(g, pool[:k])
            if len(np.unique(y[tr])) < 2:
                continue
            m = lgb.train(params, lgb.Dataset(X[tr], y[tr], categorical_feature=cats), num_boost_round=120)
            recs.append({"Chantiers pour l'entraînement": k, "AUC": roc_auc_score(y[te], m.predict(X[te]))})
    if not recs:
        return None
    return pd.DataFrame(recs).groupby("Chantiers pour l'entraînement", as_index=False)["AUC"].mean()


def run_analysis(prep, with_learning_curve=True):
    d, feats, cats = prep["d"], prep["feats"], prep["cats"]
    X = d[feats]
    y = d[prep["target"]].values
    g = d[prep["group"]].values
    if y.sum() < 10 or (len(y) - y.sum()) < 10:
        raise ValueError("Il faut au moins 10 incidents et 10 lignes sans incident.")
    params = params_for(len(d))
    splits, grouped = make_splits(y, g)
    oof = np.full(len(d), np.nan)
    iters, fold_auc = [], []
    for tr, va in splits:
        m, bi = _fit_early(X, y, g, tr, cats, grouped, params)
        oof[va] = m.predict(X.iloc[va], num_iteration=bi)
        iters.append(bi)
        fold_auc.append(roc_auc_score(y[va], oof[va]) if len(np.unique(y[va])) > 1 else np.nan)
    n_rounds = max(30, int(np.mean(iters)))
    final = lgb.train(params, lgb.Dataset(X, y, categorical_feature=cats), num_boost_round=n_rounds)
    base = baseline_oof(prep, splits)
    imp = pd.Series(final.feature_importance(importance_type="gain"), index=feats)
    return {
        "oof": oof, "base_oof": base, "grouped": grouped, "n_splits": len(splits),
        "fold_auc": fold_auc, "model": final, "n_rounds": n_rounds,
        "metrics": metrics(y, oof), "base_metrics": metrics(y, base),
        "calib": calibration_table(y, oof),
        "importance": (imp / imp.sum()).sort_values(ascending=False),
        "curve": learning_curve(prep) if with_learning_curve else None,
        "ref": np.sort(oof),
    }


# ------------------------------------------------------- Scores et facteurs
def to_score(p, ref):
    return np.searchsorted(ref, p, side="right") / len(ref) * 100


def profile(score, t_haut=90, t_moyen=70):
    return np.where(score >= t_haut, "HAUT", np.where(score >= t_moyen, "MODÉRÉ", "FAIBLE"))


def contributions(model, X):
    c = model.predict(X, pred_contrib=True)
    return pd.DataFrame(c[:, :-1], columns=list(X.columns), index=X.index)


def top_factors(contrib_mean, n=3):
    pos = contrib_mean[contrib_mean > 0].sort_values(ascending=False)
    return list(pos.index[:n])


def advice_for(feature):
    f = feature.lower()
    for keys, txt in ADVICE:
        if any(k in f for k in keys):
            return txt
    return (f"« {feature} » pèse sur le risque de ce chantier : identifier avec le responsable HSE "
            "l'action corrective adaptée.")


def prepare_new(df_new, prep):
    """Applique la préparation apprise (mêmes colonnes, mêmes catégories) à de nouvelles données."""
    d = df_new.copy()
    d = add_date_features(d, prep["date_col"])
    missing = [c for c in prep["feats"] if c not in d.columns]
    if missing:
        raise ValueError("Colonnes absentes du nouveau fichier : " + ", ".join(missing))
    for c in prep["nums"]:
        d[c] = pd.to_numeric(d[c], errors="coerce")
    for c in prep["cats"]:
        s = d[c].astype("object").where(d[c].notna(), "inconnu").astype(str)
        d[c] = pd.Categorical(s, categories=prep["categories"][c])
    return d
