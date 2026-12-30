"""Calculator: one person's year in a shared flat, beside the campus hostels' own prices."""

from html import escape

import pandas as pd
import streamlit as st

from options import fee_rows, fees, more_than_rent
from places import SHORT
from shared import SKY, electricity_note, footer, grow, hostel_group, plain_table, price_note, rupees, table
from svg import as_picture
from flatorhostel.costs import cost_from_inputs, private_hostel_cost, which_is_cheaper
from visitors import current_furnishing, current_starts

OTHER = "Another flat"
starts = {row["society"]: row for row in current_starts()}
assumed = table("assumptions.csv").set_index("name")["value"]
furnishing_rents = current_furnishing()
LEVELS = {"Not sure": None, "Semi": "semi", "Partially": "partially", "Fully": "fully"}
private = table("private_hostels.csv").sort_values("price_per_bed_month_inr").to_dict("records")


def start(name: str):
    """The number a box opens with, or None when nobody has given one."""
    if society == OTHER:
        return None if name not in ("wifi", "water and gas", "petrol", "groceries") else float(next(iter(starts.values()))[name])
    if level and name in ("rent_flat", "deposit_flat"):
        value = furnishing_rents[society, level][name]
        return None if pd.isna(value) else float(value)
    value = starts[society][name]
    for end_ in ("flat", "place"):  # the project hides any figure that rests on fewer than 5 rents
        if name in (f"rent_{end_}", f"deposit_{end_}") and starts[society][f"n_{end_}s"] < 5:
            return None
    return None if pd.isna(value) else float(value)


def amount(label: str, name: str, step: int = 100, help: str | None = None, value="start"):
    first = start(name) if value == "start" else value
    return st.number_input(
        label, min_value=0, value=None if first is None else round(first), step=step,
        placeholder="fill this in", key=f"calc-{society}-{basis}-{level + '-' if level else ''}{name}", help=help,
    )


def bed_name(r: dict) -> str:
    beds = {1: "a single room", 2: "a double room", 3: "a triple room"}.get(r["beds_per_room"], f"{r['beds_per_room']} sharing")
    return f"{r['residence']}, {beds}"


def room_name(r: dict) -> str:
    sharing = f"{r['sharing_min']}" if r["sharing_min"] == r["sharing_max"] else f"{r['sharing_min']} or {r['sharing_max']}"
    return f"{r['hostel']}, {'AC' if r['ac'] == 'yes' else 'non-AC'}, {sharing} sharing"


sky = st.container(key="sky")
ground = st.container(key="ground")
with sky.container(key="calc"):
    answer = st.container(key="answer")
    left_side, right_side = st.columns([1, 1.05], gap="large", vertical_alignment="bottom")
inputs = left_side.container(key="boxes")
buildings = right_side.container(key="buildings")

