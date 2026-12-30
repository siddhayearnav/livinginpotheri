"""Compare: which place is cheapest, how far it is from campus, and what living there costs."""

import streamlit as st

import options
import share
from options import money
from shared import hostel_group, price_note, rupees
from flatorhostel.costs import which_is_cheaper


def answer(basic: dict, ac: dict, flat: dict) -> tuple[str, str]:
    """The headline and the sentence under it, worked out from the totals on show."""
    gap = rupees(abs(ac["total"] - flat["total"]))
    beside = {
        "same": "about the same as", "flat": f"{gap} less than", "other": f"{gap} more than", "unclear": "not yet clear beside",
    }[which_is_cheaper(flat["total"], flat["missing"], ac["total"], [])]
    cheaper = "still costs less" if basic["total"] < flat["total"] else "costs more"
    return f"{flat['name']} is the cheapest of the shared flats", (
        f"With {flat['people']} sharing, it comes to about {rupees(sum(flat['month'].values()))} a month each, or {money(flat)} a year. {options.more_than_rent(flat['cost'])} It's {flat['far'].replace('away', 'from the campus gate')}. "
        f"The year costs {beside} an AC hostel room with its own washroom. A non-AC hostel room {cheaper}, at {rupees(basic['total'])}."
    )


if share.arrived():
    share.open_shared("compare")
st.session_state.setdefault("compare-way", "Auto, alone")
with st.container(key="sky"):
    headline, controls = st.columns([1.45, 1], gap="medium", vertical_alignment="bottom")
    group = hostel_group("compare", controls, controls, options.fees["student_group"].unique())
    way = controls.segmented_control("Getting to campus from outside", list(options.WAYS), required=True, key="compare-way")
    rooms, flats, stanza = options.hostel_options(group), options.flat_options(options.WAYS[way]), options.stanza_options(options.WAYS[way])
    basic, ac, bed = options.usual_picks(rooms, stanza)
    title, text = answer(basic, ac, min(flats, key=lambda f: f["total"]))
    headline.html(f"<h1>{title}</h1><p class=lead>{text}</p>")
    shown = options.places(flats, bed, basic, ac)
    options.skyline(shown)

with st.container(key="ground"):
    share.buttons(f"{title}. {text}", "compare", share.common(way))
    st.html(
        "<p class=small>Height is what one person pays for a year: rent, groceries, bills and travel. Each lit window is one person sharing the room or flat. "
        "A dashed top and a plus sign mean some costs aren't known yet, so the real total is higher.</p>"
    )
    st.html(
        "<div class=new><h3>New here?</h3><p><b>Abode, Aishwarya and Estancia</b> are private apartment complexes. Students rent a flat together and split the rent and bills. "
        "<b>Stanza Living</b> is a private hostel where you pay for one bed, with meals. <b>Campus hostels</b> belong to the university, and the fee includes the mess.</p></div>"
    )
    price_note()
    options.details(shown, rooms, flats, stanza, basic, ac, group, way, "One student's share. The flats come first, nearest to campus at the front.")
