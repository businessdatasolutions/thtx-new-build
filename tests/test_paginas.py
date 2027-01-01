import json, re
from datetime import date
from pathlib import Path

import pytest

import bouw
from thtx.paginas import training
from thtx.route import met_modules

HIER = Path(__file__).parent.parent


def klaar(f, btw="onbekend"):
    f["btw"] = btw
    for x in f["extras"]:
        x["klaar"] = True
    return f


@pytest.fixture
def t():
    return met_modules(json.loads((HIER / "tekst/ai-regisseur.json").read_text()), json.loads((HIER / "tekst/home.json").read_text()))


@pytest.fixture
def gebouwd(f, tmp_path):
    paden = bouw.bouw(tmp_path, live=False, vandaag=date(2027, 1, 1), f=klaar(f))
    return tmp_path, paden


def test_paden(gebouwd):
    uit, paden = gebouwd
    assert paden == ["", "ai-regisseur/", "ai-voorstel-beoordelen/", "privacy/"] and (uit / "404.html").exists()


def test_training(gebouwd):
    h = (gebouwd[0] / "ai-regisseur/index.html").read_text()
    assert "<title>AI voor managers: leergang AI-strategie | De AI-regisseur</title>" in h
    assert h.count("<h1") == 1 and "De AI-regisseur" in re.search(r"<h1.*?</h1>", h, re.S)[0]
    assert "8,7" in h and "3 deelnemers" not in h
    assert "Super actueel onderwerp op mijn werk." in h and h.count("Deelnemer, december 2026") == 1
    assert "€\u00a02.650" in h
    for pad in ("ai-regisseur/index.html", "ai-regisseur/programma.md"):
        tekst = (gebouwd[0] / pad).read_text()
        assert "anaf €\u00a01.995 per persoon" in tekst and "15.900" not in tekst, pad
    assert "Meld je aan voor de eerste leergang" in h
    assert '<link rel="canonical" href="https://thtx.nl/ai-regisseur/">' in h


def test_volgorde(gebouwd):
    h = (gebouwd[0] / "ai-regisseur/index.html").read_text()
    assert re.findall(r'<section id="([a-z-]+)"', h) == [
        "voor-wie", "vier-vragen", "resultaat", "lesdagen", "ervaringen", "kijk-mee", "trainer", "voorbereiden", "extras", "prijs", "data", "team", "vragen", "aanvraag"]


def test_vaste_kolom_heeft_belofte_prijs_en_knop(gebouwd):
    h = (gebouwd[0] / "ai-regisseur/index.html").read_text()
    paneel = h.split('<div class="paneel zwart">')[1].split('<div class="lees-kolom">')[0]
    assert "<h1>" in paneel and 'href="#aanvraag"' in paneel and all(x in paneel for x in ("2.650", "1.995", "8,7", "3 lesdagen"))
    assert h.index('class="knopbalk"') < h.index('<section id="aanvraag"')  # de balk stopt vóór het formulier


@pytest.mark.parametrize("met_extras", [True, False])
def test_achtergronden_wisselen_af(f, t, met_extras):
    h = training(klaar(f) if met_extras else f, t, date(2027, 1, 1))
    klassen = re.findall(r'<section id="[a-z-]+" class="([a-z]+)"', h)
    assert len(klassen) == 13 + met_extras and all(a != b for a, b in zip(klassen, klassen[1:]))


def test_datum_op_de_pagina(f, t):
    f["startdata"] = [{"dagen": ["2027-06-01", "2027-06-15", "2027-06-29"], "plaats": "Utrecht", "terugkomuur": "2027-09-27", "plekken": None}]
    h = training(f, t, date(2027, 1, 1))
    assert all(x in h for x in ("1 juni 2027", "15 juni 2027", "29 juni 2027", "Utrecht"))
    assert "27 september 2027" not in h  # het terugkomuur is nog niet klaar
    assert "Meld je aan voor de eerste leergang" not in h and "plekken" not in h
    assert "27 september 2027" in training(klaar(f), t, date(2027, 1, 1))


def test_extra_die_niet_klaar_is_staat_nergens(f, t):
    h = training(f, t, date(2027, 1, 1))
    assert 'id="extras"' not in h
    h = h.replace(t["kijk_mee"]["link"][1], "")  # dit ene hoofdstuk is wel klaar, en Witek wil dat de link het playbook noemt
    assert not [w for w in ("Gemini", "playbook", "terugkomuur", "Terugkomuur", "gesprek vooraf", "Gesprek vooraf") if w in h]


def test_live_stopt_bij_open_punten(f, tmp_path):
    with pytest.raises(SystemExit) as fout:
        bouw.bouw(tmp_path, live=True, vandaag=date(2027, 1, 1), f=f)
    assert "btw is onbekend" in str(fout.value) and "Wat als de leergang niet doorgaat?" in str(fout.value)


