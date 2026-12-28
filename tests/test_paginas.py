import json, re
from datetime import date
from pathlib import Path

import pytest

import bouw
from thtx.paginas import training

HIER = Path(__file__).parent.parent


def klaar(f, btw="onbekend"):
    f["btw"] = btw
    for x in f["extras"]:
        x["klaar"] = True
    return f


@pytest.fixture
def t():
    return json.loads((HIER / "tekst/ai-voor-managers.json").read_text())


@pytest.fixture
def gebouwd(f, tmp_path):
    paden = bouw.bouw(tmp_path, live=False, vandaag=date(2027, 1, 1), f=klaar(f))
    return tmp_path, paden


def test_paden(gebouwd):
    uit, paden = gebouwd
    assert paden == ["", "ai-voor-managers/", "privacy/"] and (uit / "404.html").exists()


def test_training(gebouwd):
    h = (gebouwd[0] / "ai-voor-managers/index.html").read_text()
    assert "<title>AI voor managers: training AI-strategie in 3 dagen</title>" in h
    assert h.count("<h1") == 1 and "AI voor managers" in re.search(r"<h1.*?</h1>", h, re.S)[0]
    assert "8,7" in h and "3 deelnemers" not in h
    assert "Super actueel onderwerp op mijn werk." in h and h.count("Deelnemer, december 2026") == 1
    assert "€\u00a02.650" in h and "€\u00a015.900" in h
    assert "Meld je aan voor de eerste training" in h
    assert '<link rel="canonical" href="https://thtx.nl/ai-voor-managers/">' in h


def test_volgorde(gebouwd):
    h = (gebouwd[0] / "ai-voor-managers/index.html").read_text()
    assert re.findall(r'<section id="([a-z-]+)"', h) == [
        "vier-vragen", "prijs", "voor-wie", "lesdagen", "extras", "kijk-mee", "trainer", "ervaringen", "data", "team", "vragen", "aanvraag"]


def test_datum_op_de_pagina(f, t):
    f["startdata"] = [{"dagen": ["2027-06-01", "2027-06-15", "2027-06-29"], "plaats": "Utrecht", "terugkomuur": "2027-09-27", "plekken": None}]
    h = training(f, t, date(2027, 1, 1))
    assert all(x in h for x in ("1 juni 2027", "15 juni 2027", "29 juni 2027", "Utrecht"))
    assert "27 september 2027" not in h  # het terugkomuur is nog niet klaar
    assert "Meld je aan voor de eerste training" not in h and "plekken" not in h
    assert "27 september 2027" in training(klaar(f), t, date(2027, 1, 1))


def test_extra_die_niet_klaar_is_staat_nergens(f, t):
    h = training(f, t, date(2027, 1, 1))
    assert 'id="extras"' not in h
    assert not [w for w in ("Gemini", "playbook", "terugkomuur", "Terugkomuur", "gesprek vooraf", "Gesprek vooraf") if w in h]


def test_live_stopt_bij_open_punten(f, tmp_path):
    with pytest.raises(SystemExit) as fout:
        bouw.bouw(tmp_path, live=True, vandaag=date(2027, 1, 1), f=f)
    assert "btw is onbekend" in str(fout.value) and "Wat als de training niet doorgaat?" in str(fout.value)


def test_noindex_alleen_buiten_live(f, gebouwd, tmp_path_factory, monkeypatch):
    assert 'content="noindex"' in (gebouwd[0] / "index.html").read_text()
    monkeypatch.setattr(bouw, "open_punten", lambda *_: [])
    live = tmp_path_factory.mktemp("live")
    bouw.bouw(live, live=True, vandaag=date(2027, 1, 1), f=klaar(f, "21"))
    assert "noindex" not in (live / "index.html").read_text()


def test_home_toont_de_foto_tussen_kop_en_uitleg():
    import json
    from pathlib import Path

    from thtx.feiten import laad
    from thtx.paginas import home
    hier = Path(__file__).parent.parent
    h = home(laad(hier / "gegevens/ai-voor-managers.json"), *(json.loads((hier / f"tekst/{n}.json").read_text()) for n in ("home", "ai-voor-managers")))
    assert h.index("<h1>") < h.index('src="beeld/jasje-donker.webp"') < h.index('class="zin"') < h.index('class="knop"')
    assert 'width="900" height="1200" alt=""' in h and "lazy" not in h
    assert h.count('class="knop"') == 1  # één gele knop


def test_kop_heeft_logo_met_streep_en_belofte(gebouwd):
    uit, _ = gebouwd
    for pad in ("index.html", "ai-voor-managers/index.html", "privacy/index.html", "404.html"):
        kop = (uit / pad).read_text().split('<header class="kop">')[1].split("</header>")[0]
        assert re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", kop)).strip().startswith("THTX door Business Data Solutions Training Business Excellence")
        assert '<p class="belofte" lang="en">' in kop
        assert "<nav" not in kop and kop.count("<a ") == 1  # alleen het logo, geen menu


def test_home_heeft_onder_de_belofte_direct_de_knop_alle_trainingen(gebouwd):
    h = (gebouwd[0] / "index.html").read_text()
    assert h.index("Leer leiden met AI</h1>") < h.index('class="zin"')
    assert '<p class="zin">Krijg grip op AI, maak scherpe keuzes</p><a class="knop" href="#trainingen">Alle trainingen</a>' in h


def test_home_gaat_alleen_over_de_training(gebouwd):
    h = (gebouwd[0] / "index.html").read_text()
    assert "laten bouwen" not in h and h.count("<section") == 2


def test_home_toont_trainingen_met_resultaat_en_bewijs(gebouwd):
    h = (gebouwd[0] / "index.html").read_text()
    training, bewijs = h.split('<section id="trainingen"')[1].split("</section>")[0], h.split('<section id="ervaringen"')[1].split("</section>")[0]
    assert ">Trainingen</h2>" in training and "<h3>AI voor managers</h3>" in training and 'href="ai-voor-managers/"' in training
    assert 'class="deck"' in training and "ingevuld voor een verzonnen bedrijf" in training
    assert "THTX: AI-trainingen voor directie, MT en managers</title>" in h  # home gaat over het hele aanbod
    assert "Deelnemers geven AI voor managers een 8,7" in bewijs and "Deelnemer, december 2026" in bewijs and bewijs.count("“") == 1


def test_training_toont_foto_bij_voor_wie(gebouwd):
    uit, _ = gebouwd
    h = (uit / "ai-voor-managers/index.html").read_text()
    blok = h.split('<section id="voor-wie"')[1].split("</section>")[0]
    assert '<img src="../beeld/blazer-taupe.webp" width="900" height="1200" alt="" loading="lazy">' in blok
    assert h.count("blazer-taupe") == 1 and (uit / "beeld/blazer-taupe.webp").exists()
