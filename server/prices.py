"""What visitors say they pay, and the site's own figures brought up to date with it.

Each entry is stored as an issue in the same private repository as the feedback, and holds only numbers.
Prices change once a day, just after midnight in India. checker.py decides which entries count, then:

- A figure changes only once at least 15 visitors have given it.
- It is the middle value, not the mean, so a few wrong entries can't drag it.
- Our own figure stays in the mix, and a figure can only move 10% from it.

Setting `live_prices` to `false` in the project's environment variables keeps our own figures. Entries are still stored.
"""

import csv
import json
import math
import os
import re
from datetime import UTC, datetime, timedelta
from functools import cache
from pathlib import Path
from statistics import median
from threading import Lock

from server import checker, github
from server.checker import COUNTS, EACH, KEEP_DAYS, TITLE, WHOLE_FLAT, midnight

RESULTS = Path(__file__).resolve().parents[1] / "data" / "results"
ENOUGH = 15  # visitors who must give a figure before it is used
FRESH, RETRY = 900, 60  # seconds before reading the entries again, normally and after a failure
PAGES = 60  # of 100 issues each
FURTHEST = 0.1  # how far a figure may move from ours, as a part of it
OWN_WEIGHT = {"rent_flat": 5}  # our rent rests on at least 5 flats, our other figures on one or two people
LEVELS = ("semi", "partially", "fully")
SIZES = {"Estancia": (2, 3), "Abode Valley": (2.75,), "DCC Aishwarya": (2, 3)}
MOST_PEOPLE = 15


def live() -> bool:
    """Whether visitors' entries change the prices."""
    return os.environ.get("live_prices", "").strip().lower() != "false"


def rows(name: str, words: tuple[str, ...]) -> list[dict]:
    """A results file, with a blank as "not a number"."""
    with open(RESULTS / name, encoding="utf-8", newline="") as file:
        return [{k: v if k in words else float(v or "nan") for k, v in row.items()} for row in csv.DictReader(file)]


@cache
def base() -> dict[str, dict]:
    """The site's own figures."""
    return {row["society"]: row for row in rows("calculator_start.csv", ("society",))}


@cache
def base_furnishing() -> list[dict]:
    return rows("furnishing_rents.csv", ("society", "furnishing"))


# ---- storing

def entry(given: dict) -> dict | None:
    """The numbers to store from what a visitor sent, or None when they can't be used. Anyone can send anything, so only what the form offers gets through."""
    home, size, people, level, visit = (given.get(name) for name in ("society", "bhk", "people", "furnishing", "visit"))
    if not isinstance(home, str) or home not in SIZES or not checker.is_number(size) or size not in SIZES[home]:
        return None
    if not isinstance(people, int) or isinstance(people, bool) or not 0 < people <= MOST_PEOPLE:
        return None
    if level is not None and level not in LEVELS or not isinstance(visit, str) or not re.fullmatch(r"[0-9a-f]{12}", visit):
        return None
    usual, same_size = base()[home], size == base()[home]["bhk"]
    costs = {n: given[n] for n in WHOLE_FLAT + EACH if n in given}
    if not all(checker.is_number(v) and 0 < v < 10**8 for v in costs.values()) or "rent_flat" not in costs:
        return None
    if same_size and not checker.believable("rent_flat", costs["rent_flat"], usual):
        return None
    good = {n: v for n, v in costs.items() if not (same_size or n in EACH) or checker.believable(n, v, usual)}
    return {"society": home, "bhk": size, "people": people, "furnishing": level, **good, "visit": visit}


def save(given: dict) -> str:
    """Store one visitor's numbers. Returns "saved", "full", "failed" or "refused"."""
    kept = entry(given)
    if kept is None:
        return "refused"
    return github.store("costs", f"{TITLE}{kept['society']}", f"```json\n{json.dumps(kept, indent=1)}\n```")


# ---- reading

