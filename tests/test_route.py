"""De route staat op één plek en verschijnt op drie manieren: voor de lezer, voor een AI-agent en in schema.org."""
import json, re
from datetime import date
from pathlib import Path

import bouw
from thtx.route import met_modules, programma, stappen

HIER = Path(__file__).parent.parent
T = met_modules(*(json.loads((HIER / f"tekst/{n}.json").read_text()) for n in ("ai-regisseur", "home")))


def klaar(f):
    for x in f["extras"]:
        x["klaar"] = True
    return f


def test_route_loopt_van_gesprek_tot_terugkomuur(f):
    assert [s["id"] for s in stappen(klaar(f), T)] == [
        "gesprek", "voorbereiding", "module-1", "module-2", "module-3", "module-4", "experiment", "module-5", "module-6", "roadmap", "terugkomuur"]


def test_stap_van_een_extra_die_niet_klaar_is_valt_weg(f):
    assert [s["id"] for s in stappen(f, T)] == ["module-1", "module-2", "module-3", "module-4", "experiment", "module-5", "module-6"]


def test_programma_noemt_per_stap_wat_een_agent_nodig_heeft(f):
    md = programma(klaar(f), T, date(2027, 1, 1))
    blokken = md.split("\n## Stap ")[1:]
    assert len(blokken) == 11
    for i, b in enumerate(blokken, 1):
        assert b.startswith(f"{i} van 11: ")
        assert all(f"\n- {veld}: " in b for veld in ("id", "wanneer", "wat je doet", "klaar als", "volgende stap"))
    assert "- volgende stap: module-1\n" in blokken[1] and "- volgende stap: geen, je bent klaar\n" in blokken[10]
    assert "nog niet bekend" in md and "<" not in md


def test_programma_toont_de_datum_per_lesdag(f):
    f["startdata"] = [{"dagen": ["2027-06-01", "2027-06-15", "2027-06-29"], "plaats": "Utrecht", "terugkomuur": "2027-09-27", "plekken": None}]
    md = programma(klaar(f), T, date(2027, 1, 1))
    assert "- Utrecht: dag-1 op 2027-06-01, dag-2 op 2027-06-15, dag-3 op 2027-06-29, terugkomuur op 2027-09-27\n" in md


def test_pagina_schema_en_programma_noemen_dezelfde_stappen(f, tmp_path):
    bouw.bouw(tmp_path, live=False, vandaag=date(2027, 1, 1), f=klaar(f))
    h = (tmp_path / "ai-regisseur/index.html").read_text()
    md = (tmp_path / "ai-regisseur/programma.md").read_text()
    namen = [s["naam"] for s in stappen(f, T)]
    lijst = h.split('<section id="lesdagen"')[1].split("</section>")[0]
    assert re.findall(r"<h3>(.*?)</h3>", lijst) == namen == re.findall(r"^## Stap \d+ van 11: (.*)$", md, re.M)
    graaf = json.loads(re.search(r'ld\+json">(.*?)</script>', h, re.S)[1])["@graph"]
    cursus = next(x for x in graaf if x["@type"] == "Course")
    assert [s["name"] for s in cursus["syllabusSections"]] == namen
    assert '<link rel="alternate" type="text/markdown" href="programma.md"' in h and 'href="programma.md">' in h


def test_roadmap_hoort_bij_dag_3():
    """Net als in het lesmateriaal: op dag 1 de doelen, op dag 3 de roadmap."""
    met = [s["id"] for s in T["route"]["stappen"] if "module" in s and "roadmap" in (s["naam"] + s["doen"] + s["klaar_als"]).lower()]
    assert met == ["module-5"]