with inputs:
    society = st.segmented_control("Where is the flat?", ["Abode Valley", "Estancia", "DCC Aishwarya", OTHER], default="Abode Valley", required=True, format_func=lambda s: SHORT.get(s, "Other"), key="calc-society")
    against = st.segmented_control("Compare it with", ["A campus hostel", "Stanza Living"], default="A campus hostel", required=True, key="calc-against")
    stanza = against == "Stanza Living"
    group = hostel_group("calculator", st, st, fees["student_group"].unique())
    rooms = fee_rows(group)
    ac_first = next((i for i, r in enumerate(rooms) if r["ac"] == "yes" and r["washroom"] == "attached"), 0)
    if stanza:
        bed = private[st.selectbox("Stanza Living room", range(len(private)), format_func=lambda i: bed_name(private[i]), index=next((i for i, r in enumerate(private) if r["society"] == "Abode Valley"), 0), key="calc-bed")]
    room = None if stanza else rooms[st.selectbox("Hostel room", range(len(rooms)), index=ac_first, format_func=lambda i: room_name(rooms[i]), key=f"calc-room-{group}")]

    basis = st.segmented_control("The rent I know is for", ["the whole flat", "just my place"], default="the whole flat", required=True, key="calc-basis")
    mine = basis == "just my place"
    end = "place" if mine else "flat"
    level = None
    if not mine and any(society == known for known, _ in furnishing_rents):
        level = LEVELS[st.segmented_control("How furnished is it?", list(LEVELS), default="Not sure", required=True, key=f"calc-{society}-furnishing")]
        st.caption("Semi is just an AC. Partially adds a fridge, bed frames and some other furniture. Fully has everything.")
    left, right = st.columns(2)
    with left:
        rent = amount("Rent a month" if not mine else "My rent a month", f"rent_{end}", 500)
    with right:
        people = st.number_input(
            "People, counting you", 1, 15, None if start("people") is None else int(start("people")), key=f"calc-{society}-people", placeholder="fill this in"
        )
    if society != OTHER and start(f"rent_{end}") is not None:
        st.caption(f"{rupees(start(f'rent_{end}'))} is the middle rent we found for {'one place' if mine else f'a whole flat, {level} furnished' if level else 'a whole flat'}. Change it to yours.")
    elif level:
        st.caption(f"We don't have enough rents for an {SHORT[society]} flat that's {level} furnished yet. Put in the rent you were told.")
    travel_name = st.segmented_control("Getting to campus", ["Auto, alone", "Own vehicle", "Walk"], default="Auto, alone", required=True, key="calc-way")
    travel = {"Auto, alone": "auto", "Own vehicle": "petrol", "Walk": "walk"}[travel_name]
    left, right = st.columns(2)
    days = 0
    with left:
        if travel == "auto":
            fare = amount("Auto fare, one way", "fare", 10)
        elif travel == "petrol":
            fare = amount("Petrol a month", "petrol", 100, "About ₹350 to ₹400 a week. Buying, insuring and servicing the vehicle are left out.")
        else:
            fare = 0
    with right:
        if travel == "auto":
            days = st.number_input("Days on campus a month", 0, 31, int(assumed["campus_days_per_month"]), key="calc-days")

    with st.expander("Food, help and bills"):
        left, right = st.columns(2)
        with left:
            groceries = amount("Groceries, my share", "groceries")
            maid = amount("Maid, whole flat", "maid")
            wifi = amount("Wi-Fi, whole flat", "wifi")
        with right:
            cook = amount("Cook, my share", "cook")
            two_months = start("electricity")
            bill = amount("Electricity bill for 2 months, whole flat", "electricity", 500, "The bill comes every two months and depends on how much you use.", two_months and two_months * 2)
            electricity = None if bill is None else bill / 2
            water = amount("Water and gas, whole flat", "water and gas", 50)
        if society == "DCC Aishwarya":
            st.caption("Aishwarya's electricity is approximate: about ₹4,000 for two months in one flat of 4.")
        st.caption("All are for one month, except the electricity bill, which comes every two months. The one here is an example, so put in yours. Eating out and deliveries are left out.")
    with st.expander("Deposit, brokerage, maintenance and months"):
        left, right = st.columns(2)
        with left:
            deposit = amount("Deposit" if not mine else "My deposit", f"deposit_{end}", 5000)
            maintenance = amount("Maintenance a month, whole flat", "maintenance", 100, value=0)
            rate = st.number_input("Bank interest rate, %", 0.0, 15.0, float(assumed["deposit_interest_rate"]), 0.25, key="calc-rate")
        with right:
            brokerage = st.number_input(
                "My brokerage, paid once" if mine else "Brokerage, whole flat, paid once", 0, None, None, 500, placeholder="optional",
                key=f"calc-{society}-{basis}-brokerage", help="Leave it empty if you didn't pay any.",
            )
            rent_months = st.number_input("Months of rent you pay", 1, 12, int(assumed["rent_months_per_year"]), key="calc-rent-months")
            months = st.number_input("Months you live there", 1, 12, int(assumed["months_compared"]), key="calc-months", help="An estimate of the university's academic year.")
        st.caption("You get the deposit back, so only the interest it would have earned counts. Brokerage varies, so it's left out unless you add it.")
    if stanza:
        with st.expander("Stanza Living's extras", expanded=True):
            left, right = st.columns(2)
            in_abode = bed["society"] == "Abode Valley"
            with left:
                bed_power = st.number_input("Electricity a month, my share", 0, None, None, 100, placeholder="fill this in", key="calc-bed-power")
                bed_deposit = st.number_input("Stanza deposit", 0, None, None, 1000, placeholder="fill this in", key="calc-bed-deposit")
            with right:
                bed_fare = 0
                if travel == "auto":
                    bed_fare = st.number_input(
                        "Auto from Stanza, one way", 0, None, int(starts["Abode Valley"]["fare"]) if in_abode else None, 10,
                        placeholder="fill this in", key=f"calc-bed-fare-{bed['residence']}",
                    )
                elif travel == "petrol":
                    bed_fare = fare
            st.caption("Stanza's page gives no deposit and no typical electricity bill, so these start blank.")

