"""Bekijkt de gebouwde site in Chrome op vier breedtes en zonder JavaScript. Meldt wat stuk is; schermbeelden staan in _check/.
Gebruik: python3 hulp/browser.py [map]   (standaard uit/)"""
import functools
import http.server
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

HIER = Path(__file__).parent.parent
UIT = (HIER / (sys.argv[1] if len(sys.argv) > 1 else "uit")).resolve()
CHECK = HIER / "_check"
PAGINAS = {"home": "index.html", "training": "ai-voor-managers/index.html", "privacy": "privacy/index.html", "404": "404.html"}
STANDEN = [(1280, True), (768, True), (390, True), (320, True), (390, False)]



class Stil(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


http.server.ThreadingHTTPServer.request_queue_size = 128  # vijf standen laden tegelijk; met de standaard van 5 vallen er verbindingen weg
# Via een server, want de foutpagina gebruikt links vanaf de hoofdmap.
server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Stil, directory=UIT))
threading.Thread(target=server.serve_forever, daemon=True).start()
ADRES = f"http://127.0.0.1:{server.server_port}/"
fouten = []
CHECK.mkdir(exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome")
    open_ = []
    for breed, js in STANDEN:
        c = b.new_context(viewport={"width": breed, "height": 844}, java_script_enabled=js)
        for naam, pad in PAGINAS.items():
            stand, g = f"{naam}-{breed}{'' if js else '-zonder-js'}", c.new_page()
            g.on("console", lambda m, s=stand: m.type == "error" and fouten.append(f"{s}: console: {m.text}"))
            g.on("request", lambda r, s=stand: not r.url.startswith(ADRES) and fouten.append(f"{s}: verzoek naar {r.url}"))
            g.goto(ADRES + pad)
            if g.evaluate("document.documentElement.scrollWidth > innerWidth"):
                fouten.append(f"{stand}: scrolt zijwaarts")
            open_.append((stand, g))
    # Eén keer wachten voor alle pagina's samen: in tien seconden mag niets uit zichzelf bewegen.
    for i in range(5):
        open_[0][1].wait_for_timeout(2000)
        fouten += [f"{s}: beweegt uit zichzelf" for s, g in open_ if g.evaluate("document.getAnimations().length")]
    for stand, g in open_:
        g.evaluate("document.querySelectorAll('img').forEach(i => i.loading = 'eager')")
        g.wait_for_timeout(150)
        g.screenshot(path=CHECK / f"{stand}.png", full_page=True)
    b.close()
print("\n".join(dict.fromkeys(fouten)) or f"Geen meldingen ({len(PAGINAS) * len(STANDEN)} schermen)")
sys.exit(bool(fouten))
