"""Builds the site and opens it on this computer, with the same addresses as the real one.

    python serve.py            then open http://localhost:8000
    python serve.py 9000       on another port

Prices and forms work too. Nothing is saved unless `feedback_token` is set.
"""

import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

import build
from api import costs, feedback, prices

API = {"/api/prices": prices.handler, "/api/costs": costs.handler, "/api/feedback": feedback.handler}


class Site(SimpleHTTPRequestHandler):
    """The built pages, without .html in their addresses, and the three addresses under /api."""

    extensions_map = SimpleHTTPRequestHandler.extensions_map | {".js": "text/javascript", ".woff2": "font/woff2"}
    protocol_version = "HTTP/1.0"

    def do_GET(self) -> None:
        address = urlsplit(self.path).path
        if address in API:
            return self.answer_with(API[address], "do_GET")
        if address != "/" and "." not in address:
            self.path = f"{address}.html"
        super().do_GET()

    def do_POST(self) -> None:
        kind = API.get(urlsplit(self.path).path)
        return self.answer_with(kind, "do_POST") if kind else self.send_error(404)

    def answer_with(self, kind, method: str) -> None:
        if not hasattr(kind, method):
            return self.send_error(405)
        self.__class__ = type("Api", (kind, Site), {})
        getattr(self, method)()

    def log_message(self, *_) -> None:
        pass


def server(port: int = 8000, folder=build.DIST) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", port), partial(Site, directory=folder))


if __name__ == "__main__":
    build.build()
    with server(int(sys.argv[1]) if len(sys.argv) > 1 else 8000) as running:
        print(f"Open http://localhost:{running.server_port}")
        running.serve_forever()