with answer:
    ready = rent is not None and people is not None
    if not ready:
        blanks = [name for name, value in (("the rent", rent), ("how many people share", people)) if value is None]
        st.html(f"<h1>Fill in {' and '.join(blanks)}</h1><p class=lead>We don't have that for this flat yet, so the answer starts with you.</p>")
if not ready:
    ground.empty()
    with st.container(key="end"):
        footer()
    st.stop()

if stanza:
    bed_cost = private_hostel_cost({
        "price": bed["price_per_bed_month_inr"], "deposit": bed_deposit, "interest_rate": rate, "months": months,
        "electricity": bed_power, "travel": travel, "fare": bed_fare, "campus_days": days,
    })
    hostel, hostel_missing = bed_cost.per_person(1)[0], bed_cost.missing
    hostel_month = sum(bed_cost.a_month(1, months).values())
    hostel_name, hostel_what = "Stanza", f"{bed_name(bed)}, {months} months"
else:
    hostel, hostel_missing = float(room["total_inr"]), []
    hostel_month = None  # the campus charges one fee for the year, so it isn't split into months
    hostel_name, hostel_what = room["hostel"], f"{room['hostel']}, room and mess"

with answer:
    cost = cost_from_inputs(
        {
            "society": society, "rent": rent, "rent_is_per_person": mine, "people": people, "deposit": deposit, "interest_rate": rate,
            "rent_months": rent_months, "months": months, "maintenance": maintenance, "electricity": electricity, "maid": maid,
            "wifi": wifi, "water and gas": water, "groceries": groceries, "cook": cook, "travel": travel, "fare": fare, "campus_days": days, "brokerage": brokerage,
        }
    )
    mine_total = cost.per_person(people)[0]
    mine_month = cost.a_month(people, months)
    month_total = sum(mine_month.values())
    gap = hostel - mine_total
    winner = which_is_cheaper(mine_total, cost.missing, hostel, hostel_missing)
    more = " or more" if cost.missing or hostel_missing else ""
    say = {
        "unclear": "Too early to say: some costs are blank",
        "same": "The flat and the room cost about the same",
        "flat": f"The flat is cheaper by {rupees(abs(gap))}{more}",
        "other": f"{'Stanza' if stanza else 'The hostel'} is cheaper by {rupees(abs(gap))}{more}",
    }[winner]
    needed = cost.break_even(hostel)[0]
    if mine:
        note = "Your rent is for one place, so it stays the same however many people share."
    elif needed is None:
        note = "No number of flatmates would make this flat match the room. Your own food and travel already cost more."
    elif needed > 15:
        note = "It would take more than 15 people to match the room."
    else:
        note = f"The flat matches the room with <b>{needed} {'person' if needed == 1 else 'people'}</b> or more, counting you."
    if hostel_missing and not mine and needed and needed <= 15:
        note = f"With <b>{needed} people</b> or more, counting you, the flat matches the Stanza costs we know."
    if cost.missing:
        note += f" Still blank for the flat: {', '.join(cost.missing)}. Its real cost is higher."
    if hostel_missing:
        note += f" Still blank for Stanza: {', '.join(hostel_missing)}. Its real cost is higher."
    plus = "+" if cost.missing else ""
    share_text = f"Your share is about <b>{rupees(month_total)}{plus} a month</b>, or {rupees(mine_total)}{plus} for the year{', with brokerage' if brokerage else ''}. {more_than_rent(cost)}"
    st.html(f"<h1>{say}</h1><p class=lead>{share_text} {note}</p>")

