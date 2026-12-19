from safeai.prevention import QUADRANTS, Site, briefing, build_plan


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


def test_demo_32_mesures_possibles_6_du_jour():
    """Le chiffre du pitch : sur le chantier de démo R+5, 32 mesures possibles, 6 à faire aujourd'hui."""
    from api.demo import SITES
    from safeai.prevention import CATALOGUE, plan_du_jour
    plan = build_plan(SITES["al-amal"]["fiche"])
    assert len(CATALOGUE) > 32 and len(plan) == 32
    assert len(plan_du_jour(plan)) == 6


def test_obligatoire_tres_grave_toujours_urgent():
    plan = build_plan(Site(), {})
    oblig = plan[(plan["Obligatoire"] == "Oui") & (plan["Gravité"] == "Très grave")]
    assert (oblig["_q"] <= 1).all()


def test_danger_constate_passe_en_tete():
    plan = build_plan(Site(), {}, constats={"G1": 2})
    from safeai.prevention import plan_du_jour
    assert plan_du_jour(plan)[0] == "G1"


def test_briefing_toujours_dans_le_plan_du_jour():
    from safeai.prevention import plan_du_jour
    assert "G4" in plan_du_jour(build_plan(Site()))
