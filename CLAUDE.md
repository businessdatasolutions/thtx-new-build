# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Static site for thtx.nl (Dutch AI training and advice by THTX / Business Data Solutions). A small Python generator, standard library only, writes HTML to `uit/`. Code, identifiers, comments, site copy and commit messages are all in Dutch.

## Commands

```bash
python3 bouw.py                # build into uit/ and check the result
python3 bouw.py --live         # same, without noindex and with a sitemap; stops while facts or answers are missing
python3 bekijk.py              # serve uit/ at http://127.0.0.1:8768/ (optional: <folder> <port>)

python3 -m pytest -q                                    # all tests
python3 -m pytest -q -m "not browser"                   # what CI runs
python3 -m pytest -q tests/test_controle.py::test_goede_site   # one test

python3 hulp/browser.py        # check uit/ in Chrome at several widths and without JS; screenshots in _check/
python3 hulp/overlap.py uit <folder>   # find sentences copied from the source texts in <folder>
```

There is no linter. Tests marked `browser` need Playwright and an installed Chrome; they are skipped if Playwright is missing. `hulp/beelden.py` is a one-off image generator that depends on another local project.

## Architecture

`bouw.py:bouw()` combines three kinds of source:

- `gegevens/ai-regisseur.json`: facts (prices, VAT, dates, extras). `null` means not known yet, so not shown. Required keys are in `SLEUTELS` in `thtx/feiten.py`.
- `tekst/*.json`: copy per page, including `titel`, `omschrijving` and `gewijzigd` (feeds the footer and the sitemap; set by hand).
- `bron/`: CSS, JS and images. `bron/ai-voorstel.html` is a handwritten page body; the other pages are rendered in `thtx/paginas.py`.

`thtx/omhulsel.py` wraps every page in the shared head, header and footer, and also holds the request form. Never edit `uit/` by hand.

Things that span several files:

- **One route, three outputs.** `thtx/route.py:stappen()` feeds the training page, the schema.org data (`thtx/schema.py`) and `programma.md`, a Markdown version for AI agents. Module names and descriptions live in `tekst/home.json`; `met_modules()` merges them into the route and stops the build if the module list in `tekst/ai-regisseur.json` differs.
- **Extras are gated.** An extra with `"klaar": false` must not appear anywhere: not in the route, FAQ, price text or schema. Route steps and FAQ entries point to one through their `extra` key.
- **Dates expire.** `komende()` drops start dates that have passed, and the weekly CI build removes them from the site. Date-dependent functions take `vandaag` as a parameter, so tests can use a fixed date.
- **Going live is gated.** `--live` stops on unknown VAT, unfinished extras, FAQ answers that are `null`, and courses on home without `"vast": true`. Do not invent these values to get past the check; the owner decides them.

`thtx/controle.py` checks the built site, but only when `bouw.py` runs as a script, not when a test calls `bouw()`. Rules that affect how you write:

- FAQ answers on the training page have at most 60 words and name "De AI-regisseur".
- Some words are forbidden in the HTML (`VERBODEN`), such as "BDS" and "gratis".
- `site.css` has no colour codes and no `@font-face`; use the variables from `shared.css`.
- No external scripts, stylesheets or images, no cookies, no dead links or anchors.
- `bron/shared.css` must be identical to the stylebook in `~/Projects/brand-project/stylebook/shared.css`. This is only checked where that file exists, so not in CI. Put site-specific styles in `bron/site.css`.

The form posts to Formspree and must also work without JavaScript. Browser tests mock Formspree, so nothing is sent.

## Publishing

Every push to `main` tests, builds and publishes to https://businessdatasolutions.github.io/thtx-new-build/ with `noindex`. Setting the repo variable `LIVE` to `true` makes CI build with `--live`. GitHub turns off the weekly build after 60 days without changes to the repo.

Links are relative because the test site runs in a subfolder. The exception is `404.html`, which uses absolute paths and so only looks right on thtx.nl.

`docs/` holds internal documents (including the PRD) and is gitignored: keep it local.
