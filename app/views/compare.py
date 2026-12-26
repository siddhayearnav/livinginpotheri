"""Page 1: which place is cheapest, how far it is from campus, and what living there costs."""

from html import escape

import streamlit as st

from places import SHORT
from shared import plain_table, rupees, table, windows
from srm_premium.costs import cost_from_inputs, private_hostel_cost, which_is_cheaper

TALLEST = 280  # height in pixels of the dearest building
GATE = "<div class=gate><i></i><b>Campus gate</b></div>"

starts = table("calculator_start.csv").to_dict("records")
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
    start = start or ({} if travel == "auto" else starts[0])  # petrol is the same everywhere
    return start.get("fare" if travel == "auto" else "petrol")


def far(society: str) -> str:
    return f"{away[society]:.1f} km away" if society in away else "distance not known"


def a_month(cost, people: int) -> dict[str, float]:
    """One person's costs in a month they live there. The yearly total adds the summer's rent and the deposit's lost interest."""
    each = {k: v[0] / people for k, v in cost.shared.items()} | {k: v[0] for k, v in cost.personal.items()}
    get = lambda *items: sum(each.get(item, 0) for item in items) / months  # noqa: E731
    return {
        "Rent": (each["rent"] + each.get("maintenance", 0)) / cost.rent_months, "Food and cook": get("groceries", "cook"),
        "Electricity": get("electricity"), "Travel": get("travel"), "Maid, Wi-Fi, water, gas": get("maid", "wifi", "water and gas"),
    }


def flat_options(travel: str) -> list[dict]:
    """Each complex with its usual number of flatmates, using the calculator's starting numbers."""
    options = []
    for s in starts:
        if s["n_flats"] < 5:  # the project hides any figure that rests on fewer than 5 rents
            continue
        cost = cost_from_inputs({
            "society": s["society"], "rent": s["rent_flat"], "rent_is_per_person": False, "people": s["people"], "deposit": s["deposit_flat"],
            "rent_months": int(assumed["rent_months_per_year"]), "maintenance": 0, "travel": travel, "fare": fare_for(s, travel), **year,
            **{item: s[item] for item in ("electricity", "maid", "wifi", "water and gas", "groceries", "cook")},
        })
        options.append({
            "kind": "flat", "name": SHORT[s["society"]], "detail": f"Flat, {s['people']} sharing", "far": far(s["society"]),
            "total": cost.per_person(s["people"])[0], "missing": cost.missing, "people": s["people"], "cost": cost,
            "month": a_month(cost, s["people"]),
        })
    return sorted(options, key=lambda o: o["total"])


def stanza_options(travel: str) -> list[dict]:
    options = []
    for r in table("private_hostels.csv").to_dict("records"):
        near = next((s for s in starts if s["society"] == r["society"]), None)
        cost = private_hostel_cost({
            "price": r["price_per_bed_month_inr"], "deposit": None, "electricity": None, "travel": travel, "fare": fare_for(near, travel), **year,
        })
        room = {1: "single", 2: "double", 3: "triple"}[r["beds_per_room"]]
        options.append({
            "kind": "stanza", "name": f"Stanza {room}", "detail": f"{r['residence']}, {r['locality']}", "near": near is not None, "far": far(r["society"]) if near else "",
            "month": {"Bed, meals, Wi-Fi": r["price_per_bed_month_inr"], "Travel": cost.personal.get("travel", (0,))[0] / months},
            "total": cost.per_person(1)[0], "missing": cost.missing, "people": r["beds_per_room"],
        })
    return sorted(options, key=lambda o: o["total"])


def hostel_options(group: str) -> list[dict]:
    options = []
    for r in fees[fees["student_group"] == group].to_dict("records"):
        beds = f"{r['sharing_min']}" if r["sharing_min"] == r["sharing_max"] else f"{r['sharing_min']} or {r['sharing_max']}"
        options.append({
            "kind": "hostel", "name": f"{r['hostel']}, {'AC' if r['ac'] == 'yes' else 'non-AC'}", "detail": f"{beds} sharing, {r['washroom']} washroom"
            + ("" if r["on_campus"] == "yes" else ", off campus"), "total": float(r["total_inr"]), "far": "On campus", "month": {"Room, full fee": r["hostel_fee_inr"], "Mess, full fee": r["mess_fee_inr"]}, "missing": [], "people": r["sharing_max"],
            "beds": beds, "ac": r["ac"] == "yes", "washroom": r["washroom"], "on_campus": r["on_campus"] == "yes",
        })
    return sorted(options, key=lambda o: o["total"])


def money(option: dict) -> str:
    return rupees(option["total"]) + ("+" if option["missing"] else "")


def lot(option: dict, name: str, detail: str, tallest: float) -> str:
    height = TALLEST * option["total"] / tallest
    top = "<div class=open></div>" if option["missing"] else ""
    return (
        f"<div class=lot><strong>{money(option)}</strong>{top}<div class='house {option['kind']}' style='height:{height:.0f}px'>"
        f"{windows(option['people'], height, 6)}</div><b>{escape(name)}</b><span>{escape(detail)}</span></div>"
    )


def answer(basic: dict, ac: dict, flat: dict) -> tuple[str, str]:
    """The headline and the sentence under it, worked out from the totals on show."""
    gap = rupees(abs(ac["total"] - flat["total"]))
    beside = {
        "same": "about the same as", "flat": f"{gap} less than", "other": f"{gap} more than", "unclear": "not yet clear beside",
    }[which_is_cheaper(flat["total"], flat["missing"], ac["total"], [])]
    cheaper = "still costs less" if basic["total"] < flat["total"] else "costs more"
    return f"{flat['name']} is the cheapest of the shared flats", (
        f"With {flat['people']} sharing, it comes to about {rupees(sum(flat['month'].values()))} a month each, or {money(flat)} a year, and it's {flat['far'].replace('away', 'from the campus gate')}. "
        f"That's {beside} an AC hostel room with its own washroom. A non-AC hostel room {cheaper}, at {rupees(basic['total'])}."
    )