def test_live_stopt_zolang_de_leergangen_een_concept_zijn(f, tmp_path, monkeypatch):
    monkeypatch.setattr(bouw, "open_punten", lambda *_: [])
    with pytest.raises(SystemExit, match="leergangen op home zijn nog een concept"):
        bouw.bouw(tmp_path, live=True, vandaag=date(2027, 1, 1), f=klaar(f, "21"))


def test_noindex_alleen_buiten_live(f, gebouwd, tmp_path_factory, monkeypatch):
    assert 'content="noindex"' in (gebouwd[0] / "index.html").read_text()
    monkeypatch.setattr(bouw, "open_punten", lambda *_: [])
    monkeypatch.setattr(bouw, "concept_punten", lambda *_: [])
    live = tmp_path_factory.mktemp("live")
    bouw.bouw(live, live=True, vandaag=date(2027, 1, 1), f=klaar(f, "21"))
    assert "noindex" not in (live / "index.html").read_text()


def test_home_leidt_van_vier_vragen_naar_vier_leergangen(gebouwd):
    h = (gebouwd[0] / "index.html").read_text()
    ingang = h.split('<div class="ingang">')[1].split('<section id="ervaringen"')[0]
    vragen = re.findall(r'<a href="#([^"]+)"><span class="ballon">(.*?)</span>', ingang)
    assert [v for _, v in vragen] == ["Waar beginnen we met AI?", "Wie leert ons met AI werken?", "Wat mag wel en niet met AI?", "Kan AI dit niet voor ons doen?"]
    for (anker, vraag), naam in zip(vragen, ("regisseur", "aanjager", "kadermaker", "procesbouwer"), strict=True):
        blok = ingang.split(f'<section id="{anker}"')[1].split("</section>")[0]
        assert f">{vraag}</h2>" in blok and f"De AI-{naam}</h3>" in blok and ("Concept." in blok) == (naam != "regisseur") and "Jijzelf of iemand uit je team" in blok and "<p>" not in blok.split("<h3>")[0]  # geen makkelijk antwoord op de vraag
        assert ('href="ai-regisseur/"' in blok) == (naam == "regisseur")  # alleen deze leergang bestaat al
        assert ('href="ai-voorstel-beoordelen/"' in blok) == (naam == "regisseur")
        assert blok.count("<li><h4>") == 6 and "€" not in blok  # zes modules, nog geen prijs
    assert ingang.index('class="breed rij"') < ingang.index('class="knop"') < ingang.index("<section")  # de knop staat onder de personen
    assert ingang.count('class="knop"') == 1 and "<script" not in ingang and "Wat zeg jij terug?" not in ingang


def test_kop_heeft_logo_met_streep_en_belofte(gebouwd):
    uit, _ = gebouwd
    for pad in ("index.html", "ai-regisseur/index.html", "ai-voorstel-beoordelen/index.html", "privacy/index.html", "404.html"):
        kop = (uit / pad).read_text().split('<header class="kop">')[1].split("</header>")[0]
        assert re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", kop)).strip().startswith("THTX door Business Data Solutions Training Business Excellence")
        assert '<p class="belofte" lang="en">' in kop
        assert "<nav" not in kop and kop.count("<a ") == 1  # alleen het logo, geen menu


def test_home_heeft_de_belofte_en_de_knop_alle_trainingen(gebouwd):
    h = (gebouwd[0] / "index.html").read_text()
    assert h.index("Krijg jij je collega’s mee met AI?</h1>") < h.index('class="zin"')
    assert '<p class="zin">Krijg grip op AI, maak scherpe keuzes. Trainingen voor wie in de organisatie met AI aan de slag gaat.</p>' in h and '<a class="knop" href="#trainingen">Alle trainingen</a>' in h


def test_home_heeft_vier_leergangen_en_ervaringen(gebouwd):
    h = (gebouwd[0] / "index.html").read_text()
    assert "laten bouwen" not in h and h.count("<section") == 5


def test_leergang_noemt_geen_functies_bij_voor_wie(gebouwd):
    h = (gebouwd[0] / "index.html").read_text()
    voor = re.findall(r"<dt>Voor wie</dt><dd>(.*?)</dd>", h)
    assert len(voor) == 4 and all(x.startswith("Jijzelf of iemand uit je team die ") and "zoals een" not in x for x in voor)
    voor, vragen = (gebouwd[0] / "ai-regisseur/index.html").read_text().split('<section id="vragen"')
    assert "directie" not in voor and "leidinggevende" not in voor
    assert "AI-training voor managers, leidinggevenden of directie" in vragen  # alleen hier, voor wie op die woorden zoekt


def test_leergang_duurt_drie_dagen(gebouwd):
    h = (gebouwd[0] / "index.html").read_text()
    assert h.count("6 modules van één dagdeel, samen 3 dagen.") == 4
    blok = h.split('id="leren-werken"')[1].split("</section>")[0]
    dagen = [re.findall(r"<h4>(.*?)</h4>", d) for d in blok.split('<p class="dagkop">')[1:]]
    assert [len(d) for d in dagen] == [2, 2, 2] and dagen[0] == ["Basis: werken met AI", "AI-maturity en adoptie meten"]
    assert "kiest zelf" not in h and "van één dag." not in h  # zelf kiezen staat voorlopig niet op de site