share = lambda items: sum(cost.shared.get(item, (0,))[0] for item in items) / people + sum(cost.personal.get(item, (0,))[0] for item in items)  # noqa: E731
mine_floors = {
    "Rent,<br>brokerage" if brokerage else "Rent": share(["rent", "interest lost on deposit", "maintenance", "brokerage"]), "Bills, maid": share(["electricity", "wifi", "water and gas", "maid"]),
    "Food, cook": share(["groceries", "cook"]), "Travel": share(["travel"]),
}
if stanza:
    paid = {item: value[0] for group_ in (bed_cost.shared, bed_cost.personal) for item, value in group_.items()}
    hostel_floors = {"Bed": paid["rent"], "Extras": paid.get("electricity", 0) + paid.get("interest lost on deposit", 0), "Travel": paid.get("travel", 0)}
else:
    hostel_floors = {"Mess": room["mess_fee_inr"], "Room": room["hostel_fee_inr"]}


def was(kind: str, floor: str, part: float) -> str:
    """The share of the picture this floor took before the last change, so it can move from there."""
    before = st.session_state.setdefault("heights", {})
    old = before.get(f"{kind} {floor}", part)
    before[f"{kind} {floor}"] = part
    return f"--was:{old:.4f}"


def building(name: str, total: float, month: float | None, floors: dict, missing: list, kind: str) -> str:
    """A building whose floors are costs. A dashed top floor holds whatever nobody knows yet."""
    tallest = max(mine_total, hostel)
    first = "" if f"{kind} total" in st.session_state.get("heights", {}) else " first"
    grow(f"{kind} total", total)
    rows = "".join(
        f"<div style='height:calc(var(--full)*{value / tallest:.4f});--part:{value / tallest:.4f};{was(kind, floor, value / tallest)}'><span>{floor}</span><b>{rupees(value)}</b></div>"
        for floor, value in floors.items() if value
    )
    if missing:
        rows += f"<div class=gap>Not known yet: {escape(', '.join(missing))}</div>"
    plus = "+" if missing else ""
    monthly = f"{rupees(month)}{plus} a month" if month is not None else "one fee for the year"
    return f"<div class='b {kind}'><strong>{rupees(total)}{plus}</strong><em>{monthly}</em><div class='floors{first}'>{rows}</div><b>{escape(name)}</b></div>"


def sharing_chart(shares: dict[int, float], people: int, hostel: float, rule: str) -> str:
    """One person's cost for each number of people, as a line with a dot for each, and the hostel as a dashed line across."""
    first, most = min(shares), max(shares)
    top = max(*shares.values(), hostel) * 1.04
    step = next((s for s in (25_000, 50_000, 100_000, 200_000, 500_000, 1_000_000, 2_000_000, 5_000_000) if top / s <= 6), top)
    across = lambda p: (p - first + .5) / (most - first + 1) * 100  # noqa: E731
    up = lambda value: value / top * 100  # noqa: E731
    grid = "".join(f"<s style='bottom:{up(i * step):.2f}%'><em>₹{i * step / 100000:g} lakh</em></s>" for i in range(int(top / step) + 1))
    points = " ".join(f"{across(p):.2f},{100 - up(value):.2f}" for p, value in shares.items())
    line = as_picture(f"<polyline points='{points}' fill='none' stroke='{SKY}' stroke-width='2' vector-effect='non-scaling-stroke'/>", "0 0 100 100", " preserveAspectRatio='none'")
    dots = "".join(
        f"<i class='{'you ' if p == people else ''}{'left' if across(p) > 70 else ''}' tabindex=0 style='left:{across(p):.2f}%;bottom:{up(value):.2f}%' data-say='{p} {'person' if p == 1 else 'people'}: {rupees(value)} each'>"
        + (f"<b>{rupees(value)}</b>" if p == people else "") + "</i>" for p, value in shares.items()
    )
    names = "".join(f"<span>{p}</span>" for p in range(first, most + 1))
    said = f"Cost for each person, from {rupees(shares[first])} with {first} to {rupees(shares[most])} with {most}. {rule}."
    return (
        f"<div class=sharing role=group aria-label='{escape(said)}'><div class=plot>{grid}<img src=\"{line}\" alt=''>"
        f"<u style='bottom:{up(hostel):.2f}%'><em>{escape(rule)}</em></u>{dots}</div><div class=under>{names}</div><p>People in the flat</p></div>"
    )


with buildings:
    st.html(
        "<div class=pairs>" + building("Your share of the flat", mine_total, month_total, mine_floors, cost.missing, "mine")
        + building(hostel_what, hostel, hostel_month, hostel_floors, hostel_missing, "hostel") + "</div>"
    )

