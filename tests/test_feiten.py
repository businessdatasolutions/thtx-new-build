import json
from datetime import date

import pytest

from thtx.feiten import datum, euro, extras, komende, laad, live_fouten, prijsregel


def test_prijs():
    assert euro(2650) == "€\u00a02.650"
    assert euro(3206.5) == "€\u00a03.206,50"
    assert prijsregel(2650, "vrijgesteld") == "€\u00a02.650, vrij van btw"
    assert prijsregel(2650, "vrijgesteld", " per persoon") == "€\u00a02.650 per persoon, vrij van btw"
    assert prijsregel(2650, "21") == "€\u00a02.650 zonder btw (€\u00a03.206,50 met btw)"
    assert prijsregel(2650, "onbekend") == "€\u00a02.650 zonder btw"


def test_verlopen_datum_verdwijnt():
    oud = {"dagen": ["2027-01-10", "2027-01-17", "2027-01-24"], "plaats": "Utrecht"}
    nieuw = {"dagen": ["2027-06-01", "2027-06-15", "2027-06-29"], "plaats": "Zwolle"}
    assert komende([nieuw, oud], date(2027, 1, 11)) == [nieuw]
    assert komende([nieuw, oud], date(2027, 1, 10)) == [oud, nieuw]
    assert komende([], date(2027, 1, 1)) == []


def test_datum():
    assert datum("2027-06-01") == "1 juni 2027"


def test_alleen_extras_die_klaar_zijn():
    assert [x["id"] for x in extras({"extras": [{"id": "a", "klaar": True}, {"id": "b", "klaar": False}]})] == ["a"]


def test_live_stopt_bij_onbekende_btw_en_onaffe_extra():
    f = {"btw": "onbekend", "extras": [{"naam": "Online playbook", "klaar": False}]}
    assert live_fouten(f) == ["btw is onbekend", "extra niet klaar: Online playbook"]
    assert live_fouten({"btw": "21", "extras": []}) == []


def test_laden_stopt_bij_ontbrekend_feit(tmp_path, f):
    del f["prijs_team_vanaf"]
    pad = tmp_path / "x.json"
    pad.write_text(json.dumps(f))
    with pytest.raises(SystemExit, match="prijs_team_vanaf"):
        laad(pad)


def test_laden_stopt_bij_onbekende_btw_waarde(tmp_path, f):
    f["btw"] = "9"
    pad = tmp_path / "x.json"
    pad.write_text(json.dumps(f))
    with pytest.raises(SystemExit, match="btw"):
        laad(pad)
