"""De inhoud van elke pagina, uit feiten (gegevens/) en tekst (tekst/)."""
from datetime import date
from html import escape

from thtx.feiten import datum, extras, komende, prijsregel
from thtx.omhulsel import formulier
from thtx.route import stappen

KNOP = '<a class="knop" href="#aanvraag">Vraag de leergang aan</a>'


def e(tekst: str) -> str:
    return escape(tekst, quote=False)


def _alineas(regels: list[str]) -> str:
    return "".join(f"<p>{e(r)}</p>" for r in regels)


def _sectie(naam: str, kop: str, inhoud: str) -> str:
    return f'<section id="{naam}" aria-labelledby="k-{naam}"><div class="breed"><h2 id="k-{naam}">{e(kop)}</h2>\n{inhoud}</div></section>\n'


PIJL = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12h15M13 6l6 6-6 6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'


def _rijen(links: list[list[str]]) -> str:
    """Grote links onder elkaar (ontwerp C, 28-12-2026). De hele rij is klikbaar."""
    li = "".join(f'<li><a href="{adres}"><b>{e(naam)}</b><span>{e(uitleg)}</span>{PIJL}</a></li>' for adres, naam, uitleg in links)
    return f'<ul class="rijen">{li.replace("AI-voorstel", "<i>AI-voorstel</i>")}</ul>' if li else ""


def open_punten(t: dict, f: dict) -> list[str]:
    """Vragen waar de eigenaar het antwoord nog op moet geven. Ze staan niet op de pagina."""
    return [f"vraag zonder antwoord: {q['v']}" for q in t["vragen"]["lijst"] if q["a"] is None]


def concept_punten(home: dict) -> list[str]:
    """Een leergang op home is een concept tot de eigenaar hem vaststelt ("vast": true bij die leergang in tekst/home.json)."""
    return [] if all(c.get("vast") for c in home["collegas"]) else ["de leergangen op home zijn nog een concept"]


def _inbegrepen(f: dict, t: dict) -> list[str]:
    return t["data"]["inbegrepen"] + [f"{x['naam']} ({x['duur'][0].lower() + x['duur'][1:]})" for x in extras(f)]


def _dia(t: dict) -> str:
    d = t["dia"]
    rijen = "".join(f'<li{" class=nu" if i == d["nu"] else ""}>{e(n)}</li>' for i, n in enumerate(d["lijst"], 1))
    return f'''<figure><div class="deck"><ol>{rijen}</ol><div class="dia"><p class="dia-kop">{e(d["lijst"][d["nu"] - 1])}</p><p>{e(d["tekst"])}</p><p class="stil">Waarom eerst?</p><p>{e(d["waarom"])}</p></div></div>
<figcaption>{e(d["bij"])}</figcaption></figure>'''


def _quotes(f: dict, quotes: list[str]) -> str:
    return '<figure class="quotes"><blockquote>' + "".join(f"<p>“{e(q)}”</p>" for q in quotes) + f'</blockquote><figcaption>{e(f["quote_van"])}</figcaption></figure>'


def _paneel(f: dict, t: dict) -> str:
    """De zwarte kolom met de belofte, de knop en de feiten. Op een breed scherm blijft hij staan terwijl je leest."""
    kop = e(t["kop"]).replace("AI-strategie", '<span class="heel">AI-strategie</span>')
    feiten = [("Duur", f"{f['duur']}, {f['vorm'].lower()}"), ("Alleen", prijsregel(f["prijs_persoon"], f["btw"], " per persoon")),
              ("Met je team", f"Vanaf {prijsregel(f['prijs_team_vanaf'], f['btw'], ' per persoon')}"), ("Cijfer", f"{f['cijfer']}, gegeven door deelnemers")]
    return f'''<div class="paneel zwart"><div><p class="stil">Leergang {e(t["voor"][0].lower() + t["voor"][1:])}</p><h1>{kop}</h1><p class="intro">{e(t["intro"])}</p>{KNOP}
<dl>{"".join(f"<div><dt>{a}</dt><dd>{e(b)}</dd></div>" for a, b in feiten)}</dl></div></div>'''


def _data(f: dict, t: dict, vandaag: date) -> str:
    data = komende(f["startdata"], vandaag)
    if not data:
        p = t["prijs"]
        return f'<p class="groot">{e(p["geen_datum"])}</p><p>{e(p["geen_datum_uitleg"])}</p>'
    terug = any(x["id"] == "terugkomuur" for x in extras(f))
    regels = []
    for s in data:
        extra = f"<p>Terugkomuur: {datum(s['terugkomuur'])}, online</p>" if terug and s.get("terugkomuur") else ""
        plekken = f"<p>Nog {s['plekken']} plekken</p>" if s.get("plekken") else ""
        regels.append(f'<li><p class="groot">{e(s["plaats"])}</p><p>{", ".join(datum(d) for d in s["dagen"])}</p>{extra}{plekken}</li>')
    return f'<ul class="startdata">{"".join(regels)}</ul>'


