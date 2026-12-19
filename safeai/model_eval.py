"""
SafeAI · test honnête du modèle de prédiction.

Règles du dossier de décision :
- séparer les chantiers d'entraînement et de test : ne jamais tester sur un chantier déjà vu
  (validation croisée **par chantier**, GroupKFold) ;
- comparer avec une **base simple** : la fréquence des incidents par zone, apprise sur les
  chantiers d'entraînement ; si le modèle ne fait pas mieux, garder la base ;
- suivre les **risques réels manqués**, les **fausses alertes par chantier et par semaine** et la
  **stabilité du classement** d'un chantier à l'autre.

Les données sont simulées tant que les chantiers pilotes n'ont pas fourni les leurs : le test
montre la méthode, pas la performance réelle.
"""
import numpy as np
from sklearn.metrics import roc_auc_score

from safeai import risk_engine as R

CRENEAUX_PAR_SEMAINE = 5  # un créneau = une demi-journée de travail observée dans une zone
PART_ALERTEE = 0.20  # on alerte sur les 20 % de créneaux jugés les plus risqués
GAIN_MINIMUM = 0.02  # en dessous de ce gain d'AUC, on garde la base simple


def _alertes(p, part=PART_ALERTEE):
    seuil = np.quantile(p, 1 - part)
    return p >= seuil


def _resume(y, p, g, alerte):
    incidents = y.sum()
    manques = int((y.astype(bool) & ~alerte).sum())
    fausses = int((~y.astype(bool) & alerte).sum())
    n_chantiers = len(np.unique(g))
    semaines = len(y) / n_chantiers / CRENEAUX_PAR_SEMAINE
    return {"auc": round(float(roc_auc_score(y, p)), 3), "incidents": int(incidents), "manques": manques,
            "detectes_pct": round(100 * (1 - manques / incidents), 1) if incidents else None,
            "fausses_alertes": fausses,
            "fausses_par_chantier_semaine": round(fausses / n_chantiers / semaines, 2)}


def evaluer(prep, res) -> dict:
    d = prep["d"]
    y = d[prep["target"]].values.astype(int)
    g = d[prep["group"]].values
    zones = d["zone"].astype(str).values
    splits, _ = R.make_splits(y, g)

    # Base simple : fréquence des incidents par zone, apprise sur les chantiers d'entraînement seulement.
    freq = np.full(len(d), np.nan)
    for tr, va in splits:
        taux = {z: y[tr][zones[tr] == z].mean() for z in np.unique(zones[tr])}
        freq[va] = [taux.get(z, y[tr].mean()) for z in zones[va]]
    # léger bruit déterministe pour départager les créneaux d'une même zone (sinon l'alerte « 20 % » n'a pas de sens)
    freq_rank = freq + np.random.default_rng(0).uniform(0, 1e-6, len(freq))

    modele = res["oof"]
    m_al, b_al = _alertes(modele), _alertes(freq_rank)
    m, b = _resume(y, modele, g, m_al), _resume(y, freq_rank, g, b_al)
    b["auc"] = round(float(roc_auc_score(y, freq)), 3)
    lr = round(float(res["metrics"]["auc"]), 3), round(float(res["base_metrics"]["auc"]), 3)

    # Stabilité : la zone classée la plus risquée est-elle la même d'un groupe de chantiers de test à l'autre ?
    tops, folds = [], []
    for i, (_, va) in enumerate(splits, 1):
        par_zone = {z: modele[va][zones[va] == z].mean() for z in np.unique(zones[va])}
        top = max(par_zone, key=par_zone.get)
        tops.append(top)
        auc_f = roc_auc_score(y[va], modele[va]) if len(np.unique(y[va])) > 1 else float("nan")
        auc_b = roc_auc_score(y[va], freq[va]) if len(np.unique(y[va])) > 1 else float("nan")
        folds.append({"groupe": i, "chantiers_test": int(len(np.unique(g[va]))), "auc_modele": round(float(auc_f), 3),
                      "auc_base": round(float(auc_b), 3), "zone_top": top})
    stab = max(tops.count(t) for t in set(tops)) / len(tops)

    gain = m["auc"] - b["auc"]
    garder = gain >= GAIN_MINIMUM and m["manques"] <= b["manques"]
    return {
        "donnees": {"chantiers": int(len(np.unique(g))), "creneaux": int(len(y)), "incidents": int(y.sum()),
                    "simulees": True, "groupes_de_test": len(splits)},
        "modele": m, "base_simple": b, "regression_logistique_auc": lr[1],
        "gain_auc": round(gain, 3), "stabilite_pct": round(100 * stab), "folds": folds,
        "part_alertee_pct": int(PART_ALERTEE * 100),
        "verdict": {"garder_le_modele": bool(garder),
                    "texte": (f"Le modèle fait mieux que la base simple sur des chantiers jamais vus (AUC {m['auc']} contre "
                              f"{b['auc']}, {b['manques'] - m['manques']} incidents manqués en moins) : on le garde pour "
                              "ordonner les priorités. Les mesures obligatoires restent décidées par les règles."
                              if garder else
                              f"Le modèle ne fait pas assez mieux que la base simple (AUC {m['auc']} contre {b['auc']}) : "
                              "on garde la base simple, comme le prévoit le test « enlevez le modèle ».")},
        "importance": [{"facteur": k, "poids": round(float(v) * 100, 1)} for k, v in res["importance"].head(6).items()],
    }
