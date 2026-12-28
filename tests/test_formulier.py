"""De aanvraag in een echte browser. Formspree is nagebootst: er gaat niets naar buiten."""
import json
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs

import pytest

import bouw

# GitHub heeft geen Playwright: daar slaat pytest dit bestand over.
sync_playwright = pytest.importorskip("playwright.sync_api").sync_playwright
pytestmark = pytest.mark.browser

FEITEN = Path(__file__).parent.parent / "gegevens/ai-voor-managers.json"


@pytest.fixture(scope="module")
def adres(tmp_path_factory):
    uit = tmp_path_factory.mktemp("uit")
    bouw.bouw(uit, live=False, vandaag=date(2027, 1, 1), f=json.loads(FEITEN.read_text()))
    return (uit / "ai-voor-managers/index.html").as_uri()


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome")
        yield b
        b.close()


@pytest.fixture
def open_pagina(browser, adres):
    contexten = []

    def maak(status=200, js=True):
        c = browser.new_context(java_script_enabled=js)
        contexten.append(c)
        g, verzoeken = c.new_page(), []

        def antwoord(route):
            verzoeken.append(route.request)
            route.fulfill(status=status, content_type="text/html", body="ok", headers={"Access-Control-Allow-Origin": "*"})
        g.route("https://formspree.io/**", antwoord)
        g.goto(adres)
        return g, verzoeken
    yield maak
    for c in contexten:
        c.close()


def vul(g):
    g.fill("[name=name]", "Test Persoon")
    g.fill("[name=email]", "test@example.org")
    g.fill("[name=organisatie]", "Voorbeeld BV")
    g.fill("[name=message]", "Een AI-vraag")
    g.select_option("[name=gevonden_via]", "Een AI-assistent")


def veld(verzoek, naam):
    """Waarde van een veld uit een multipart-verzoek."""
    return verzoek.post_data.split(f'name="{naam}"')[1].split("\r\n\r\n", 1)[1].split("\r\n--", 1)[0]


def test_alleen(open_pagina):
    g, verzoeken = open_pagina()
    assert not g.is_visible("[name=aantal]")
    vul(g)
    g.click("form button")
    g.wait_for_selector(".dank:not([hidden])")
    assert g.evaluate("document.activeElement.className") == "dank"
    assert veld(verzoeken[0], "wie") == "alleen" and veld(verzoeken[0], "_subject") == "Aanvraag AI voor managers"


def test_team(open_pagina):
    g, verzoeken = open_pagina(js=False)
    g.check("[value=team]")
    assert g.is_visible("[name=aantal]")
    g, verzoeken = open_pagina()
    vul(g)
    g.check("[value=team]")
    for fout in ("", "1", "9"):
        g.fill("[name=aantal]", fout)
        g.click("form button")
        assert "2 tot en met 8" in g.inner_text(".fout") and not verzoeken
        assert g.evaluate("document.activeElement.name") == "aantal"
    g.fill("[name=aantal]", "8")
    g.click("form button")
    g.wait_for_selector(".dank:not([hidden])")
    assert veld(verzoeken[0], "aantal") == "8"


def test_wissel_team_naar_alleen(open_pagina):
    g, verzoeken = open_pagina()
    vul(g)
    g.check("[value=team]")
    g.fill("[name=aantal]", "99")
    g.check("[value=alleen]")
    g.click("form button")
    g.wait_for_selector(".dank:not([hidden])")
    assert veld(verzoeken[0], "aantal") == ""


def test_fout(open_pagina):
    g, _ = open_pagina(status=500)
    vul(g)
    g.click("form button")
    g.wait_for_function("document.querySelector('.fout').textContent")
    assert "witek@businessdatasolutions.nl" in g.inner_text(".fout")
    assert g.input_value("[name=message]") == "Een AI-vraag" and g.is_enabled("form button")
    assert g.inner_text("form button") == "Verstuur je aanvraag"