def _dagen(route: list[dict]) -> str:
    """De stappen per lesdag bij elkaar, met de dag groot ernaast. Een stap buiten de lesdagen krijgt een eigen rij."""
    groepen: list[tuple[str, list[dict]]] = []
    for s in route:
        dag = s["wanneer"].split(",")[0] if s["wanneer"].startswith("Dag ") else ""
        if dag and groepen and groepen[-1][0] == dag:
            groepen[-1][1].append(s)
        else:
            groepen.append((dag, [s]))
    uit = []
    for dag, stap in groepen:
        li = "".join(f'<li><p class="stil">{e(i["wanneer"])}</p><div><h3>{e(i["naam"])}</h3><p>{e(i["doen"])}</p><p class="stil">Klaar als: {e(i["klaar_als"][0].lower() + i["klaar_als"][1:])}</p></div></li>' for i in stap)
        nr = f'<p class="nr" aria-hidden="true"><span>Dag</span>{dag[4:]}</p>' if dag else ""
        uit.append(f'<div class="dag{"" if dag else " los"}">{nr}<ol>{li}</ol></div>')
    return "".join(uit)


def training(f: dict, t: dict, vandaag: date) -> str:
    """Ontwerp C (gekozen 28-12-2026): links een vaste kolom, rechts de inhoud."""
    persoon, team = prijsregel(f["prijs_persoon"], f["btw"]), "vanaf " + prijsregel(f["prijs_team_vanaf"], f["btw"], " per persoon")
    klaar = {x["id"] for x in extras(f)}
    v, r, vb, k = t["vier_vragen"], t["route"], t["voorbereiden"], t["kijk_mee"]
    delen = [
        ("voor-wie", t["voor_wie"]["kop"], f'<div>{_alineas(t["voor_wie"]["tekst"])}</div><img src="../beeld/blazer-geelgroen.webp" width="900" height="1200" alt="">'),
        ("vier-vragen", v["kop"], f'<p>{e(v["intro"])}</p><ol class="vier">' + "".join(f"<li><h3>{e(b)}</h3><p>{e(c)}</p></li>" for _, b, c in v["vragen"]) + "</ol>"),
        ("resultaat", t["dia"]["kop"], _dia(t)),
        ("lesdagen", r["kop"], f'<p>{e(r["intro"])}</p>{_dagen(stappen(f, t))}<p>{e(r["agent"])} <a href="programma.md">{e(r["agent_link"])}</a>.</p>'),
        # Beide quotes horen bij dezelfde deelnemer en staan daarom in één blok met één afzender.
        ("ervaringen", t["ervaringen"]["kop"], _quotes(f, f["quotes"])),
        ("kijk-mee", k["kop"], '<div class="beelden">' + "".join(
            f'<figure><img src="../beeld/{n}.webp" width="1200" height="700" alt="{escape(alt)}" loading="lazy"><figcaption>{e(b)}</figcaption></figure>'
            for n, alt, b in k["beelden"]) + f'</div><p class="stil">{e(k["bij"])}</p>{_rijen([k["link"]])}'),
        ("trainer", t["trainer"]["kop"], _alineas(t["trainer"]["tekst"])),
        ("voorbereiden", vb["kop"], "".join(f'<h3>{e(kop)}</h3><ul>{"".join(f"<li>{e(x)}</li>" for x in regels)}</ul>' for kop, regels in vb["lijsten"])),
    ]
    if klaar:
        x = t["extras"]
        delen.append(("extras", x["kop"], f'<p>{e(x["intro"])}</p><dl class="extras">' + "".join(
            f'<div><dt><h3>{e(i["naam"])}</h3><span class="stil">{e(i["duur"])}</span></dt><dd>{e(x["tekst"][i["id"]])}</dd></div>' for i in extras(f)) + "</dl>"))
    vul = {"persoon": prijsregel(f["prijs_persoon"], f["btw"], " per persoon"), "team": team, "team_max": f["team_max"], "inbegrepen": ", ".join(["drie lesdagen", "het lesmateriaal", "toegang tot een frontiermodel voor de duur van de leergang"] + [x["naam"] if x["id"] == "gemini" else x["naam"].lower() for x in extras(f)])}
    a = t["aanvraag"]
    delen += [
        ("prijs", t["prijs"]["kop"], f'''<div class="prijzen"><div><p class="stil">Alleen</p><p class="groot">{persoon}</p><p>per persoon</p></div>
<div><p class="stil">Met je team</p><p class="groot">Vanaf {prijsregel(f["prijs_team_vanaf"], f["btw"])}</p><p>per persoon, voor een team tot en met {f["team_max"]} personen</p></div>
<div><p class="stil">Eerstvolgende leergang</p>{_data(f, t, vandaag)}</div></div>'''),
        ("data", t["data"]["kop"], "<ul>" + "".join(f"<li>{e(x)}</li>" for x in _inbegrepen(f, t)) + f'</ul><p>{e(t["data"]["team"])}</p>'),
        ("team", t["team"]["kop"], _alineas(t["team"]["tekst"]) + f'<p>Een team tot en met {f["team_max"]} personen betaalt {team}.</p>'),
        ("vragen", t["vragen"]["kop"], '<div class="vragen">' + "".join(
            f'<div><h3>{e(q["v"])}</h3><p>{e(q["a"].format(**vul))}</p></div>' for q in t["vragen"]["lijst"]
            if q["a"] and (q.get("extra") is None or q["extra"] in klaar)) + "</div>"),
        ("aanvraag", a["kop"], f'<p>{e(a["tekst"])}</p>{formulier(f, bool(komende(f["startdata"], vandaag)))}'),
    ]
    html, donker = "", True  # de achtergronden wisselen elkaar af, ook als er een deel bij komt; de ervaringen zijn zwart
    for naam, kop, inhoud in delen:
        klas = "zwart" if naam == "ervaringen" else "creme" if donker else "wit"
        donker = donker if naam == "ervaringen" else not donker
        if naam == "aanvraag":
            html += f'<div class="knopbalk">{KNOP}</div>\n'  # op een telefoon plakt deze balk onderaan tot je bij het formulier bent
        html += f'<section id="{naam}" class="{klas}" aria-labelledby="k-{naam}"><h2 id="k-{naam}">{e(kop)}</h2>\n{inhoud}</section>\n'
    return f'<div class="kolommen">{_paneel(f, t)}\n<div class="lees-kolom">{html}</div></div>'


