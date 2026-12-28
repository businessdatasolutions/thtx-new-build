# thtx.nl

De site van THTX voor training en advies over AI, in de huisstijl van Business Data Solutions.

- Bouwen: `python3 bouw.py`. Bekijken: `python3 bekijk.py`, daarna http://127.0.0.1:8768/
- Testen: `python3 -m pytest -q`
- Testadres: https://businessdatasolutions.github.io/thtx-new-build/. Elke push naar `main` test, bouwt en publiceert. De pagina's hebben `noindex`.
- Live: zet de repo-variabele `LIVE` op `true`. De bouw stopt als er nog feiten of antwoorden ontbreken.
- GitHub zet de wekelijkse bouw uit na 60 dagen zonder wijziging in de repo.
- De foutpagina gebruikt adressen vanaf de hoofdmap en heeft daarom pas op thtx.nl de goede opmaak.
- Feiten per training: `gegevens/<training>.json`. Tekst: `tekst/`. Vorm en beeld: `bron/`. Wijzig `uit/` nooit met de hand.
- `null` in een feitenbestand betekent: nog niet bekend, dus niet tonen.
- Interne stukken staan in `docs/`. Die map blijft lokaal.

## Eerste scherm

Gekozen op 28-12-2026: ontwerp A, het resultaat. De bezoeker ziet een ingevulde dia uit het concept in tien dia's. Direct onder het eerste scherm staan de vier vragen uit de vragenkaart.
