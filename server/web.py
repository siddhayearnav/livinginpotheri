"""What the three addresses under /api share: reading a request and answering it."""

import json
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlsplit

STATUS = {"saved": 200, "refused": 400, "full": 429, "failed": 502}


class Handler(BaseHTTPRequestHandler):
    def answer(self, status: int, body: dict, cache: str = "no-store") -> None:
        data = json.dumps(body, allow_nan=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", cache)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def given(self, most: int) -> dict | None:
        """What the page sent. None means it's too long, broken, or from another website."""
        origin = self.headers.get("Origin")
        if origin and urlsplit(origin).netloc not in (self.headers.get("Host"), self.headers.get("X-Forwarded-Host")):
            return None
        try:
            length = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(length)) if 0 < length <= most else None
        except (ValueError, RecursionError):
            return None
        return body if isinstance(body, dict) else None

    def keep(self, most: int, save) -> None:
        given = self.given(most)
        result = "refused" if given is None else save(given)
        self.answer(STATUS[result], {"result": result})

    def log_message(self, *_) -> None:
        """Say nothing, so nobody's request ends up in the logs."""
