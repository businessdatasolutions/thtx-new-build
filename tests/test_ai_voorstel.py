"""De openbare pagina "Er ligt een AI-voorstel op tafel" in een echte browser."""
import json
from datetime import date
from pathlib import Path

import pytest

import bouw

sync_playwright = pytest.importorskip("playwright.sync_api").sync_playwright
pytestmark = pytest.mark.browser

FEITEN = Path(__file__).parent.parent / "gegevens/ai-regisseur.json"


@pytest.fixture(scope="module")
def uit(tmp_path_factory):
    uit = tmp_path_factory.mktemp("uit")
    bouw.bouw(uit, live=False, vandaag=date(2027, 1, 1), f=json.loads(FEITEN.read_text()))
    return uit


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome")
        yield b
        b.close()


@pytest.fixture
def g(browser, uit):
    c = browser.new_context(viewport={"width": 1280, "height": 800})
    c.grant_permissions(["clipboard-read", "clipboard-write"])
    g = c.new_page()
    g.fouten, g.naar_buiten = [], []
    g.on("pageerror", lambda x: g.fouten.append(str(x)))
    g.on("request", lambda v: g.naar_buiten.append(v.url) if v.url.startswith("http") else None)
    g.adres = (uit / "ai-voorstel-beoordelen/index.html").as_uri()
    g.goto(g.adres)
    yield g
    assert g.fouten == [] and g.naar_buiten == []  # de antwoorden gaan nergens heen
    c.close()


def verder(g):
    g.locator(".afronden .hoofd:visible").click()


def test_van_begin_tot_blad(g):
    assert g.locator(".scherm:visible").count() == 1
    g.click(".begin")
    for i, velden in enumerate([{"aanbod": "Assistent"}, {"last": "Klanten"}, {"weten": "Werkt het?"}, {"grens": "Schade"}, {"bezwaar": "Te duur"}, {"besluit": "Eerst een proef"}], 1):
        g.wait_for_selector(f"#stap-{i}.aan")
        for k, v in velden.items():
            g.fill(f"#{k}", v)
        verder(g)
        if i < 6:
            g.wait_for_selector(f"#klaar-{i}.aan")
            assert g.inner_text(f"#g{i}") == "Goed zo!"
            verder(g)
    g.wait_for_selector("#blad.aan")
    vel = g.inner_text("#vel")
    assert all(w in vel for w in ("Assistent.", "Klanten.", "Te duur.", "Eerst een proef.", "Nog open"))
    assert g.locator("#blad .verder a").get_attribute("href") == "../ai-regisseur/"  # het aanbod komt pas na het blad
    g.goto(g.adres)
    assert g.inner_text(".begin") == "Ga verder met je blad"


def test_eigen_meekijkers_staan_een_keer_in_de_prompt(g):
    g.goto(g.adres + "#stap-5")
    g.fill("#kijkers", "docent\nstudent")
    g.click("#kopieer-prompt")
    g.wait_for_function("document.getElementById('m-prompt').textContent")
    prompt = g.evaluate("navigator.clipboard.readText()")
    assert prompt.count("- docent\n- student\n") == 1 and "over het geld" not in prompt and prompt.count("Mijn MT beslist") == 1


def test_naar_de_inhoud_houdt_je_bij_je_stap(g):
    g.goto(g.adres + "#stap-3")
    g.evaluate("location.hash = 'inhoud'")
    g.wait_for_timeout(100)
    assert g.locator("#stap-3").is_visible() and not g.locator("#start").is_visible()


@pytest.mark.parametrize("breed", [320, 390, 768, 1280])
def test_niets_loopt_buiten_beeld(g, breed):
    g.set_viewport_size({"width": breed, "height": 800})
    for scherm in ("start", "stap-3", "stap-5", "blad"):
        g.goto(f"{g.adres}#{scherm}")
        assert g.evaluate("document.documentElement.scrollWidth") <= breed, scherm
    g.goto(g.adres + "#start")
    assert g.locator(".begin").bounding_box()["y"] > g.locator(".wan li").last.bounding_box()["y"]  # eerst lezen, dan pas beginnen
    if breed == 1280:
        assert g.locator(".kern").bounding_box()["width"] > 400  # de kop is geen smalle kolom


def test_zonder_script_is_alles_te_lezen(browser, uit):
    c = browser.new_context(java_script_enabled=False)
    g = c.new_page()
    g.goto((uit / "ai-voorstel-beoordelen/index.html").as_uri())
    assert g.locator("#start").is_visible() and g.locator("#stap-6").is_visible() and g.get_by_text("Zet JavaScript aan").is_visible()
    assert g.locator(".hoofdstuk button:visible").count() == 0
    c.close()
