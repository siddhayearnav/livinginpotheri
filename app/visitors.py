"""What visitors say they pay, and the site's own figures brought up to date with it.

Each entry is stored as an issue in the same private repository as the feedback, and holds only numbers.
Nobody checks entries by hand, so these rules decide what counts:

- A number far from the usual one is ignored, such as half the usual rent or one person's share typed as the whole flat.
- A figure changes only once at least 5 visitors have given it.
- It is the middle value, not the mean, so a few wrong entries can't drag it.
- Our own figure stays in the mix, and a figure can only move so far from it.
- One visit counts once for each society, and a correction replaces the first try.
"""

import json
import math
import secrets
import time
from datetime import UTC, datetime, timedelta
from statistics import median
from urllib.error import URLError

import streamlit as st

import feedback
from shared import table

ENOUGH = 5  # visitors who must give a figure before it is used
KEEP_DAYS = 365
FRESH, RETRY = 900, 60  # seconds before reading the entries again, normally and after a failure
PER_VISIT, PER_HOUR = 6, 120
TITLE = "Costs: "
WHOLE_FLAT = ["rent_flat", "deposit_flat", "electricity", "maid", "wifi", "water and gas"]  # depend on the flat's size
EACH = ["groceries", "cook", "fare", "petrol"]
RENT_LIMITS = (0.55, 1.8)  # times our own figure
OTHER_LIMITS = (1 / 3, 3)
FURTHEST = {"rent_flat": 0.25}  # how far a figure may move from ours, as a part of it
FURTHEST_OTHER = 0.5
OWN_WEIGHT = {"rent_flat": 5}  # our rent rests on at least 5 flats, our other figures on one or two people
LEVELS = ("semi", "partially", "fully")


def base() -> dict[str, dict]:
    return {row["society"]: row for row in table("calculator_start.csv").to_dict("records")}


def believable(item: str, value, society: str) -> bool:
    """Whether a number is near enough to the usual one to count."""
    usual = base()[society][item]
    low, high = RENT_LIMITS if item == "rent_flat" else OTHER_LIMITS
    number = isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value)
    return number and usual * low <= value <= usual * high


def checked(entry) -> dict | None:
    """One stored entry with only the numbers that count, or None. Stored entries are checked again in case the rules changed."""
    if not isinstance(entry, dict) or entry.get("society") not in base():
        return None
    society = entry["society"]
    same_size = entry.get("bhk") == base()[society]["bhk"]
    items = (WHOLE_FLAT if same_size else []) + EACH
    if same_size and "rent_flat" in entry and not believable("rent_flat", entry["rent_flat"], society):
        return None  # a wrong rent makes the rest of the entry doubtful too
    kept = {item: entry[item] for item in items if item in entry and believable(item, entry[item], society)}
    return {"society": society, "furnishing": entry.get("furnishing"), **kept} if kept else None


# ---- storing and reading

def save(entry: dict) -> bool:
    """Store one visitor's numbers. False means they weren't saved."""
    key = feedback.token()
    now = time.time()
    everyone = shelf()["sent"]
    everyone[:] = [sent for sent in everyone if now - sent < 3600]
    sent = st.session_state.setdefault("costs_sent", 0)
    if not key or sent >= PER_VISIT or len(everyone) >= PER_HOUR:
        return False
    visit = st.session_state.setdefault("visit", secrets.token_hex(6))  # random, so a correction replaces the first try
    body = f"```json\n{json.dumps({**entry, 'visit': visit}, indent=1)}\n```"
    try:
        if not feedback.ask_github("", key)["private"]:
            return False
        feedback.ask_github("/issues", key, {"title": f"{TITLE}{entry['society']}", "body": body})
    except (URLError, TimeoutError, ValueError, KeyError):
        return False
    st.session_state["costs_sent"] = sent + 1
    everyone.append(now)
    shelf()["next"] = 0  # read again, so the new entry counts at once
    return True


@st.cache_resource
def shelf() -> dict:
    """The entries last read, shared by every visitor."""
    return {"next": 0, "entries": [], "sent": []}


def fetch(key: str) -> list[dict]:
    """Every entry from the last year, newest first. Closing an issue takes its entry out."""
    oldest = datetime.now(UTC) - timedelta(days=KEEP_DAYS)
    found, seen = [], set()
    for page in range(1, 31):
        issues = feedback.ask_github(f"/issues?state=open&sort=created&direction=desc&per_page=100&page={page}", key)
        for issue in issues:
            made = datetime.fromisoformat(issue["created_at"].replace("Z", "+00:00"))
            if made < oldest:
                return found
            if not issue["title"].startswith(TITLE):
                continue
            try:
                raw = json.loads(issue["body"].strip().removeprefix("```json").removesuffix("```"))
                visit = (raw.pop("visit", None), raw["society"])
            except (ValueError, AttributeError, KeyError, TypeError):
                continue
            if visit in seen:
                continue
            seen.add(visit)
            if entry := checked(raw):
                found.append(entry)
        if len(issues) < 100:
            break
    return found


def entries() -> list[dict]:
    kept, key, now = shelf(), feedback.token(), time.time()
    if not key:
        return []
    if now >= kept["next"]:
        try:
            kept["entries"], kept["next"] = fetch(key), now + FRESH
        except (URLError, TimeoutError, ValueError, KeyError, TypeError):
            kept["next"] = now + RETRY  # keep what we had
    return kept["entries"]


# ---- the figures the pages use

def middle(item: str, own: float | None, given: list[float]) -> float | None:
    """The figure to show: ours until enough visitors agree on another."""
    if len(given) < ENOUGH:
        return own
    if own is None or math.isnan(own):
        return round(median(given) / 100) * 100
    value = median([own] * OWN_WEIGHT.get(item, 1) + given)
    room = FURTHEST.get(item, FURTHEST_OTHER)
    value = min(max(value, own * (1 - room)), own * (1 + room))
    step = 100 if item in ("rent_flat", "deposit_flat") else 5
    return own if value == own else round(value / step) * step


def current_starts() -> list[dict]:
    """The starting figures for each society, with what visitors pay counted in."""
    told = entries()
    rows = []
    for society, row in base().items():
        new = dict(row)
        for item in WHOLE_FLAT + EACH:
            # Petrol doesn't depend on where the flat is, so every visitor's counts everywhere.
            new[item] = middle(item, row[item], [e[item] for e in told if item in e and (e["society"] == society or item == "petrol")])
        rows.append(new)
    return rows


def current_furnishing() -> dict[tuple[str, str], dict]:
    """Rent and deposit at each furnishing level, with what visitors pay counted in."""
    told = entries()
    return {
        (row["society"], row["furnishing"]): {
            item: middle(item, row[item], [e[item] for e in told if item in e and (e["society"], e["furnishing"]) == (row["society"], row["furnishing"])])
            for item in ("rent_flat", "deposit_flat")
        }
        for row in table("furnishing_rents.csv").to_dict("records")
    }


def changed() -> bool:
    """Whether any figure on the site now comes from visitors."""
    return bool(entries()) and any(new[item] != old[item] for new, old in zip(current_starts(), base().values(), strict=True) for item in WHOLE_FLAT + EACH if old[item] == old[item])
