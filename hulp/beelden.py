"""Maakt de beelden voor "Kijk mee" uit het lesmateriaal, en het deelbeeld. Eén keer draaien; het resultaat staat in bron/beeld/."""
import io
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

MATERIAAL = Path.home() / "Projects/aiso/materiaal"
BEELD = Path(__file__).parent.parent / "bron/beeld"
ONTWERP = """<body style="margin:0;background:#f9f8f4;color:#1a1a1a;font:32px/1.4 -apple-system,sans-serif;padding:80px;box-sizing:border-box;width:1200px;height:630px">
<div style="display:flex;gap:18px;align-items:center;font-size:40px;font-weight:700"><span style="width:62px">%s</span>THTX</div>
<h1 style="font-size:76px;line-height:1.08;letter-spacing:-.025em;margin:70px 0 28px">AI voor managers</h1>In drie dagen een AI-strategie voor je eigen organisatie</body>"""


def bewaar(png: bytes, naam: str) -> None:
    Image.open(io.BytesIO(png)).convert("RGB").save(BEELD / naam, quality=86)


with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome")
    g = b.new_page(viewport={"width": 1200, "height": 700})
    for naam, stappen in (("groeimodel", 5), ("kansenkaart", 8)):
        g.goto((MATERIAAL / f"{naam}.html").as_uri())
        for _ in range(stappen):
            g.keyboard.press("ArrowRight")
            g.wait_for_timeout(700)
        g.wait_for_timeout(2500)
        bewaar(g.screenshot(), f"{naam}.webp")
    g.goto((MATERIAAL / "vraagtoets.html").as_uri())
    g.evaluate("""() => { const h = [...document.querySelectorAll('h3,h4,p')].find(x => x.textContent.trim().startsWith('Drie criteria'));
        scrollTo({top: h.getBoundingClientRect().top + scrollY - 90, behavior: 'instant'}) }""")
    g.wait_for_timeout(300)
    bewaar(g.screenshot(), "vraagtoets.webp")
    g.set_viewport_size({"width": 1200, "height": 630})
    g.set_content(ONTWERP % (BEELD / "logo.svg").read_text())
    bewaar(g.screenshot(), "delen.jpg")
    b.close()