def test_home_toont_bewijs_en_voorlopig_geen_losse_training(gebouwd):
    h = (gebouwd[0] / "index.html").read_text()
    bewijs = h.split('<section id="ervaringen"')[1].split("</section>")[0]
    assert 'class="deck"' not in h and 'class="feiten"' not in h and ">Trainingen</h2>" not in h  # komt later bij een leergang
    assert "THTX: AI-trainingen voor jou en je organisatie</title>" in h  # home gaat over het hele aanbod
    assert "Deelnemers geven de leergang AI-regisseur een 8,7" in bewijs and "Deelnemer, december 2026" in bewijs and bewijs.count("“") == 1


def test_training_toont_foto_bij_voor_wie(gebouwd):
    uit, _ = gebouwd
    h = (uit / "ai-regisseur/index.html").read_text()
    blok = h.split('<section id="voor-wie"')[1].split("</section>")[0]
    assert '<img src="../beeld/blazer-geelgroen.webp" width="900" height="1200" alt="">' in blok  # staat op een laptop in het eerste scherm, dus niet lui laden
    assert h.count("blazer-geelgroen") == 1 and (uit / "beeld/blazer-geelgroen.webp").exists()


def test_toegang_tot_frontiermodel_staat_bij_de_prijs_en_in_de_vraag(gebouwd):
    h = (gebouwd[0] / "ai-regisseur/index.html").read_text()
    prijs, vragen = (h.split(f'<section id="{i}"')[1].split("</section>")[0] for i in ("data", "vragen"))
    assert "Toegang tot een frontiermodel" in prijs and "voor de duur van de leergang</li>" in prijs
    assert "toegang tot een frontiermodel voor de duur van de leergang" in vragen


def test_meenemen_en_rekening_houden_staan_op_de_pagina_en_in_het_programma(gebouwd):
    map_ = gebouwd[0] / "ai-regisseur"
    blok = (map_ / "index.html").read_text().split('<section id="voorbereiden"')[1].split("</section>")[0]
    md = (map_ / "programma.md").read_text()
    for tekst in ("Neem mee", "Je laptop", "Houd rekening met", "Zet geen vertrouwelijke gegevens", "Houd daar tijd voor vrij"):
        assert tekst in blok and tekst in md


def test_leergang_heeft_hetzelfde_programma_als_op_home(gebouwd):
    uit, _ = gebouwd
    home, leergang = ((uit / p).read_text() for p in ("index.html", "ai-regisseur/index.html"))
    blok = home.split('<section id="waar-beginnen"')[1].split("</section>")[0]
    op_home = [(d, m, z) for d, dag in enumerate(blok.split('<p class="dagkop">')[1:], 1) for m, z in re.findall(r"<h4>(.*?)</h4><p>(.*?)</p>", dag)]
    route = re.findall(r'<li><p class="stil">Dag (\d), (?:ochtend|middag)</p><div><h3>(.*?)</h3><p>(.*?)</p>', leergang)
    assert len(op_home) == 6 and [(int(d), m) for d, m, _ in route] == [(d, m) for d, m, _ in op_home]
    assert all(lang.startswith(kort) for (_, _, lang), (_, _, kort) in zip(route, op_home))


def test_andere_modules_dan_op_home_stopt_de_bouw(t):
    home = json.loads((HIER / "tekst/home.json").read_text())
    home["collegas"][0]["modules"].reverse()
    with pytest.raises(SystemExit, match="niet gelijk aan die op home"):
        met_modules(t, home)


def test_oude_naam_staat_alleen_als_zoekterm_in_de_titel(gebouwd):
    titel = "AI voor managers: leergang AI-strategie | De AI-regisseur"
    for b in [*gebouwd[0].rglob("*.html"), *gebouwd[0].rglob("*.md")]:
        tekst = b.read_text()
        if b.parent.name == "ai-regisseur" and b.suffix == ".html":
            for plek in (f"<title>{titel}</title>", f'<meta property="og:title" content="{titel}">'):
                assert tekst.count(plek) == 1
                tekst = tekst.replace(plek, "")
        assert "AI voor managers" not in tekst, b


def test_grote_links_noemen_leergang_en_playbook(gebouwd):
    uit, _ = gebouwd
    home, leergang = ((uit / p).read_text() for p in ("index.html", "ai-regisseur/index.html"))
    assert re.findall(r'<li><a href="([^"]+)"><b>(.*?)</b>', home) == [("ai-regisseur/", "Bekijk de leergang"), ("ai-voorstel-beoordelen/", "Probeer het playbook")]
    assert home.index('class="rijen"') > home.index("Je resultaat presenteren")  # eerst het programma, dan pas de links
    assert re.findall(r'<li><a href="([^"]+)"><b>(.*?)</b>', leergang) == [("../ai-voorstel-beoordelen/", "Probeer het playbook")]
    assert not (uit / "ai-voor-managers").exists()
