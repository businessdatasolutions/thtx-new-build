import json
from pathlib import Path

import pytest

HIER = Path(__file__).parent.parent


@pytest.fixture
def f():
    """De echte feiten, met een vaste stand: geen startdatum en geen extra klaar."""
    feiten = json.loads((HIER / "gegevens/ai-voor-managers.json").read_text())
    feiten["startdata"] = []
    feiten["btw"] = "onbekend"
    for x in feiten["extras"]:
        x["klaar"] = False
    return feiten
