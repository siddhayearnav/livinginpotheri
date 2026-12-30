"""POST /api/costs: saves what a visitor pays, for the prices."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from server import prices, web  # noqa: E402


class handler(web.Handler):
    def do_POST(self) -> None:
        self.keep(2_000, prices.save)
