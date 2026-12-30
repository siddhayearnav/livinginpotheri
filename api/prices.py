"""GET /api/prices: today's figures. The host's network keeps the answer, so a crowd reaches this code only every 15 minutes."""

import sys
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from server import github, prices, web  # noqa: E402


class handler(web.Handler):
    def do_GET(self) -> None:
        if urlsplit(self.path).query:  # each different query would skip the kept answer
            return self.answer(400, {"result": "refused"})
        try:
            figures, seconds = prices.today()
        except github.FAULTS:
            return self.answer(503, {"result": "failed"})
        self.answer(200, figures, f"public, max-age=0, s-maxage={seconds}, stale-while-revalidate=3600, stale-if-error=86400")
