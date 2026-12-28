"""Feiten van een training laden, controleren en opmaken voor de lezer."""
import json
from datetime import date
from pathlib import Path

SLEUTELS = ("naam url duur groep_min groep_max team_max taal vorm tijden voorkennis voorbereiding prijs_persoon prijs_team_vanaf "
            "btw cijfer quotes quote_van startdata extras trainer mail").split()
BTW = ("onbekend", "vrijgesteld", "21")
MAANDEN = "januari februari maart april mei juni juli augustus september oktober november december".split()


def laad(pad: Path) -> dict:
    f = json.loads(pad.read_text())
    if mist := [s for s in SLEUTELS if s not in f]:
        raise SystemExit(f"{pad.name}: ontbreekt: {', '.join(mist)}")
    if f["btw"] not in BTW:
        raise SystemExit(f"{pad.name}: btw moet een van deze zijn: {', '.join(BTW)}")
    return f


def euro(bedrag: int | float) -> str:
    """Nederlandse notatie, met een vaste spatie. Centen staan er alleen als ze er zijn."""
    tekst = f"{bedrag:,.0f}" if bedrag == int(bedrag) else f"{bedrag:,.2f}"
    return "€\u00a0" + tekst.translate(str.maketrans(",.", ".,"))


def prijsregel(bedrag: int, btw: str, per: str = "") -> str:
    if btw == "vrijgesteld":
        return f"{euro(bedrag)}{per}, vrij van btw"
    met = f" ({euro(bedrag * 121 / 100)} met btw)" if btw == "21" else ""
    return f"{euro(bedrag)}{per} zonder btw{met}"


def datum(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {MAANDEN[d.month - 1]} {d.year}"


def komende(startdata: list[dict], vandaag: date) -> list[dict]:
    """Startdata die nog niet begonnen zijn, de eerste vooraan. De eerste lesdag zelf telt nog mee."""
    return sorted((s for s in startdata if date.fromisoformat(s["dagen"][0]) >= vandaag), key=lambda s: s["dagen"][0])


def extras(f: dict) -> list[dict]:
    return [x for x in f["extras"] if x["klaar"]]


def live_fouten(f: dict) -> list[str]:
    """Wat er nog moet gebeuren voordat de site live mag."""
    return ["btw is onbekend"] * (f["btw"] == "onbekend") + [f"extra niet klaar: {x['naam']}" for x in f["extras"] if not x["klaar"]]
