"""Keeps what visitors send. Each message or entry becomes an issue in the owner's private GitHub repository.

The host doesn't keep files, so nothing can be stored beside the site. Saving stays off until the project's
environment variables hold a `feedback_token`; the private repository's README has the steps.
"""

import json
import os
import re
from datetime import UTC, datetime, timedelta
from http.client import HTTPException
from urllib.request import Request, urlopen

REPOSITORY = "siddhayearnav/flatorhostel-feedback"  # must stay private: visitors are told that only the owner reads this
KINDS = ["Wrong price", "Not working", "Idea"]
PAGES = ["opening", "Compare", "My place", "Calculator", "Areas", "Method"]
LONGEST = 1000
PER_HOUR = {"feedback": 100, "costs": 300}  # from everyone. Together they stay under the 500 an hour that GitHub allows
COSTS = "Costs: "  # how an entry's title starts
FAULTS = (OSError, HTTPException, ValueError, KeyError, TypeError)


def token() -> str | None:
    return os.environ.get("feedback_token") or None


def without_contacts(text: str) -> str:
    """Take out phone numbers and email addresses, which this project never keeps."""
    text = re.sub(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", "[email removed]", text)
    return re.sub(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{9}(?!\d)", "[number removed]", text)


def ask(path: str, key: str, data: dict | None = None):
    request = Request(
        f"https://api.github.com/repos/{REPOSITORY}{path}", data=json.dumps(data).encode() if data else None,
        headers={"Authorization": f"Bearer {key}", "Accept": "application/vnd.github+json", "User-Agent": "flatorhostel"},
    )
    with urlopen(request, timeout=10) as reply:
        return json.load(reply)


def moment(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def full(kind: str, key: str) -> bool:
    """Whether this hour already holds all we take of this kind. GitHub is asked, since many copies of this code can run at once."""
    start, count = datetime.now(UTC) - timedelta(hours=1), 0
    for page in range(1, 6):
        issues = ask(f"/issues?state=all&since={start:%Y-%m-%dT%H:%M:%SZ}&per_page=100&page={page}", key)
        count += sum(moment(i["created_at"]) >= start and i["title"].startswith(COSTS) == (kind == "costs") for i in issues)
        if count >= PER_HOUR[kind]:
            return True
        if len(issues) < 100:
            return False
    return True


def store(kind: str, title: str, body: str) -> str:
    """Save one issue. Returns "saved", "full" or "failed"."""
    key = token()
    if not key:
        return "failed"
    try:
        if not ask("", key)["private"]:
            return "failed"
        if full(kind, key):
            return "full"
        ask("/issues", key, {"title": title, "body": body})
    except FAULTS:
        return "failed"
    return "saved"


def feedback(given: dict) -> str:
    """Save one message, or return "refused" when it isn't what the form sends."""
    kind, words, page = given.get("kind"), given.get("words"), given.get("page")
    if kind not in KINDS or page not in PAGES or not isinstance(words, str) or not words.strip() or len(words) > LONGEST:
        return "refused"
    words = without_contacts(words.strip()).replace("`", "'")
    body = f"````text\n{words}\n````\n\nSent from the {page} page."  # as plain text, so a visitor can't tag people or add links
    return store("feedback", f"{kind} ({page})", body)
