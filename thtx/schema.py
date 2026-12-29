"""Gestructureerde gegevens (schema.org) uit dezelfde feiten als de zichtbare tekst. Bewust zonder beoordelingen."""
from datetime import date

from thtx.feiten import komende

ADRES = "https://thtx.nl/"
ORG, TRAINER = ADRES + "#organisatie", ADRES + "#trainer"


def _aanbod(naam: str, bedrag: int, btw: str) -> dict:
    prijs = {"@type": "PriceSpecification", "price": bedrag, "priceCurrency": "EUR"}
    if btw != "onbekend":
        prijs["valueAddedTaxIncluded"] = btw == "vrijgesteld"
    return {"@type": "Offer", "name": naam, "category": "Paid", "price": bedrag, "priceCurrency": "EUR", "priceSpecification": prijs}


def _vanaf(naam: str, bedrag: int, btw: str) -> dict:
    """Een vanafprijs per persoon. Zonder vaste prijs, want die hangt af van het team."""
    aanbod = _aanbod(naam, bedrag, btw)
    del aanbod["price"], aanbod["priceSpecification"]["price"]
    aanbod["priceSpecification"] |= {"minPrice": bedrag, "unitText": "per persoon"}
    return aanbod


def _kruimels(naam: str, url: str) -> dict:
    stappen = [("Home", ADRES), (naam, url)]
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": n, "item": u} for i, (n, u) in enumerate(stappen, 1)]}


def _training(f: dict, vandaag: date, route: list[dict]) -> dict:
    cursus = {
        "@type": "Course", "@id": f["url"] + "#training", "name": f["naam"], "url": f["url"], "inLanguage": "nl",
        "description": "Leergang van 3 lesdagen voor wie meebeslist over AI en strategie. Je maakt een AI-strategie voor je eigen organisatie.",
        "coursePrerequisites": f["voorkennis"], "provider": {"@id": ORG},
        "offers": [_aanbod("Per persoon", f["prijs_persoon"], f["btw"]),
                   _vanaf(f"Team tot en met {f['team_max']} personen", f["prijs_team_vanaf"], f["btw"])],
    }
    if route:
        cursus["syllabusSections"] = [{"@type": "Syllabus", "name": s["naam"], "description": s["doen"]} for s in route]
    if data := komende(f["startdata"], vandaag):
        cursus["hasCourseInstance"] = [{
            "@type": "CourseInstance", "courseMode": "Onsite", "startDate": s["dagen"][0], "endDate": s["dagen"][-1],
            "instructor": {"@id": TRAINER},
            "location": {"@type": "Place", "name": s["plaats"],
                         "address": {"@type": "PostalAddress", "addressLocality": s["plaats"], "addressCountry": "NL"}},
            "offers": _aanbod("Per persoon", f["prijs_persoon"], f["btw"]),
        } for s in data]
    return cursus


def schema(f: dict, pagina: str, vandaag: date, route: list[dict] = ()) -> list[dict]:
    org = {"@type": "Organization", "@id": ORG, "name": "THTX", "url": ADRES, "logo": ADRES + "beeld/logo.svg", "email": f["mail"],
           "parentOrganization": {"@type": "Organization", "name": "Business Data Solutions", "url": "https://businessdatasolutions.nl/"}}
    if pagina == "home":
        return [org, {"@type": "WebSite", "@id": ADRES + "#site", "name": "THTX", "url": ADRES, "inLanguage": "nl", "publisher": {"@id": ORG}}]
    if pagina == "privacy":
        return [org, _kruimels("Privacy", ADRES + "privacy/")]
    if pagina == "voorstel":
        return [org, _kruimels("AI-voorstel beoordelen", ADRES + "ai-voorstel-beoordelen/")]
    trainer = {"@type": "Person", "@id": TRAINER, "name": f["trainer"]["naam"], "jobTitle": "Trainer", "worksFor": {"@id": ORG}}
    if f["trainer"]["url"]:
        trainer["sameAs"] = [f["trainer"]["url"]]
    return [org, trainer, _training(f, vandaag, route), _kruimels(f["naam"], f["url"])]
