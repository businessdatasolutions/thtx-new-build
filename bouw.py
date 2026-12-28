"""Bouwt de site in uit/. Gebruik: python3 bouw.py [--live]"""
import json
import shutil
import sys
from datetime import date
from pathlib import Path

from thtx.feiten import laad, live_fouten
from thtx.omhulsel import omhulsel
from thtx.paginas import home, nietgevonden, open_punten, privacy, training
from thtx.schema import schema

HIER = Path(__file__).parent


def _tekst(naam: str) -> dict:
    return json.loads((HIER / f"tekst/{naam}.json").read_text())


def bouw(uit: Path, live: bool, vandaag: date, f: dict | None = None) -> list[str]:
    f = f or laad(HIER / "gegevens/ai-voor-managers.json")
    tt, th, tp = _tekst("ai-voor-managers"), _tekst("home"), _tekst("privacy")
    if live and (fouten := live_fouten(f) + open_punten(tt, f)):
        raise SystemExit("De site kan nog niet live:\n- " + "\n- ".join(fouten))
    shutil.rmtree(uit, ignore_errors=True)
    uit.mkdir(parents=True)
    for los in ("shared.css", "site.css", "formulier.js"):
        shutil.copy(HIER / "bron" / los, uit)
    shutil.copytree(HIER / "bron/beeld", uit / "beeld")
    paginas = {"": ("home", th, home(f, th)), "ai-voor-managers/": ("training", tt, training(f, tt, vandaag)), "privacy/": ("privacy", tp, privacy(f, tp))}
    for pad, (soort, t, inhoud) in paginas.items():
        (uit / pad).mkdir(exist_ok=True)
        (uit / pad / "index.html").write_text(omhulsel(t["titel"], t["omschrijving"], pad, inhoud, schema(f, soort, vandaag), live, t["gewijzigd"]))
    (uit / "404.html").write_text(omhulsel("Pagina niet gevonden", "Deze pagina bestaat niet.", "404.html", nietgevonden(), [], live, th["gewijzigd"]))
    return list(paginas)


if __name__ == "__main__":
    paden = bouw(HIER / "uit", "--live" in sys.argv, date.today())
    print(f"{len(paden)} pagina's gebouwd in uit/")
