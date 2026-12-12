import os
import tempfile
from pathlib import Path

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"
os.environ.pop("WEB_MOT_DE_PASSE", None)

from fastapi.testclient import TestClient  # noqa: E402

from veille import stockage  # noqa: E402
from veille.analyse import institutions, nom_court, synthese  # noqa: E402
from veille.rendu import courriel_html, page_html  # noqa: E402
from veille.source import charger  # noqa: E402

EXEMPLE = str(Path(__file__).parent.parent / "data" / "exemple" / "releve_2026-12-12.json")


def test_chargement_et_comptes():
    r = charger(EXEMPLE)
    assert len(r.nouveaux) == 20 and len(r.mises_a_jour) == 12
    s = synthese(r)
    assert s.nb_internes == 10 and s.nb_firmes == 10 and s.nb_pertinents == 13


def test_institutions_composees():
    assert institutions("CNESST, Travail, Emploi et Solidarité sociale") == ["CNESST", "Travail, Emploi et Solidarité sociale"]
    assert institutions("Développement économique, Innovation et Énergie") == ["Développement économique"]
    s = synthese(charger(EXEMPLE))
    assert dict(s.institutions)["Développement économique"] == 5
    assert dict(s.institutions)["Laval"] == 4


def test_noms_courts():
    assert nom_court("LA FÉDÉRATION DES CHAMBRES DE COMMERCE DU QUÉBEC") == "FCCQ"
    assert nom_court("Association des entrepreneurs de services d’édifices Québec inc. (AESEQ)") == "AESEQ"


def test_dossiers_et_concurrent():
    s = synthese(charger(EXEMPLE))
    assert len(s.dossiers) == 5
    assert any(d.etiquette == "Concurrent" and "NATIONAL" in d.titre for d in s.dossiers)
    assert s.dossiers[0].titre.startswith("FCCQ")


def test_rendus():
    s = synthese(charger(EXEMPLE))
    html = courriel_html(s)
    assert "Veille lobbyisme" in html and "<script" not in html
    page = page_html(s, vue="internes")
    assert page.count('class="qui interne"') == 10


def test_page_web():
    stockage.enregistrer(charger(EXEMPLE))
    from veille.web import app
    c = TestClient(app)
    assert c.get("/sante").json() == {"ok": True}
    rep = c.get("/releve/2026-12-12?vue=tous&theme=Urbanisme municipal")
    assert rep.status_code == 200 and "5 mandats sur 20" in rep.text
    assert c.get("/export/2026-12-12.csv").status_code == 200
    assert c.get("/releve/2026-01-01").status_code == 404
