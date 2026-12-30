"""What the two comparison pages share: each option's yearly cost, and the pictures and lists that compare them."""

from functools import lru_cache
from html import escape

import streamlit as st

from places import HOMES, SHORT
from shared import GATE, electricity_note, grow, lot, plain_table, rupees, street, table, windows
from flatorhostel.costs import cost_from_inputs, private_hostel_cost
from visitors import current_starts

TALLEST = 280  # height in pixels of the dearest building
WAYS = {"Auto, alone": "auto", "Own vehicle": "petrol", "Walk": "walk"}

assumed = table("assumptions.csv").set_index("name")["value"]
fees = table("hostel_fees.csv")
fees = fees[fees["checked_against_pdf"] == "yes"]
months, days = int(assumed["months_compared"]), int(assumed["campus_days_per_month"])
away = table("distance_groups.csv").groupby("society")["dist_campus_km"].first()  # straight line to the main gate, in km
year = {"interest_rate": assumed["deposit_interest_rate"], "months": months, "campus_days": days}


def fare_for(start: dict | None, travel: str) -> float | None:
    """One auto trip or a month's petrol. None means nobody has given the fare."""
    if travel == "walk":
        return 0
    start = start or ({} if travel == "auto" else current_starts()[0])  # petrol is the same everywhere
    return start.get("fare" if travel == "auto" else "petrol")


def far(society: str) -> str:
    return f"{away[society]:.1f} km away" if society in away else "distance not known"


def a_month(cost, people: int) -> dict[str, float]:
    """One person's costs in a month they live there, in the groups the page shows."""
    each = cost.a_month(people, months)
    get = lambda *items: sum(each.get(item, 0) for item in items)  # noqa: E731
    return {
        "Rent": get("rent", "maintenance"), "Food and cook": get("groceries", "cook"),
        "Electricity": get("electricity"), "Travel": get("travel"), "Maid, Wi-Fi, water, gas": get("maid", "wifi", "water and gas"),
    }


def more_than_rent(cost) -> str:
    """A sentence naming everything else in a flat's price, so nobody takes it for the rent alone."""
    words = {
        "groceries": ["groceries"], "cook": ["a cook"], "maid": ["a maid"], "electricity": ["electricity"], "wifi": ["Wi-Fi"],
        "water and gas": ["water", "gas"], "travel": ["travel"],
    }
    counted = [word for item, names in words.items() if (cost.shared.get(item) or cost.personal.get(item) or (0,))[0] for word in names]
    if not counted:
        return "That's the rent alone."
    return f"That's not just rent. It also includes {', '.join(counted[:-1])}{' and ' if len(counted) > 1 else ''}{counted[-1]}."


def flat_option(s: dict, travel: str, name: str, kind: str = "flat") -> dict:
    """One flat's costs for one person. `s` holds the whole flat's rent and bills, and each person's own food."""
    cost = cost_from_inputs({
        "society": s["society"], "rent": s["rent_flat"], "rent_is_per_person": False, "people": s["people"], "deposit": s["deposit_flat"],
        "rent_months": int(assumed["rent_months_per_year"]), "maintenance": 0, "travel": travel, "fare": fare_for(s, travel), **year, "brokerage": s.get("brokerage"),
        **{item: s[item] for item in ("electricity", "maid", "wifi", "water and gas", "groceries", "cook")},
    })
    return {
        "kind": kind, "name": name, "detail": f"Flat, {s['people']} sharing", "far": far(s["society"]), "society": s["society"],
        "total": cost.per_person(s["people"])[0], "missing": cost.missing, "people": s["people"], "cost": cost,
        "month": a_month(cost, s["people"]), "once": (s.get("brokerage") or 0) / s["people"],
    }


def flat_options(travel: str) -> list[dict]:
    """Each complex with its usual number of flatmates, nearest to campus first, so nothing swaps places when a cost changes."""
    options = []
    for s in current_starts():
        if s["n_flats"] < 5:  # the project hides any figure that rests on fewer than 5 rents
            continue
        options.append(flat_option(s, travel, SHORT[s["society"]]))
    return sorted(options, key=lambda o: HOMES.index(o["society"]))