shelf = {"next": 0.0, "read": False, "entries": [], "lock": Lock()}  # the entries last read by this copy of the code


def fetch(key: str, usual: dict[str, dict], now: datetime) -> list[dict]:
    """The numbers that count today: every entry from before midnight that passed the check."""
    today, found = midnight(now), []
    for page in range(1, PAGES + 1):
        issues = github.ask(f"/issues?state=all&sort=created&direction=desc&per_page=100&page={page}", key)
        for issue in issues:
            sent = github.moment(issue["created_at"])
            if sent < now - timedelta(days=KEEP_DAYS):
                issues = []  # the rest are older still
                break
            if sent >= today or not issue["title"].startswith(TITLE):
                continue
            try:
                costs = json.loads((issue["body"] or "").strip().removeprefix("```json").removesuffix("```"))
            except ValueError:
                costs = None
            found.append({"sent": sent, "costs": costs, "open": issue["state"] == "open", "by_owner": issue["title"].endswith(checker.BY_OWNER)})
        if len(issues) < 100:
            break
    checker.check(found, usual, now)
    return [{"society": e["costs"]["society"], "furnishing": e["costs"].get("furnishing"), **e["kept"]} for e in found if e["verdict"] == COUNTS]


def entries(now: datetime) -> list[dict]:
    """What counts today. After a failure the last reading stands. Raises when there has never been one."""
    key = github.token()
    if not key or not live():
        shelf["next"] = now.timestamp() + FRESH
        return []
    with shelf["lock"]:
        if now.timestamp() >= shelf["next"]:
            try:
                shelf["entries"] = fetch(key, base(), now)
                shelf["next"] = min(now.timestamp() + FRESH, (midnight(now) + timedelta(days=1)).timestamp())  # new prices right after midnight
                shelf["read"] = True
            except github.FAULTS:
                if not shelf["read"]:
                    raise
                shelf["next"] = now.timestamp() + RETRY  # keep what we had
        return shelf["entries"]


# ---- the figures the pages use

def middle(item: str, own: float, given: list[float]) -> float:
    """The figure to show: ours until enough visitors agree on another."""
    if len(given) < ENOUGH:
        return own
    if math.isnan(own):
        return round(median(given) / 100) * 100
    value = median([own] * OWN_WEIGHT.get(item, 1) + given)
    value = min(max(value, own * (1 - FURTHEST)), own * (1 + FURTHEST))
    step = 100 if item in ("rent_flat", "deposit_flat") else 5
    return own if value == own else round(value / step) * step


def figures(told: list[dict]) -> dict:
    """Every figure on the site, with what visitors pay counted in."""
    starts = []
    for society, row in base().items():
        # Petrol doesn't depend on where the flat is, so every visitor's counts everywhere.
        starts.append(row | {
            item: middle(item, row[item], [e[item] for e in told if item in e and (e["society"] == society or item == "petrol")]) for item in WHOLE_FLAT + EACH
        })
    furnishing = [
        row | {
            item: middle(item, row[item], [e[item] for e in told if item in e and (e["society"], e["furnishing"]) == (row["society"], row["furnishing"])])
            for item in ("rent_flat", "deposit_flat")
        }
        for row in base_furnishing()
    ]
    moved = any(new[item] != old[item] for new, old in zip(starts, base().values(), strict=True) for item in WHOLE_FLAT + EACH if not math.isnan(old[item]))
    blank = lambda row: {k: None if isinstance(v, float) and math.isnan(v) else v for k, v in row.items()}  # noqa: E731
    return {"starts": [blank(row) for row in starts], "furnishing": [blank(row) for row in furnishing], "changed": moved, "saving": bool(github.token())}


def today() -> tuple[dict, int]:
    """The figures, and the seconds they stay right for."""
    now = datetime.now(UTC)
    told = entries(now)
    return figures(told), max(1, math.ceil(shelf["next"] - now.timestamp()))