def _leergang(c: dict, t: dict) -> str:
    li = [f"<li><h4>{e(m)}</h4><p>{e(t['modules'][m])}</p></li>" for m in c["modules"]]
    # Twee modules van een dagdeel vormen samen een dag. De nummers staan niet in beeld; start houdt ze goed voor een schermlezer.
    dagen = "".join(f'<div><p class="dagkop">Dag {i // 2 + 1}</p><ol start="{i + 1}">{"".join(li[i:i + 2])}</ol></div>' for i in range(0, len(li), 2))
    status = "" if c.get("vast") else f'<p class="stil">{e(t["leergang_status"])}</p>'
    link = _rijen(c.get("links", []))
    return f'''<section id="{c["id"]}" class="leergang" aria-labelledby="k-{c["id"]}"><div class="breed">
<div class="persoon"><img src="beeld/{c["beeld"]}.webp" width="900" height="1200" alt="" loading="lazy"></div>
<div class="gegevens"><h2 id="k-{c["id"]}">{e(c["vraag"])}</h2><h3>Leergang {e(c["leergang"])}</h3><dl><dt>Voor wie</dt><dd>{e(c["voor"])}</dd><dt>Resultaat</dt><dd>{e(c["resultaat"])}</dd><dt>Vorm</dt><dd>{len(c["modules"])} modules van één dagdeel, samen {len(c["modules"]) // 2} dagen.</dd></dl>{status}</div>
<div class="leerdagen">{dagen}</div>{link}</div></section>
'''


def _ingang(t: dict) -> str:
    """Vier collega's met een vraag. Elke vraag linkt naar de leergang eronder. De balk met de knop plakt zolang je hier bent."""
    rij = "".join(f'''<a href="#{c["id"]}"><span class="ballon">{e(c["vraag"])}</span><img src="beeld/{c["beeld"]}.webp" width="900" height="1200" alt=""></a>''' for c in t["collegas"])
    return f'''<div class="zaal"><nav class="breed rij" aria-label="Vier vragen over AI">{rij}</nav></div>
<div class="balk"><div class="breed"><a class="knop" href="#trainingen">{e(t["knop"])}</a></div></div>
<div id="trainingen">{"".join(_leergang(c, t) for c in t["collegas"])}</div>'''


def home(f: dict, t: dict) -> str:
    return f'''<div class="ingang"><div class="breed held"><h1>{e(t["kop"])}</h1><p class="zin">{e(t["belofte"])}</p></div>
{_ingang(t)}</div>
{_sectie("ervaringen", t["ervaringen_kop"], _quotes(f, f["quotes"][:1]))}'''


def privacy(f: dict, t: dict) -> str:
    def blok(b):
        return "<ul>" + "".join(f"<li>{e(r)}</li>" for r in b) + "</ul>" if isinstance(b, list) else f"<p>{e(b)}</p>"
    delen = "".join(f"<h2>{e(kop)}</h2>{''.join(map(blok, b))}" for kop, b in t["delen"])
    return (f'<div class="opening breed lees"><h1>{e(t["kop"])}</h1><p class="intro">{e(t["intro"])}</p>{delen}'
            '<p><a href="../ai-regisseur/">Terug naar de leergang</a></p></div>\n')


def nietgevonden() -> str:
    return ('<div class="opening breed lees"><h1>Deze pagina bestaat niet</h1><p class="intro">Misschien zocht je de leergang De AI-regisseur.</p>'
            '<p><a class="knop" href="/ai-regisseur/">Bekijk de leergang</a></p></div>\n')