@pytest.mark.parametrize("wie", ["alleen", "team"])
def test_zonder_javascript(open_pagina, wie):
    g, verzoeken = open_pagina(js=False)
    vul(g)
    g.check(f"[value={wie}]")
    if wie == "team":
        g.fill("[name=aantal]", "5")
    g.click("form button")
    g.wait_for_url("https://formspree.io/**")
    velden = parse_qs(verzoeken[0].post_data, keep_blank_values=True)
    assert verzoeken[0].method == "POST" and velden["wie"] == [wie] and velden["aantal"] == ["5" if wie == "team" else ""]
    assert set(velden) == {"wie", "aantal", "name", "email", "organisatie", "message", "gevonden_via", "_gotcha", "_subject"}


def test_dubbelklik(open_pagina):
    g, verzoeken = open_pagina()
    vul(g)
    g.dblclick("form button")
    g.wait_for_selector(".dank:not([hidden])")
    assert len(verzoeken) == 1


def test_fotos_op_home_bedekken_geen_tekst(browser, adres):
    g = browser.new_page()
    g.goto(adres.replace("ai-voor-managers/index.html", "index.html"))
    for breed in (320, 390, 768, 940, 941, 1280, 1920):
        g.set_viewport_size({"width": breed, "height": 800})
        assert g.evaluate("""() => {
            const zie = q => [...document.querySelectorAll(q)].filter(x => x.offsetParent);
            const kader = x => { const s = document.createRange(); s.selectNodeContents(x); return s.getBoundingClientRect() };
            return zie('.held h1, .zin, .ballon').filter(x => zie('.rij img').some(i => {
                const r = kader(x), f = i.getBoundingClientRect(), kop = f.top + f.height * .06;  // boven het hoofd is de foto leeg
                return r.right > f.left && r.left < f.right && r.bottom > kop && r.top < Math.min(f.bottom, i.parentElement.getBoundingClientRect().bottom) })).map(x => x.textContent) }""") == [], breed
        assert g.evaluate("document.querySelector('.balk .knop').getBoundingClientRect().bottom") < 800, breed
    g.close()


@pytest.mark.parametrize("breed,hoog", [(1280, 800), (768, 1024), (390, 844), (320, 640)])
def test_vraag_scrolt_naar_leergang_en_knop_blijft_zichtbaar(browser, adres, breed, hoog):
    c = browser.new_context(java_script_enabled=False, viewport={"width": breed, "height": hoog}, reduced_motion="reduce")
    g = c.new_page()
    g.goto(adres.replace("ai-voor-managers/index.html", "index.html"))
    balk = g.locator(".ingang .balk")

    def in_beeld(vak):
        return vak["y"] >= -1 and vak["y"] + vak["height"] <= hoog + 1
    assert in_beeld(balk.bounding_box())
    assert g.locator(".rij a:visible").count() == 4  # ook op een telefoon alle vier de vragen
    for i in range(4):
        g.goto(g.url.split("#")[0])
        g.locator(".rij a").nth(i).click()
        b, kop = balk.bounding_box(), g.locator(".leergang h2").nth(i).bounding_box()
        assert in_beeld(b) and in_beeld(kop) and kop["y"] >= b["y"] + b["height"], i  # de balk bedekt de kop niet
        assert abs(b["y"]) <= 1, i  # de pagina scrolt helemaal door: boven de balk blijft geen strook van de foto's over
        assert kop["y"] - b["height"] <= 32, i  # weinig wit onder de balk, zodat er meer van het programma in beeld is
    balk.locator(".knop").click()
    assert in_beeld(g.locator(".leergang h2").first.bounding_box())
    assert in_beeld(balk.bounding_box())
    g.evaluate("scrollTo(0, document.body.scrollHeight)")
    assert balk.bounding_box()["y"] + balk.bounding_box()["height"] <= g.locator("#ervaringen").bounding_box()["y"] + 1  # de balk bedekt de ervaringen niet
    c.close()
