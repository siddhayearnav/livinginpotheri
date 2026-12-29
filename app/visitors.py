"""What visitors say they pay, and the site's own figures brought up to date with it.

Each entry is stored as an issue in the same private repository as the feedback, and holds only numbers.
Prices change once a day, just after midnight in India. checker.py decides which entries count, then:

- A figure changes only once at least 15 visitors have given it.
- It is the middle value, not the mean, so a few wrong entries can't drag it.
- Our own figure stays in the mix, and a figure can only move 10% from it.

Setting `live_prices = false` in the app's secrets keeps our own figures. Entries are still stored.
"""

import json
import math
import secrets
import time
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from http.client import HTTPException
from statistics import median
from threading import Lock, Thread

import streamlit as st

import checker
import feedback
from checker import COUNTS, EACH, KEEP_DAYS, TITLE, WHOLE_FLAT, midnight
from shared import RESULTS, table

ENOUGH = 15  # visitors who must give a figure before it is used
FRESH, RETRY = 900, 60  # seconds before reading the entries again, normally and after a failure
PAGES = 60  # of 100 issues each
PER_VISIT, PER_HOUR = 6, 300  # with the feedback's own limit, under the 500 an hour that GitHub allows
FURTHEST = 0.1  # how far a figure may move from ours, as a part of it
OWN_WEIGHT = {"rent_flat": 5}  # our rent rests on at least 5 flats, our other figures on one or two people
LEVELS = ("semi", "partially", "fully")
NOTHING = []


def live() -> bool:
    """Whether visitors' entries change the prices."""
    try:
        return st.secrets.get("live_prices") is not False
    except FileNotFoundError:
        return True


def base() -> dict[str, dict]:
    return starting((RESULTS / "calculator_start.csv").stat().st_mtime)


@lru_cache(maxsize=1)
def starting(modified: float) -> dict[str, dict]:
    """The site's own figures. `modified` is only there so a new file replaces the remembered one."""
    return {row["society"]: row for row in table("calculator_start.csv").to_dict("records")}


def believable(item: str, value, society: str) -> bool:
    """Whether a number is near enough to the usual one to count."""
    return checker.believable(item, value, base()[society])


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
    everyone.append(now)  # before sending, so visitors at the same moment can't pass the limit together
    visit = st.session_state.setdefault("visit", secrets.token_hex(6))  # random, so a correction replaces the first try
    body = f"```json\n{json.dumps({**entry, 'visit': visit}, indent=1)}\n```"
    try:
        private = feedback.ask_github("", key)["private"]
        if private:
            feedback.ask_github("/issues", key, {"title": f"{TITLE}{entry['society']}", "body": body})
    except (OSError, HTTPException, ValueError, KeyError):
        private = False
    if not private:
        if now in everyone:
            everyone.remove(now)
        return False
    st.session_state["costs_sent"] = sent + 1
    return True


@st.cache_resource
def shelf() -> dict:
    """The entries last read, shared by every visitor."""
    return {"next": 0, "read": False, "entries": [], "sent": [], "reading": Lock()}


def fetch(key: str, usual: dict[str, dict], now: datetime) -> list[dict]:
    """The numbers that count today: every entry from before midnight that passed the check."""
    today, found = midnight(now), []
    for page in range(1, PAGES + 1):
        issues = feedback.ask_github(f"/issues?state=all&sort=created&direction=desc&per_page=100&page={page}", key)
        for issue in issues:
            sent = datetime.fromisoformat(issue["created_at"].replace("Z", "+00:00"))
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


def refresh(kept: dict, key: str, usual: dict[str, dict]) -> None:
    """Read the entries again. The caller holds the lock, and this gives it back."""
    now = datetime.now(UTC)
    try:
        kept["entries"] = fetch(key, usual, now)
        kept["next"] = min(now.timestamp() + FRESH, (midnight(now) + timedelta(days=1)).timestamp())  # new prices right after midnight
    except (OSError, HTTPException, ValueError, KeyError, TypeError):
        kept["next"] = now.timestamp() + RETRY  # keep what we had
    finally:
        kept["read"] = True
        kept["reading"].release()


def entries() -> list[dict]:
    kept, key = shelf(), feedback.token()
    if not key or not live():
        return NOTHING
    if not kept["read"]:  # just started: the first visitor reads, the others wait a moment for the day's prices
        if kept["reading"].acquire(timeout=8):
            if kept["read"]:
                kept["reading"].release()
            else:
                refresh(kept, key, base())
    elif time.time() >= kept["next"] and kept["reading"].acquire(blocking=False):  # nobody waits: the old figures stay up meanwhile
        Thread(target=refresh, args=(kept, key, base()), daemon=True).start()
    return kept["entries"]


# ---- the figures the pages use

def middle(item: str, own: float | None, given: list[float]) -> float | None:
    """The figure to show: ours until enough visitors agree on another."""
    if len(given) < ENOUGH:
        return own
    if own is None or math.isnan(own):
        return round(median(given) / 100) * 100
    value = median([own] * OWN_WEIGHT.get(item, 1) + given)
    value = min(max(value, own * (1 - FURTHEST)), own * (1 + FURTHEST))
    step = 100 if item in ("rent_flat", "deposit_flat") else 5
    return own if value == own else round(value / step) * step


figures = {"told": None}  # worked out once for each reading of the entries, and shared by every visitor


def worked_out() -> dict:
    global figures
    told, own = entries(), base()
    made = figures
    if made["told"] is told and made["own"] is own:
        return made
    starts = []
    for society, row in own.items():
        new = dict(row)
        for item in WHOLE_FLAT + EACH:
            # Petrol doesn't depend on where the flat is, so every visitor's counts everywhere.
            new[item] = middle(item, row[item], [e[item] for e in told if item in e and (e["society"] == society or item == "petrol")])
        starts.append(new)
    furnishing = {
        (row["society"], row["furnishing"]): {
            item: middle(item, row[item], [e[item] for e in told if item in e and (e["society"], e["furnishing"]) == (row["society"], row["furnishing"])])
            for item in ("rent_flat", "deposit_flat")
        }
        for row in table("furnishing_rents.csv").to_dict("records")
    }
    moved = any(new[item] != old[item] for new, old in zip(starts, own.values(), strict=True) for item in WHOLE_FLAT + EACH if old[item] == old[item])
    figures = {"told": told, "own": own, "starts": starts, "furnishing": furnishing, "changed": moved}
    return figures


def current_starts() -> list[dict]:
    """The starting figures for each society, with what visitors pay counted in."""
    return [dict(row) for row in worked_out()["starts"]]


def current_furnishing() -> dict[tuple[str, str], dict]:
    """Rent and deposit at each furnishing level, with what visitors pay counted in."""
    return worked_out()["furnishing"]


def changed() -> bool:
    """Whether any figure on the site now comes from visitors."""
    return worked_out()["changed"]