def stanza_options(travel: str) -> list[dict]:
    options = []
    for r in table("private_hostels.csv").sort_values("price_per_bed_month_inr").to_dict("records"):  # in the order of the bed's price
        near = next((s for s in current_starts() if s["society"] == r["society"]), None)
        cost = private_hostel_cost({
            "price": r["price_per_bed_month_inr"], "deposit": None, "electricity": None, "travel": travel, "fare": fare_for(near, travel), **year,
        })
        room = {1: "single", 2: "double", 3: "triple"}[r["beds_per_room"]]
        options.append({
            "kind": "stanza", "name": f"Stanza {room}", "detail": f"{r['residence']}, {r['locality']}", "near": near is not None, "far": far(r["society"]) if near else "",
            "month": {"Bed, meals, Wi-Fi": r["price_per_bed_month_inr"], "Travel": cost.personal.get("travel", (0,))[0] / months},
            "total": cost.per_person(1)[0], "missing": cost.missing, "people": r["beds_per_room"],
        })
    return options


@lru_cache(maxsize=16)
def fee_rows(group: str) -> list[dict]:
    """The fee list for a year and boys or girls, cheapest first."""
    return fees[fees["student_group"] == group].sort_values("total_inr").to_dict("records")


def hostel_options(group: str) -> list[dict]:
    return list(hostel_rooms(group))


@lru_cache(maxsize=16)
def hostel_rooms(group: str) -> list[dict]:
    options = []
    for r in fees[fees["student_group"] == group].to_dict("records"):
        beds = f"{r['sharing_min']}" if r["sharing_min"] == r["sharing_max"] else f"{r['sharing_min']} or {r['sharing_max']}"
        options.append({
            "kind": "hostel", "name": f"{r['hostel']}, {'AC' if r['ac'] == 'yes' else 'non-AC'}", "detail": f"{beds} sharing, {r['washroom']} washroom"
            + ("" if r["on_campus"] == "yes" else ", off campus"), "total": float(r["total_inr"]), "far": "On campus" if r["on_campus"] == "yes" else "Off campus", "month": {"Room, full fee": r["hostel_fee_inr"], "Mess, full fee": r["mess_fee_inr"]}, "missing": [], "people": r["sharing_max"],
            "beds": beds, "ac": r["ac"] == "yes", "washroom": r["washroom"], "on_campus": r["on_campus"] == "yes",
        })
    return sorted(options, key=lambda o: o["total"])


def money(option: dict) -> str:
    return rupees(option["total"]) + ("+" if option["missing"] else "")


def building(option: dict, name: str, tallest: float) -> str:
    height = TALLEST * option["total"] / tallest
    top = "<div class=open></div>" if option["missing"] else ""
    picture = f"<strong>{money(option)}</strong>{top}<div class='house {option['kind']}' style='height:{height:.0f}px;{grow(name, height)}'>{windows(option['people'], height, 6)}</div>"
    return lot(picture, name, f"<span>{'Shared flat<br>' if option['kind'] == 'flat' else ''}{escape(option['far'])}</span>")


def costs(option: dict, name: str, detail: str) -> str:
    """One place's distance and costs, as a short list."""
    rows = "".join(f"<div><dt>{k}{'*' if k == 'Electricity' else ''}</dt><dd>{rupees(v)}</dd></div>" for k, v in option["month"].items() if v)
    if option["missing"]:
        words = {"interest lost on deposit": "deposit", "wifi": "Wi-Fi"}
        blank = ", ".join(words.get(item, item) for item in option["missing"])
        rows += f"<div><dt>{escape(blank[0].upper() + blank[1:])}</dt><dd>not known</dd></div>"
    plus = "+" if option["missing"] else ""
    if option["kind"] != "hostel" and not option.get("fee"):  # the campus charges one fee, so it has no monthly price
        rows += f"<div class=sum><dt>A month</dt><dd>{rupees(sum(option['month'].values()))}{plus}</dd></div>"
    if option.get("once"):
        rows += f"<div><dt>Brokerage, paid once</dt><dd>{rupees(option['once'])}</dd></div>"
    return (
        f"<section class='{option['kind']}'><h3>{escape(name)}</h3><p>{escape(detail)}<br>{option['far']}</p>"
        f"<dl>{rows}<div class=sum><dt>A year</dt><dd>{money(option)}</dd></div></dl></section>"
    )


def usual_picks(rooms: list[dict], stanza: list[dict]) -> tuple[dict, dict, dict]:
    """The rooms that stand for each kind: the cheapest non-AC, the cheapest AC with its own washroom, and Stanza near campus."""
    on_campus = [r for r in rooms if r["on_campus"]]
    basic = next(r for r in on_campus if not r["ac"])
    ac = next(r for r in on_campus if r["ac"] and r["washroom"] == "attached")
    return basic, ac, next(r for r in stanza if r["near"])  # its travel cost is known


