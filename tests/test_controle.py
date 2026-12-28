"""Elke test neemt een goede site, maakt één fout en verwacht één melding met het pad erin."""
import json
from datetime import date
from pathlib import Path

import pytest

import bouw
from thtx.controle import STIJLBOEK, controleer

T = "ai-voor-managers/index.html"
FEITEN = Path(__file__).parent.parent / "gegevens/ai-voor-managers.json"


def feiten():
    f = json.loads(FEITEN.read_text())
    f["btw"] = "21"
    for x in f["extras"]:
        x["klaar"] = True
    return f


@pytest.fixture
def site(tmp_path):
    bouw.bouw(tmp_path, live=False, vandaag=date(2027, 1, 1), f=feiten())
    return tmp_path


@pytest.fixture
def livesite(tmp_path, monkeypatch):
    monkeypatch.setattr(bouw, "open_punten", lambda *_: [])
    monkeypatch.setattr(bouw, "concept_punten", lambda *_: [])
    bouw.bouw(tmp_path, live=True, vandaag=date(2027, 1, 1), f=feiten())
    return tmp_path


def wijzig(site, pad, oud, nieuw):
    tekst = (site / pad).read_text()
    assert oud in tekst
    (site / pad).write_text(tekst.replace(oud, nieuw, 1))


def test_goede_site(site):
    assert controleer(site, live=False) == []


def test_goede_livesite(livesite):
    assert controleer(livesite, live=True) == []


@pytest.mark.parametrize("pad, oud, nieuw, melding", [
    ("privacy/index.html", "<title>Privacyverklaring van THTX</title>", "", "geen titel"),
    ("privacy/index.html", '<meta name="description"', '<meta name="x"', "geen omschrijving"),
    ("privacy/index.html", "Privacyverklaring van THTX</title>", "THTX: AI-trainingen voor directie, MT en leidinggevenden</title>", "dubbele titel"),
    ("privacy/index.html", "<h1>Privacyverklaring</h1>", "", "0 keer <h1>"),
    ("privacy/index.html", "<h1>Privacyverklaring</h1>", "<h1>A</h1><h1>B</h1>", "2 keer <h1>"),
    (T, "<h1>AI voor managers:", "<h1>AI:", "AI voor managers ontbreekt in <h1>"),
    (T, "<title>AI voor managers: training AI-strategie", "<title>AI voor managers: training", "AI-strategie ontbreekt in de titel"),
    ("privacy/index.html", 'canonical" href="https://thtx.nl/', 'canonical" href="https://x.github.io/', "canonical"),
    ("privacy/index.html", 'href="../privacy/"', 'href="../bestaat-niet/"', "dode link ../bestaat-niet/"),
    (T, 'href="#aanvraag"', 'href="#weg"', "dood anker #weg"),
    (T, "Nee. Voor AI voor managers heb", "Nee. Hiervoor heb", "noemt AI voor managers niet"),
    (T, "Nee. Voor AI", "Nee. " + "woord " * 60 + "Voor AI", "langer dan 60 woorden"),
    ("site.css", "h1{", "h1{color:#fff;", "kleurcode"),
    ("site.css", "h1{", "@font-face{}h1{", "@font-face"),
    # Het stijlboek staat alleen op de computer van de eigenaar, niet op GitHub.
    pytest.param("shared.css", "#d4db3e", "#d4db3f", "stijlboek", marks=pytest.mark.skipif(not STIJLBOEK.exists(), reason="geen stijlboek")),
    ("index.html", "Alle trainingen", "Alle gratis trainingen", "verboden tekst: gratis"),
    ("index.html", "Alle trainingen", "Alle 10X", "verboden tekst: 10X"),
    ("index.html", "Alle trainingen", "Alle BDS", "verboden tekst: BDS"),
    ("index.html", "Alle trainingen", "Schouten", "verboden tekst: Schouten"),
    ("index.html", "Alle trainingen", "[[open]]", "verboden tekst: [["),
    ("index.html", "</main>", '<script src="https://x.nl/a.js"></script></main>', "extern bestand"),
    ("index.html", "</main>", '<img src="https://x.nl/a.png" alt=""></main>', "extern bestand"),
    ("formulier.js", "ev.preventDefault();", "document.cookie = 'a';", "cookie"),
    ("index.html", '<meta name="robots" content="noindex">', "", "noindex ontbreekt"),
])
def test_fout(site, pad, oud, nieuw, melding):
    wijzig(site, pad, oud, nieuw)
    fouten = controleer(site, live=False)
    assert len(fouten) == 1 and fouten[0].startswith(pad) and melding in fouten[0], fouten


def test_pagina_zonder_link_naar_de_training(site):
    p = site / "privacy/index.html"
    p.write_text(p.read_text().replace("../ai-voor-managers/#team", "../").replace("../ai-voor-managers/", "../"))
    assert controleer(site, live=False) == ["privacy/index.html: geen link naar de training"]


def test_live_met_noindex(livesite):
    wijzig(livesite, "index.html", "<title>", '<meta name="robots" content="noindex"><title>')
    assert controleer(livesite, live=True) == ["index.html: noindex staat aan"]


def test_sitemap_met_github(livesite):
    wijzig(livesite, "sitemap.xml", "https://thtx.nl/privacy/", "https://x.github.io/privacy/")
    assert controleer(livesite, live=True) == ["sitemap.xml: ander adres dan https://thtx.nl/"]


def test_robots_en_sitemap(livesite, tmp_path_factory):
    assert (livesite / "robots.txt").read_text() == "User-agent: *\nAllow: /\n\nSitemap: https://thtx.nl/sitemap.xml\n"
    x = (livesite / "sitemap.xml").read_text()
    assert x.count("<loc>") == x.count("<lastmod>2026-12-28</lastmod>") == 4
    assert all(f"<loc>https://thtx.nl/{p}</loc>" in x for p in ("", "ai-voor-managers/", "ai-voorstel-beoordelen/", "privacy/"))
    proef = tmp_path_factory.mktemp("proef")
    bouw.bouw(proef, live=False, vandaag=date(2027, 1, 1), f=feiten())
    assert not (proef / "sitemap.xml").exists()
