"""POST /api/feedback: saves a message for the owner."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from server import github, web  # noqa: E402


class handler(web.Handler):
    def do_POST(self) -> None:
        self.keep(12_000, github.feedback)
