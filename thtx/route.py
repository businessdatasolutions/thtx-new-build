"""De route door de leergang: één lijst met stappen voor de lezer, voor AI-agents en voor schema.org."""
from datetime import date

from thtx.feiten import extras, komende, prijsregel


def stappen(f: dict, t: dict) -> list[dict]:
    """Een stap die bij een extra hoort, telt pas mee als die extra klaar is."""
    klaar = {x["id"] for x in extras(f)}
    return [s for s in t["route"]["stappen"] if s.get("extra") is None or s["extra"] in klaar]


def met_modules(t: dict, home: dict) -> dict:
    """Zet de naam en de zin van elke module uit home in de route, zodat beide pagina's hetzelfde programma tonen."""
    namen = next(c["modules"] for c in home["collegas"] if c["leergang"] == t["leergang"])
    if [s["module"] for s in t["route"]["stappen"] if "module" in s] != namen:
        raise SystemExit(f"{t['leergang']}: de modules zijn niet gelijk aan die op home")
    route = [s | {"naam": s["module"], "doen": f"{home['modules'][s['module']]} {s['doen']}".strip()} if "module" in s else s for s in t["route"]["stappen"]]
    return t | {"route": t["route"] | {"stappen": route}}


def _planning(f: dict, ids: set[str], vandaag: date) -> str:
    regels = []
    for s in komende(f["startdata"], vandaag):
        momenten = [f"dag-{i} op {d}" for i, d in enumerate(s["dagen"], 1)]
        if "terugkomuur" in ids and s.get("terugkomuur"):
            momenten.append(f"terugkomuur op {s['terugkomuur']}")
        regels.append(f"- {s['plaats']}: {', '.join(momenten)}\n")
    return "".join(regels) or "De datums zijn nog niet bekend.\n"


def programma(f: dict, t: dict, vandaag: date) -> str:
    """Het programma als Markdown, met per stap vaste velden zodat een agent niets hoeft te raden."""
    s = stappen(f, t)
    blokken = []
    for i, stap in enumerate(s, 1):
        volgende = s[i]["id"] if i < len(s) else "geen, je bent klaar"
        blokken.append(f"""
## Stap {i} van {len(s)}: {stap["naam"]}

- id: {stap["id"]}
- wanneer: {stap["wanneer"]}
- wat je doet: {stap["doen"]}
- klaar als: {stap["klaar_als"]}
- volgende stap: {volgende}
""")
    lijsten = "".join(f"\n## {kop}\n\n" + "".join(f"- {r}\n" for r in regels) for kop, regels in t["voorbereiden"]["lijsten"])
    dias = "".join(f"{i}. {d}\n" for i, d in enumerate(t["dia"]["lijst"], 1))
    return f"""# {f["naam"]}: het programma

Bron: {f["url"]}
Laatst gewijzigd: {t["gewijzigd"]}

{t["intro"]}

- Voor wie: {t["voor"].removeprefix("Voor ")}
- Duur: {f["duur"]}, {f["vorm"].lower()}
- Voorkennis: {f["voorkennis"]}
- Prijs per persoon: {prijsregel(f["prijs_persoon"], f["btw"])}
- Prijs voor een team tot en met {f["team_max"]} personen: vanaf {prijsregel(f["prijs_team_vanaf"], f["btw"], " per persoon")}
- Vragen: {f["mail"]}

De stappen staan in volgorde. Een stap is af als de regel bij "klaar als" klopt.

## Planning

{_planning(f, {x["id"] for x in s}, vandaag)}{lijsten}{"".join(blokken)}
## De tien dia's

{dias}"""
