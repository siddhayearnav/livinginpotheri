"""Sorts what visitors enter into numbers that can change the site's prices and numbers that can't.

The private dashboard holds a copy of this file, so it shows the same decisions. Change both together.

Prices stay the same all day. An entry waits until midnight in India, and is then checked against the others from its own day:

- A rent far from the usual one is held, and so is an entry with several costs that are far off. One odd cost is left out.
- An entry with more people than the flat can take is held.
- When more identical entries arrive in a day than people share a flat, the extra ones are held.
- When several entries in a few minutes all push a cost far the same way, they are held.
- A later entry from the same visit replaces the earlier one.

A held entry changes nothing unless the owner counts it. The owner's choice always comes first.
"""

from collections import Counter
from datetime import datetime, timedelta, timezone

INDIA = timezone(timedelta(hours=5, minutes=30))
KEEP_DAYS = 365
TITLE, BY_OWNER = "Costs: ", " (counted)"  # an entry's title, and what the owner's yes adds to it
WHOLE_FLAT = ["rent_flat", "deposit_flat", "electricity", "maid", "wifi", "water and gas"]  # depend on the flat's size
EACH = ["groceries", "cook", "fare", "petrol"]
RENT_LIMITS = (0.55, 1.8)  # times our own figure
OTHER_LIMITS = (1 / 3, 3)
PER_BEDROOM = 4  # the most people we believe
RUSH, RUSH_TIME, PUSH = 5, timedelta(minutes=10), 0.2  # entries, how close together, and how far from our figure
COUNTS, WAITS, HELD, OUT = "counts", "waits", "held", "out"


def midnight(now: datetime) -> datetime:
    """When today began in India."""
    return now.astimezone(INDIA).replace(hour=0, minute=0, second=0, microsecond=0)


def is_number(value) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool)


def believable(item: str, value, usual: dict) -> bool:
    """Whether a number is near enough to our own figure to count."""
    low, high = RENT_LIMITS if item == "rent_flat" else OTHER_LIMITS
    return is_number(value) and usual[item] * low <= value <= usual[item] * high


def rushed(group: list[dict], usual: dict) -> set[int]:
    """The places in the group of entries that arrived together and push a cost the same way."""
    found = set()
    for item in WHOLE_FLAT + EACH:
        for way in (1, -1):
            pushing = [
                (e["sent"], i) for i, e in enumerate(group)
                if item in e["kept"] and way * (e["kept"][item] / usual[item] - 1) > PUSH
            ]
            pushing.sort()
            for first in range(len(pushing) - RUSH + 1):
                if pushing[first + RUSH - 1][0] - pushing[first][0] <= RUSH_TIME:
                    found |= {i for _, i in pushing[first:first + RUSH]}
    return found


def check_day(entries: list[dict], usual: dict[str, dict]) -> None:
    """Judge one day's entries, newest first. Adds `kept`, `readable`, `verdict` and `why` to each."""
    seen, groups = set(), {}
    for e in entries:
        costs = e["costs"] if isinstance(e["costs"], dict) else {}
        home, e["kept"], e["readable"], e["verdict"] = costs.get("society"), {}, {}, HELD
        if not isinstance(home, str) or home not in usual:
            e["why"] = "can't be read"
            continue
        ours, people = usual[home], costs.get("people")
        same_size = costs.get("bhk") == ours["bhk"]
        given = [n for n in (WHOLE_FLAT if same_size else []) + EACH if n in costs]
        e["readable"] = {n: costs[n] for n in given if is_number(costs[n]) and 0 < costs[n] < 10**8}
        odd = [n for n in given if not believable(n, costs[n], ours)]
        e["kept"] = {n: costs[n] for n in given if n not in odd}
        visit = (str(costs.get("visit")), home)
        if costs.get("visit") and visit in seen:
            e["verdict"], e["why"] = OUT, "they sent a newer one"
            continue
        seen.add(visit)
        size = costs.get("bhk")
        if not given:
            e["verdict"], e["why"] = OUT, "different flat size"
        elif "rent_flat" in odd:
            e["why"] = "rent looks wrong"
        elif len(odd) > 1 or not e["kept"]:
            e["why"] = "costs look wrong"
        elif is_number(people) and is_number(size) and not 0 < people <= size * PER_BEDROOM:
            e["why"] = "too many people for the flat"
        else:
            e["verdict"], e["why"] = COUNTS, "one cost looks wrong" if odd else ""
            groups.setdefault(home, []).append(e)
    for home, group in groups.items():
        for i in rushed(group, usual[home]):
            group[i].update(verdict=HELD, why="many like it at once")
        same = Counter()
        for e in reversed(group):  # oldest first, so the first few count
            numbers = tuple(sorted(e["kept"].items()))
            same[numbers] += 1
            if same[numbers] > usual[home]["people"] and e["verdict"] == COUNTS:
                e.update(verdict=HELD, why="too many exact copies")


def check(entries: list[dict], usual: dict[str, dict], now: datetime) -> None:
    """Judge every entry, newest first. Each needs `sent`, `costs`, `open` and `by_owner`.

    Closed entries never count, but they still show what else arrived that day.
    """
    days = {}
    for e in entries:
        days.setdefault(midnight(e["sent"]), []).append(e)
    today, taken = midnight(now), set()
    for day, group in sorted(days.items(), reverse=True):
        check_day(group, usual)
        for e in group:
            visit = (str((e["costs"] or {}).get("visit")), str((e["costs"] or {}).get("society"))) if isinstance(e["costs"], dict) else None
            if day < today and visit and visit[0] != "None":
                if visit in taken and e["verdict"] == COUNTS:
                    e["verdict"], e["why"] = OUT, "they sent a newer one"
                taken.add(visit)
            if e["by_owner"] and e["readable"]:
                e["kept"] = e["readable"]
                e["verdict"], e["why"] = COUNTS, "you counted it"
            if not e["open"]:
                e["verdict"], e["why"] = OUT, "you left it out"
            elif e["sent"] < now - timedelta(days=KEEP_DAYS):
                e["verdict"], e["why"] = OUT, "over a year old"
            elif day >= today and e["verdict"] == COUNTS:
                e["verdict"] = WAITS
