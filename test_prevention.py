from prevention import QUADRANTS, Site, briefing, build_plan


def test_plan_trie_urgent_et_peu_couteux_dabord():
    plan = build_plan(Site(), {"gros_oeuvre": 80, "levage_grue": 90})
    ordre = [q for q, _ in QUADRANTS]
    rangs = plan["Priorité"].map(ordre.index).tolist()
    assert rangs == sorted(rangs)
    assert plan.iloc[0]["Priorité"] == "À faire aujourd'hui"
    assert plan.iloc[0]["Coût"] == "Faible"


def test_mesures_selon_le_chantier():
    sans_grue = build_plan(Site(phases=("gros_oeuvre",)))
    assert not sans_grue["Code"].str.startswith("L").any()
    fouille = build_plan(Site(phases=("fouilles",), profondeur_fouille=2.0))
    assert "F1" in set(fouille["Code"])


def test_briefing_contient_les_mesures_du_jour():
    s = Site(nom="Test")
    plan = build_plan(s)
    txt = briefing(s, plan)
    assert "Test" in txt and "1." in txt
