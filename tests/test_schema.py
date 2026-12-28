import json
from datetime import date

from thtx.schema import schema

VANDAAG = date(2027, 1, 1)
START = {"dagen": ["2027-06-01", "2027-06-15", "2027-06-29"], "plaats": "Utrecht"}


def soorten(lijst):
    return [x["@type"] for x in lijst]


def test_soorten(f):
    assert soorten(schema(f, "training", VANDAAG)) == ["Organization", "Person", "Course", "BreadcrumbList"]
    assert soorten(schema(f, "home", VANDAAG)) == ["Organization", "WebSite"]
    assert soorten(schema(f, "privacy", VANDAAG)) == ["Organization", "BreadcrumbList"]


def test_course_zonder_datum(f):
    c = schema(f, "training", VANDAAG)[2]
    assert "hasCourseInstance" not in c
    assert c["offers"][0]["price"] == 2650 and c["offers"][0]["priceCurrency"] == "EUR"
    team = c["offers"][1]
    assert "price" not in team and team["priceSpecification"]["minPrice"] == 1995 and team["priceSpecification"]["unitText"] == "per persoon"
    assert c["provider"]["@id"] == "https://thtx.nl/#organisatie"


def test_course_met_datum(f):
    f["startdata"] = [START]
    i = schema(f, "training", VANDAAG)[2]["hasCourseInstance"][0]
    assert (i["startDate"], i["endDate"], i["location"]["address"]["addressLocality"]) == ("2027-06-01", "2027-06-29", "Utrecht")
    assert i["offers"]["price"] == 2650


def test_verlopen_datum_staat_niet_in_het_schema(f):
    f["startdata"] = [START]
    assert "hasCourseInstance" not in schema(f, "training", date(2027, 6, 2))[2]


def test_btw_staat_er_alleen_als_hij_bekend_is(f):
    def prijs(btw):
        return schema(f | {"btw": btw}, "training", VANDAAG)[2]["offers"][0]["priceSpecification"]
    assert "valueAddedTaxIncluded" not in prijs("onbekend")
    assert prijs("21")["valueAddedTaxIncluded"] is False


def test_geen_beoordeling_en_geen_onaffe_extra(f):
    tekst = json.dumps(schema(f, "training", VANDAAG), ensure_ascii=False)
    assert "ating" not in tekst and "8,7" not in tekst and "playbook" not in tekst.lower()


def test_trainerlink_alleen_als_die_bekend_is(f):
    assert "sameAs" not in schema(f, "training", VANDAAG)[1]
    f["trainer"]["url"] = "https://www.linkedin.com/in/voorbeeld/"
    assert schema(f, "training", VANDAAG)[1]["sameAs"] == ["https://www.linkedin.com/in/voorbeeld/"]
