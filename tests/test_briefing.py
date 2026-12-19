from safeai import briefing as B
from safeai.prevention import CATALOGUE, Site, build_plan, plan_du_jour


def test_chaque_mesure_a_sa_consigne_et_sa_question():
    for m in CATALOGUE:
        c = B.consigne(m.code)
        assert c["texte"]
        q = c["verification"]
        assert len(q["choix"]) == 3 and 0 <= q["bonne"] < 3
        if m.code not in B.QUESTIONS:
            assert q["choix"][q["bonne"]] == m.risque


def test_briefing_par_equipe():
    s = Site(nom="Test", temp_max=35)
    codes = plan_du_jour(build_plan(s))
    b = B.briefing_du_matin(s, codes)
    assert b["texte"].startswith("Bonjour") and "chaud" in b["texte"]
    assert b["equipes"] and all(e["consignes"] for e in b["equipes"])


def test_llm_absent_ne_bloque_pas(monkeypatch):
    monkeypatch.delenv("SAFEAI_LLM_URL", raising=False)
    assert B.ameliorer_avec_llm(Site(), ["G4"]) is None
    monkeypatch.setenv("SAFEAI_LLM_URL", "http://127.0.0.1:9")  # port fermé
    assert B.ameliorer_avec_llm(Site(), ["G4"], timeout=0.5) is None