with ground:
    price_note()
    st.header("Your flat beside every hostel room")
    st.markdown(f"Full fees for the 2026-27 year in lakh rupees, room and mess together, for {group[0].lower()}{group[1:]}. The bright building is your flat.")
    listed = sorted([(r["total_inr"], 1, i) for i, r in enumerate(rooms)] + [(mine_total, 0, None)], key=lambda item: item[:2])
    tallest = listed[-1][0]
    row, html = "", ""
    for total, _, i in listed:
        plus = "+" if i is None and cost.missing else ""
        if i is None:
            kind, name, extra = "flat", "Your share of the flat", ""
        else:
            r = rooms[i]
            kind, name = "picked" if r is room else "", room_name(r)
            extra = f"{r['washroom']} washroom" + ("" if r["on_campus"] == "yes" else ", off campus")
        row += (
            f"<div class='{kind}' title='{escape(name)}{', ' if extra else ''}{extra}: {rupees(total)}{plus}'><div class=up><strong>{total / 100000:.2f}{plus}</strong>"
            f"<u style='height:{196 * total / tallest:.0f}px'></u></div><span>{escape(name)}</span></div>"
        )
        html += f"<div class='room {kind}'><div><em>{escape(name)}</em> <span>{extra}</span></div><b>{rupees(total)}{plus}</b></div>"
    st.html(f"<div class=row13>{row}</div><div class=rooms>{html}</div>")

    if not mine:
        st.header("What each extra flatmate saves")
        most = min(15, max(8, people + 1, (needed or 0) + 1))
        shares = {p: cost.per_person(p)[0] for p in range(1, most + 1)}
        rule = f"{hostel_name} {rupees(hostel)}{'+' if hostel_missing else ''}"
        st.html(sharing_chart({p: value for p, value in shares.items() if value <= max(shares[2] * 1.05, hostel * 1.1) or p == people}, people, hostel, rule))
        st.caption("The bright dot is your flat. Bills are kept the same as people join, though more people do use more power.")

    st.header("What Stanza Living charges")
    st.markdown(
        f"Stanza charges per bed each month, so the last column is {months} months of it. That leaves out electricity, the deposit and travel. "
        "Wi-Fi, cleaning and laundry are included, and so are meals, according to Stanza."
    )
    st.html(plain_table(
        ["Room", "Area", "A month", f"{months} months"],
        [[bed_name(r), r["society"] if isinstance(r["society"], str) else r["locality"], rupees(r["price_per_bed_month_inr"]), rupees(r["price_per_bed_month_inr"] * months) + "+"] for r in private],
        {2, 3},
    ))
    st.markdown("These are the starting prices on Stanza's own pages on 26 December 2026, so yours may be higher. The shortest stay is 3 months.")

    st.header("Where your money goes")
    names = {"wifi": "Wi-Fi", "electricity": "Electricity*"}
    rows = [
        [names.get(item, item[0].upper() + item[1:]) + (f", split by {people}" if group_ is cost.shared else ""),
         rupees(mine_month[item]) if item in mine_month else "not monthly", rupees(value[0] / (people if group_ is cost.shared else 1))]
        for group_ in (cost.shared, cost.personal) for item, value in group_.items() if value[0]
    ]
    rows += [[names.get(item, item[0].upper() + item[1:]), "blank", "not counted"] for item in cost.missing] + [["Total", f"{rupees(month_total)}{plus}", f"{rupees(mine_total)}{plus}"]]
    st.html(plain_table(["Your share of the flat", "A month", "A year"], rows, {1, 2}))
    electricity_note()
    away = rent_months - months
    st.markdown(
        f"A month is a normal month of living there. The year has {months} of them"
        + (f", rent for {away} more {'month' if away == 1 else 'months'} while you're away," if away > 0 else "")
        + " and the interest your deposit would have earned"
        + (", plus the brokerage, paid once" if brokerage else "") + ". Campus hostels charge one fee for the year, so they have no monthly price."
    )
    st.markdown(
        "The starting numbers for bills and help come from one or two people, not a survey. Electricity varies most: one Estancia flat "
        "paid from ₹20,000 to ₹55,000 for two months, and Aishwarya's figure is approximate. The hostel fee includes normal electricity and meals, but not optional laundry."
    )
