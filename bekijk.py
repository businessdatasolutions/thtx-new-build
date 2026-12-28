"""Lokale server voor uit/ op http://127.0.0.1:8768/. De gewone http.server laat maar vijf verbindingen wachten en laat dan beelden wegvallen."""
import functools, http.server, pathlib, sys

class Server(http.server.ThreadingHTTPServer):
    request_queue_size = 128

class Verzoek(http.server.SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 30
    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

# Een andere map op een andere poort: python3 bekijk.py archief/ronde-3/uit 8767
map_, poort = (sys.argv[1:] + ["uit", "8768"][len(sys.argv) - 1:])[:2]
Server(("127.0.0.1", int(poort)), functools.partial(Verzoek, directory=pathlib.Path(__file__).parent / map_)).serve_forever()
