"""
Entraînement du modèle de risque pour le bracelet de sécurité chantier.
Données SIMULÉES : le modèle démontre la méthode, pas la performance réelle.

Lancer :  python train_model.py
Sortie  :  risk_model.joblib (modèle final + seuils + métadonnées)
"""
import numpy as np
import pandas as pd
import lightgbm as lgb
import joblib
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score, brier_score_loss
from sklearn.calibration import calibration_curve

SEED = 42
REGIONS = ["casablanca", "bouskoura", "rabat", "tanger"]
ZONES = ["gros_oeuvre", "levage_grue", "fouilles"]
CAT_COLS = ["region", "zone"]
NUM_COLS = [
    "heure", "temp_c", "vent_kmh", "nb_engins", "nb_sous_traitants",
    "heures_poste", "nb_quasi_accidents_7j", "taux_non_conformite_paq",
]
FEATURES = CAT_COLS + NUM_COLS


def generate_data(n_chantiers=60, n_creneaux=30, seed=SEED):
    rng = np.random.default_rng(seed)
    rows = []
    for c in range(1, n_chantiers + 1):
        region = rng.choice(REGIONS)
        nb_st = int(rng.integers(1, 6))
        taux_nc = float(rng.uniform(0.02, 0.35))
        for zone in ZONES:
            for _ in range(n_creneaux):
                heure = int(rng.integers(7, 18))
                # la température dépend de l'heure (pic en début d'après-midi)
                temp = float(rng.normal(20 + 9 * np.exp(-((heure - 14) ** 2) / 12), 4))
                vent = float(max(0, rng.normal(18, 8)))
                engins = int(rng.integers(0, 5))
                # les heures de poste cumulées augmentent au fil de la journée
                h_poste = float(np.clip(heure - 7 + rng.normal(0, 1), 1, 10))
                # les quasi-accidents sont plus fréquents si la conformité est faible
                quasi = int(rng.poisson(0.4 + 3.0 * taux_nc))

                logit = (
                    -4.6
                    + 0.05 * max(0.0, temp - 30.0)
                    + 0.05 * max(0.0, vent - 30.0)
                    + 0.30 * engins
                    + 0.12 * h_poste
                    + 0.25 * quasi
                    + 2.2 * taux_nc
                    + 0.10 * nb_st
                    + (0.45 if zone == "levage_grue" else 0.0)
                    + (0.30 if (zone == "levage_grue" and vent > 35) else 0.0)
                )
                p = 1 / (1 + np.exp(-logit))
                rows.append({
                    "chantier_id": f"CH_{c:03d}", "region": region, "zone": zone,
                    "heure": heure, "temp_c": temp, "vent_kmh": vent,
                    "nb_engins": engins, "nb_sous_traitants": nb_st,
                    "heures_poste": h_poste, "nb_quasi_accidents_7j": quasi,
                    "taux_non_conformite_paq": taux_nc,
                    "target_incident": int(rng.binomial(1, p)),
                })
    return pd.DataFrame(rows)


def to_X(df):
    X = df[FEATURES].copy()
    X["region"] = pd.Categorical(X["region"], categories=REGIONS)
    X["zone"] = pd.Categorical(X["zone"], categories=ZONES)
    return X


PARAMS = {
    "objective": "binary",
    "metric": "binary_logloss",
    "learning_rate": 0.05,
    "num_leaves": 15,
    "min_child_samples": 30,
    "bagging_fraction": 0.8,
    "bagging_freq": 1,
    "feature_fraction": 0.8,
    "seed": SEED,
    "verbose": -1,
}


def main():
    df = generate_data()
    X = to_X(df)
    y = df["target_incident"].values
    groups = df["chantier_id"].values
    print(f"Lignes : {len(df)} | taux d'incident : {y.mean():.1%}")

    # Validation croisée groupée par chantier (aucun chantier dans train ET val)
    oof = np.zeros(len(df))
    best_iters = []
    for fold, (tr, va) in enumerate(GroupKFold(n_splits=5).split(X, y, groups), 1):
        # split interne pour l'early stopping : le fold de validation reste "propre"
        in_tr, in_es = next(GroupKFold(n_splits=5).split(X.iloc[tr], y[tr], groups=groups[tr]))
        in_tr, in_es = tr[in_tr], tr[in_es]
        dtr = lgb.Dataset(X.iloc[in_tr], y[in_tr], categorical_feature=CAT_COLS)
        des = lgb.Dataset(X.iloc[in_es], y[in_es], categorical_feature=CAT_COLS, reference=dtr)
        m = lgb.train(PARAMS, dtr, num_boost_round=500, valid_sets=[des],
                      callbacks=[lgb.early_stopping(30, verbose=False)])
        best_iters.append(m.best_iteration or 100)
        oof[va] = m.predict(X.iloc[va], num_iteration=m.best_iteration)

    auc = roc_auc_score(y, oof)
    brier = brier_score_loss(y, oof)
    base = brier_score_loss(y, np.full(len(y), y.mean()))
    print(f"OOF ROC-AUC : {auc:.3f} | Brier : {brier:.4f} (référence naïve : {base:.4f})")

    frac_pos, mean_pred = calibration_curve(y, oof, n_bins=10, strategy="quantile")
    print("\nCalibration (prédit -> observé) :")
    for p, o in zip(mean_pred, frac_pos):
        print(f"  {p:6.1%} -> {o:6.1%}")

    # Modèle final sur toutes les données, nombre de rounds = moyenne des folds
    n_rounds = int(np.mean(best_iters))
    final = lgb.train(PARAMS, lgb.Dataset(X, y, categorical_feature=CAT_COLS),
                      num_boost_round=n_rounds)

    # Score 0-100 = rang percentile du risque dans la distribution de référence (OOF)
    ref = np.sort(oof)
    q_haut, q_moyen = np.quantile(oof, [0.90, 0.70])
    importance = dict(zip(FEATURES, final.feature_importance(importance_type="gain").tolist()))

    joblib.dump({
        "model": final, "features": FEATURES, "regions": REGIONS, "zones": ZONES,
        "ref_preds": ref, "q_haut": float(q_haut), "q_moyen": float(q_moyen),
        "metrics": {"auc": float(auc), "brier": float(brier), "base_rate": float(y.mean())},
        "importance": importance,
    }, "risk_model.joblib")
    print(f"\nModèle final ({n_rounds} arbres) sauvegardé dans risk_model.joblib")


if __name__ == "__main__":
    main()
