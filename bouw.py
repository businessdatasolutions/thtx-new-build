"""Bouwt de site in uit/. Gebruik: python3 bouw.py [--live]"""
import json
import shutil
import sys
from datetime import date
from pathlib import Path

from thtx.controle import controleer
from thtx.feiten import laad, live_fouten
from thtx.omhulsel import omhulsel
from thtx.paginas import concept_punten, home, nietgevonden, open_punten, privacy, training
from thtx.route import met_modules, programma, stappen
from thtx.schema import ADRES, schema

HIER = Path(__file__).parent


def _tekst(naam: str) -> dict:
    return json.loads((HIER / f"tekst/{naam}.json").read_text())


def bouw(uit: Path, live: bool, vandaag: date, f: dict | None = None) -> list[str]:
    f = f or laad(HIER / "gegevens/ai-regisseur.json")
    tt, th, tp, tv = _tekst("ai-regisseur"), _tekst("home"), _tekst("privacy"), _tekst("ai-voorstel")
    tt = met_modules(tt, th)
    if live and (fouten := live_fouten(f) + open_punten(tt, f) + concept_punten(th)):
        raise SystemExit("De site kan nog niet live:\n- " + "\n- ".join(fouten))
    shutil.rmtree(uit, ignore_errors=True)
    uit.mkdir(parents=True)
    for los in ("shared.css", "site.css", "formulier.js", "ai-voorstel.css", "ai-voorstel.js"):
        shutil.copy(HIER / "bron" / los, uit)
    shutil.copytree(HIER / "bron/beeld", uit / "beeld")
    paginas = {"": ("home", th, home(f, th)), "ai-regisseur/": ("training", tt, training(f, tt, vandaag)),
               "ai-voorstel-beoordelen/": ("voorstel", tv, (HIER / "bron/ai-voorstel.html").read_text()), "privacy/": ("privacy", tp, privacy(f, tp))}
    for pad, (soort, t, inhoud) in paginas.items():
        (uit / pad).mkdir(exist_ok=True)
        (uit / pad / "index.html").write_text(omhulsel(t["titel"], t["omschrijving"], pad, inhoud, schema(f, soort, vandaag, stappen(f, tt)), live, t["gewijzigd"]))
    (uit / "404.html").write_text(omhulsel("Pagina niet gevonden", "Deze pagina bestaat niet.", "404.html", nietgevonden(), [], live, th["gewijzigd"]))
    (uit / "ai-regisseur/programma.md").write_text(programma(f, tt, vandaag))
    (uit / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {ADRES}sitemap.xml\n")
    if live:
        regels = "".join(f"<url><loc>{ADRES}{pad}</loc><lastmod>{t['gewijzigd']}</lastmod></url>\n" for pad, (_, t, _) in paginas.items())
        (uit / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{regels}</urlset>\n')
    return list(paginas)


if __name__ == "__main__":
    live = "--live" in sys.argv
    paden = bouw(HIER / "uit", live, date.today())
    if fouten := controleer(HIER / "uit", live):
        raise SystemExit("De site is niet goed:\n- " + "\n- ".join(fouten))
    print(f"{len(paden)} pagina's gebouwd in uit/, geen fouten")
