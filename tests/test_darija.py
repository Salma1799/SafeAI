from safeai import darija as D
from safeai.prevention import CATALOGUE, Site, build_plan, plan_du_jour


def test_chaque_mesure_a_sa_consigne_en_darija():
    for m in CATALOGUE:
        c = D.consigne(m.code)
        assert c["latin"] and c["arabe"]
        assert any("\u0600" <= ch <= "\u06ff" for ch in c["arabe"]), m.code


def test_briefing_par_equipe():
    s = Site(nom="Test", temp_max=35)
    codes = plan_du_jour(build_plan(s))
    b = D.briefing_darija(s, codes)
    assert b["latin"].startswith("Sba7 l-khir") and "skhoun" in b["latin"]
    assert b["equipes"] and all(e["consignes"] for e in b["equipes"])


def test_llm_absent_ne_bloque_pas(monkeypatch):
    monkeypatch.delenv("SAFEAI_LLM_URL", raising=False)
    assert D.ameliorer_avec_llm(Site(), ["G4"]) is None
    monkeypatch.setenv("SAFEAI_LLM_URL", "http://127.0.0.1:9")  # port fermé
    assert D.ameliorer_avec_llm(Site(), ["G4"], timeout=0.5) is None
