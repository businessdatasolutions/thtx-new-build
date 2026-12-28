"""Head, kop en voet: alles wat op elke pagina gelijk is."""
import json
from html import escape as e

from thtx.feiten import datum
from thtx.schema import ADRES

TOREN = '<svg class="toren" viewBox="7.5 0 24.5 29" aria-hidden="true"><g fill="currentColor"><path d="M9 29 11 10h6l2 19zM8 8.5h12L19 10H9zM11 5h6v3.5h-6z"/><path d="M10.5 5Q10.5 1.5 14 1.5T17.5 5zM13.5 0h1v1.8h-1z"/></g><path fill="var(--primary)" d="M13 6h2v2h-2z"/><path fill="none" stroke="var(--primary)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" d="m21 4 5 3-5 3m5-6 5 3-5 3"/></svg>'
FORMSPREE = "https://formspree.io/f/xqkyqoez"  # tijdelijk: het formulier van businessdatasolutions.nl
MAIL = "witek@businessdatasolutions.nl"


def formulier(f: dict, heeft_datum: bool) -> str:
    """De aanvraag. Zonder script stuurt de browser hem gewoon naar Formspree, met script blijft de bezoeker op de pagina."""
    mx = f["team_max"]
    fout = f"Versturen lukte niet. Je tekst staat er nog. Probeer het opnieuw of mail naar {MAIL}."
    dank = "Bedankt voor je aanvraag. Je krijgt een antwoord per e-mail." + ("" if heeft_datum else " Je hoort als eerste wanneer de training begint.")
    via = "".join(f"<option>{k}</option>" for k in ("Google", "Een AI-assistent", "LinkedIn", "Via iemand", "Anders"))
    return f'''<form class="aanvraag" action="{FORMSPREE}" method="post" aria-labelledby="k-aanvraag" data-max="{mx}" data-fout="{fout}">
<fieldset><legend>Met wie kom je?</legend><label><input type="radio" name="wie" value="alleen" checked> Ik kom alleen</label><label><input type="radio" name="wie" value="team"> Ik kom met mijn team</label></fieldset>
<p class="aantal"><label for="f-aantal">Met hoeveel personen? (2 tot en met {mx})</label><input id="f-aantal" name="aantal" type="number" inputmode="numeric"></p>
<p><label for="f-naam">Je naam</label><input id="f-naam" name="name" autocomplete="name" maxlength="100" required></p>
<p><label for="f-mail">Je e-mailadres</label><input id="f-mail" name="email" type="email" autocomplete="email" maxlength="200" required></p>
<p><label for="f-org">Je organisatie (mag leeg blijven)</label><input id="f-org" name="organisatie" autocomplete="organization" maxlength="200"></p>
<p class="ruim"><label for="f-bericht">Welke AI-vraag speelt er? (mag leeg blijven)</label><textarea id="f-bericht" name="message" rows="4" maxlength="5000"></textarea></p>
<p><label for="f-via">Hoe vond je ons? (mag leeg blijven)</label><select id="f-via" name="gevonden_via"><option value="">Kies een antwoord</option>{via}</select></p>
<input type="hidden" name="_subject" value="Aanvraag {f["naam"]}">
<p class="val" aria-hidden="true"><label>Laat leeg <input name="_gotcha" tabindex="-1" autocomplete="off"></label></p>
<div class="ruim"><button class="knop" type="submit">Verstuur je aanvraag</button><p class="fout" role="alert"></p>
<p class="stil">We gebruiken je gegevens om je te antwoorden. Lees de <a href="../privacy/">privacyverklaring</a>.</p></div></form>
<p class="dank" tabindex="-1" hidden>{dank}</p>'''


def omhulsel(titel: str, omschrijving: str, pad: str, inhoud: str, schema: list[dict], live: bool, gewijzigd: str) -> str:
    """pad is "" voor home, "privacy/" voor een onderliggende pagina en "404.html" voor de foutpagina."""
    # De foutpagina kan op elk adres verschijnen, dus daar zijn de links absoluut.
    los = pad == "404.html"
    w = "/" if los else "../" * pad.count("/")
    thuis = w or "./"
    robots = "" if live and not los else '<meta name="robots" content="noindex">\n'
    vast = "" if los else (
        f'<link rel="canonical" href="{ADRES}{pad}">\n<meta property="og:url" content="{ADRES}{pad}">\n'
        f'<meta property="og:type" content="website">\n<meta property="og:locale" content="nl_NL">\n<meta property="og:title" content="{e(titel)}">\n'
        f'<meta property="og:description" content="{e(omschrijving)}">\n<meta property="og:image" content="{ADRES}beeld/delen.jpg">\n'
        f'<meta name="twitter:card" content="summary_large_image">\n')
    graaf = json.dumps({"@context": "https://schema.org", "@graph": schema}, ensure_ascii=False).replace("<", "\\u003c")
    ld = f'<script type="application/ld+json">{graaf}</script>\n' if schema else ""
    script = f'<script src="{w}formulier.js" defer></script>\n' if "<form" in inhoud else ""
    if 'class="hoofdstuk"' in inhoud:
        script = f'<link rel="stylesheet" href="{w}ai-voorstel.css">\n<script src="{w}ai-voorstel.js" defer></script>\n'
    agent = '<link rel="alternate" type="text/markdown" href="programma.md" title="Het programma voor AI-assistenten">\n' if pad == "ai-voor-managers/" else ""
    return f"""<!DOCTYPE html>
<html lang="nl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titel)}</title>
<meta name="description" content="{e(omschrijving)}">
{robots}{vast}<link rel="icon" href="{w}beeld/logo.svg" type="image/svg+xml">
<link rel="stylesheet" href="{w}shared.css">
<link rel="stylesheet" href="{w}site.css">
{ld}{script}{agent}</head>
<body>
<a class="sla-over" href="#inhoud">Naar de inhoud</a>
<header class="kop"><div class="breed">
<a class="merk" href="{thuis}">{TOREN}<span><b>THTX</b> <small>door Business <br>Data Solutions</small></span></a>
<p class="belofte" lang="en">Training <br>Business <br>Excellence</p>
</div></header>
<main id="inhoud">
{inhoud}
</main>
<footer class="voet"><div class="breed">
<p>Geschreven door Witek ten Hove. Laatst gewijzigd op <time datetime="{gewijzigd}">{datum(gewijzigd)}</time>.</p>
<nav aria-label="Voet"><a href="mailto:{MAIL}">{MAIL}</a><a href="{w}privacy/">Privacyverklaring</a><a href="https://businessdatasolutions.nl/">Business Data Solutions</a></nav>
</div></footer>
</body>
</html>
"""