def places(flats: list[dict], bed: dict, basic: dict, ac: dict) -> list[tuple]:
    """Each option with the name and detail to show, outside the gate first."""
    return [
        *((f, f["name"], f["detail"]) for f in flats),
        (bed, "Stanza Living", f"Private hostel, {bed['people']} sharing"),
        (basic, "Non-AC hostel", f"{basic['name'].split(',')[0]}, {basic['beds']} sharing"),
        (ac, "AC hostel", f"{ac['name'].split(',')[0]}, {ac['beds']} sharing"),
    ]


def skyline(shown: list[tuple]) -> None:
    outside = sum(o["far"] != "On campus" for o, _, _ in shown)
    tallest = max(o["total"] for o, _, _ in shown)
    lots = [building(o, name, tallest) for o, name, _ in shown]
    lots.insert(outside, GATE)
    st.html(street(lots, "One person's cost for a year in each option", f"options lots{len(shown)} outside{outside}" + (" inside" if outside == 4 else "")))


def place_costs(shown: list[tuple], first_line: str) -> None:
    """What each place in the picture costs, item by item."""
    st.header("What each place costs")
    st.markdown(first_line)
    st.html("<div class=places>" + "".join(costs(*item) for item in shown) + "</div>")
    electricity_note()
    st.markdown(
        f"A year in a flat is 12 months of rent and {months} months of everything else, plus the interest your deposit would have earned. "
        "Brokerage varies too much to guess, so it counts only when you add your own. "
        "Hostels charge one fee for the academic year. Distances are straight lines to the main gate, so the real trip is longer."
    )
    st.page_link("views/calculator.py", label="Change any number in the calculator")


def details(shown, rooms, flats, stanza, basic, ac, group: str, way: str, first_line: str, mine: dict | None = None, whose: str = "Where you live") -> None:
    """Everything under the picture. `mine` is where the visitor lives, when they have said."""
    place_costs(shown, first_line)

    st.header("Every option, from cheapest to dearest")
    st.markdown(f"What one person pays for a year. The campus rooms are for {group}.")
    everything = sorted([*rooms, *flats, *stanza, *([mine] if mine else [])], key=lambda o: o["total"])
    most = everything[-1]["total"]
    st.html(
        "<div class=key>" + (f"<span class=mine>{whose}</span>" if mine else "") + "<span class=hostel>Campus hostel</span><span class=stanza>Stanza Living</span><span class=flat>Shared flat</span></div>"
        + "".join(
            f"<div class='bar {o['kind']}'><div class=what>{escape(o['name'])}<span>{escape(o['detail'])}</span></div>"
            f"<div class=track><u style='width:{o['total'] / most:.1%}'></u></div><b>{money(o)}</b></div>"
            for o in everything
        )
    )
    st.markdown(
        "Stanza totals leave out electricity and the deposit. Fernley House also leaves out autos, because we have no fare from there. "
        "A total with a plus sign could move further down this list."
    )

    st.header("What's included in the price")
    st.html(plain_table(
        ["", "Campus hostel", "Stanza Living", "Shared flat"],
        [
            ["Food", "Mess included", "Meals included, according to Stanza", "You pay for groceries and a cook"],
            ["Electricity", "Normal use included", "Extra", "Billed every 2 months for what you use, split between flatmates"],
            ["You pay for", "One academic year", "Each month, 3 at least", "12 months of rent"],
            ["Travel", "None from rooms on campus", "Auto, own vehicle or walk", "Auto, own vehicle or walk"],
        ], set(),
    ).replace("class=plain", "class='plain four'"))

    st.header("How many flatmates make it worth it")
    st.markdown(f"This is how many people must share, counting you, before a flat costs no more than each hostel room. It assumes the travel choice above: {way.lower()}.")

    def needed(flat: dict, room: dict) -> str:
        people = flat["cost"].break_even(room["total"])[0]
        return "Never" if people is None else "Over 15" if people > 15 else str(people)

    st.html(plain_table(
        ["Flat", "Usual number", f"To match non-AC, {rupees(basic['total'])}", f"To match AC, {rupees(ac['total'])}"],
        [[f["name"], f["people"], needed(f, basic), needed(f, ac)] for f in ([mine] if mine and "cost" in mine else []) + flats], {1, 2, 3},
    ))
    st.markdown("\"Never\" means your own food and travel already cost more than that room.")