def costs(option: dict, name: str, detail: str) -> str:
    """One place's distance and costs, as a short list."""
    rows = "".join(f"<div><dt>{k}</dt><dd>{rupees(v)}</dd></div>" for k, v in option["month"].items() if v)
    if option["missing"]:
        rows += "<div><dt>Electricity, deposit</dt><dd>not known</dd></div>"
    plus = "+" if option["missing"] else ""
    if option["kind"] != "hostel":
        rows += f"<div class=sum><dt>A month</dt><dd>{rupees(sum(option['month'].values()))}{plus}</dd></div>"
    return (
        f"<section class='{option['kind']}'><h3>{escape(name)}</h3><p>{escape(detail)}<br>{option['far']}</p>"
        f"<dl>{rows}<div class=sum><dt>A year</dt><dd>{money(option)}</dd></div></dl></section>"
    )


with st.container(key="sky"):
    with st.container(key="sunny"):
        headline = st.container()
        left, right = st.columns([1.25, 1], gap="medium")
        group = left.selectbox("Which hostel list are you on?", fees["student_group"].unique())
        way = right.segmented_control("Getting to campus from outside", ["Auto, alone", "Own vehicle", "Walk"], default="Auto, alone", required=True)
        travel = {"Auto, alone": "auto", "Own vehicle": "petrol", "Walk": "walk"}[way]

        rooms, flats, stanza = hostel_options(group), flat_options(travel), stanza_options(travel)
        on_campus = [r for r in rooms if r["on_campus"]]
        basic = next(r for r in on_campus if not r["ac"])
        ac = next(r for r in on_campus if r["ac"] and r["washroom"] == "attached")
        bed = next(r for r in stanza if r["near"])  # the residence near campus, as its travel cost is known
        title, text = answer(basic, ac, flats[0])
        headline.html(f"<h1>{title}</h1><p class=lead style='max-width:52ch'>{text}</p>")

        tallest = max(o["total"] for o in (basic, ac, bed, *flats))
        shown = [
            *((f, f["name"], f["detail"]) for f in flats),
            (bed, "Stanza Living", f"Private hostel, {bed['people']} sharing"),
            (basic, "Non-AC hostel", f"{basic['name'].split(',')[0]}, {basic['beds']} sharing"),
            (ac, "AC hostel", f"{ac['name'].split(',')[0]}, {ac['beds']} sharing"),
        ]
        lots = [lot(o, name, o["far"], tallest) for o, name, _ in shown]
        lots.insert(-2, GATE)
        st.html(f"<div class='town options' role=group aria-label='One person&#39;s cost for a year in each option'><div class=street>{''.join(lots)}</div></div>")

with st.container(key="ground"):
    st.html(
        "<p class=small>Height is what one person pays for a year, with food, bills and travel. Each lit window is one person sharing the room or flat. "
        "A dashed top and a plus sign mean some costs aren't known yet, so the real total is higher.</p>"
    )

    st.header("What living there costs")
    st.markdown("One student's share. Flats come first, cheapest at the front.")
    st.html("<div class=places>" + "".join(costs(*item) for item in shown) + "</div>")
    st.markdown(
        f"A year in a flat is 12 months of rent and {months} months of everything else, plus the interest your deposit would have earned. "
        "Hostels charge one fee for the academic year. Distances are straight lines to the main gate, so the real trip is longer."
    )
    st.page_link("views/calculator.py", label="Put in your own rent and flatmates")

    st.header("Every option, cheapest first")
    st.markdown("What one person pays for a year in each room on your hostel list, each shared flat and each Stanza Living room.")
    everything = sorted([*rooms, *flats, *stanza], key=lambda o: o["total"])
    most = everything[-1]["total"]
    st.html(
        "<div class=key><span class=hostel>Campus hostel</span><span class=stanza>Stanza Living</span><span class=flat>Shared flat</span></div>"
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

    st.header("What the money covers")
    st.html(plain_table(
        ["", "Campus hostel", "Stanza Living", "Shared flat"],
        [
            ["Food", "Mess included", "Meals included, according to Stanza", "You pay for groceries and a cook"],
            ["Electricity", "Normal use included", "Extra", "Split between flatmates"],
            ["You pay for", "One academic year", "Each month, 3 at least", "12 months of rent"],
            ["Travel", "None from rooms on campus", "Auto, own vehicle or walk", "Auto, own vehicle or walk"],
        ], set(),
    ).replace("class=plain", "class='plain four'"))

    st.header("How many flatmates it takes")
    st.markdown(f"This is how many people must share, counting you, before a flat costs no more than each hostel room. It assumes the travel choice above: {way.lower()}.")

    def needed(flat: dict, room: dict) -> str:
        people = flat["cost"].break_even(room["total"])[0]
        return "Never" if people is None else "Over 15" if people > 15 else str(people)

    st.html(plain_table(
        ["Flat", "Usual number", f"To match non-AC, {rupees(basic['total'])}", f"To match AC, {rupees(ac['total'])}"],
        [[f["name"], f["people"], needed(f, basic), needed(f, ac)] for f in flats], {1, 2, 3},
    ))
    st.markdown("\"Never\" means your own food and travel already cost more than that room.")
