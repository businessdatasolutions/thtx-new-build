"""Controleert de gebouwde site op SEO, links, stijl en tekst. Een lege lijst is goed."""
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

from thtx.schema import ADRES

TRAINING, NAAM = "ai-voor-managers/index.html", "AI voor managers"
STIJLBOEK = Path.home() / "Projects/brand-project/stylebook/shared.css"
VERBODEN = [("BDS", r"\bBDS\b"), ("10X", r"\b10x\b"), ("gratis", r"\bgratis\b"), ("Schouten", "schouten"), ("Springest", "springest"), ("[[", r"\[\[")]


class Pagina(HTMLParser):
    def __init__(self, bron: str):
        super().__init__()
        self.titel, self.h1, self.omschrijving, self.canonical, self.noindex = "", [], "", "", False
        self.links, self.bestanden, self.ids = [], [], set()
        self._in = None
        self.feed(bron)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        if tag == "title" or tag == "h1":
            self._in = tag
            if tag == "h1":
                self.h1.append("")
        elif tag == "a" and a.get("href"):
            self.links.append(a["href"])
        elif tag in ("script", "img", "iframe") and a.get("src"):
            self.bestanden.append(a["src"])
        elif tag == "link" and a.get("rel") == "canonical":
            self.canonical = a["href"]
        elif tag == "link" and a.get("href"):
            self.bestanden.append(a["href"])
        elif tag == "meta" and a.get("name") == "description":
            self.omschrijving = a.get("content", "")
        elif tag == "meta" and a.get("name") == "robots":
            self.noindex |= "noindex" in a.get("content", "")

    def handle_endtag(self, tag):
        if tag == self._in:
            self._in = None

    def handle_data(self, data):
        if self._in == "title":
            self.titel += data
        elif self._in == "h1":
            self.h1[-1] += data


def _antwoorden(bron: str) -> list[tuple[str, str]]:
    blok = re.search(r'<section id="vragen".*?</section>', bron, re.S)
    return re.findall(r"<h3>(.*?)</h3><p>(.*?)</p>", blok[0], re.S) if blok else []


def _links(uit: Path, pad: str, p: Pagina, paginas: dict[str, Pagina]) -> list[str]:
    fouten = []
    for link in dict.fromkeys(p.links + p.bestanden):
        u = urlsplit(link)
        if u.scheme or u.netloc:
            continue
        doel = (uit / u.path.lstrip("/") if u.path.startswith("/") else (uit / pad).parent / unquote(u.path)) if u.path else uit / pad
        doel = (doel / "index.html" if doel.is_dir() else doel).resolve()
        if not doel.exists():
            fouten.append(f"{pad}: dode link {link}")
        elif u.fragment and u.fragment not in paginas[str(doel.relative_to(uit.resolve()))].ids:
            fouten.append(f"{pad}: dood anker #{u.fragment}")
    return fouten


def _pagina(pad: str, bron: str, p: Pagina, live: bool) -> list[str]:
    fouten, meld = [], lambda t: fouten.append(f"{pad}: {t}")
    if not p.titel:
        meld("geen titel")
    if not p.omschrijving:
        meld("geen omschrijving")
    if len(p.h1) != 1:
        meld(f"{len(p.h1)} keer <h1>")
    if pad == TRAINING:
        for waar, tekst in (("de titel", p.titel), ("<h1>", " ".join(p.h1))):
            if NAAM not in tekst:
                meld(f"{NAAM} ontbreekt in {waar}")
        if "AI-strategie" not in p.titel:
            meld("AI-strategie ontbreekt in de titel")
        for vraag, antwoord in _antwoorden(bron):
            if len(antwoord.split()) > 60:
                meld(f"antwoord langer dan 60 woorden: {vraag}")
            if NAAM not in antwoord:
                meld(f"antwoord noemt {NAAM} niet: {vraag}")
    elif pad != "index.html" and not any(link.split("#")[0].endswith("ai-voor-managers/") for link in p.links):
        meld("geen link naar de training")
    if pad != "404.html":
        if p.canonical != ADRES + pad.removesuffix("index.html"):
            meld(f"verkeerde canonical: {p.canonical}")
        if p.noindex and live:
            meld("noindex staat aan")
        if not p.noindex and not live:
            meld("noindex ontbreekt")
    for naam, patroon in VERBODEN:
        if re.search(patroon, bron, re.I):
            meld(f"verboden tekst: {naam}")
    for b in p.bestanden:
        if urlsplit(b).netloc:
            meld(f"extern bestand: {b}")
    return fouten


def controleer(uit: Path, live: bool) -> list[str]:
    bronnen = {str(b.relative_to(uit)): b.read_text() for b in sorted(uit.rglob("*.html"))}
    paginas = {pad: Pagina(bron) for pad, bron in bronnen.items()}
    fouten = [f for pad, p in paginas.items() for f in _pagina(pad, bronnen[pad], p, live) + _links(uit, pad, p, paginas)]
    for soort in ("titel", "omschrijving"):
        gezien = set()
        for pad, p in paginas.items():
            if (w := getattr(p, soort)) and w in gezien:
                fouten.append(f"{pad}: dubbele {soort}")
            gezien.add(w)
    css = (uit / "site.css").read_text()
    if re.search(r"#[0-9a-f]{3,8}\b(?=[^{}]*[;}])|\b(rgb|hsl|oklch)a?\(", css, re.I):
        fouten.append("site.css: kleurcode, gebruik een kleur uit shared.css")
    if "@font-face" in css:
        fouten.append("site.css: @font-face, gebruik de systeemletters")
    if STIJLBOEK.exists() and (uit / "shared.css").read_text() != STIJLBOEK.read_text():
        fouten.append("shared.css: wijkt af van het stijlboek")
    fouten += [f"{b.name}: zet een cookie" for b in uit.glob("*.js") if "document.cookie" in b.read_text()]
    kaart = uit / "sitemap.xml"
    if live and not all(loc.startswith(ADRES) for loc in re.findall(r"<loc>(.*?)</loc>", kaart.read_text())):
        fouten.append(f"sitemap.xml: ander adres dan {ADRES}")
    return fouten
