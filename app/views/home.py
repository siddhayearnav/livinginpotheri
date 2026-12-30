"""The opening: what the site is for and where to start."""

import streamlit as st

from places import ABOUT, HOMES, SHORT
from shared import price_note
from street import drawing
from train import trip


def next_look() -> None:
    """Send the train off, and bring in the other look with its own train."""
    st.session_state["look"] = "day" if st.session_state.get("look") == "night" else "night"
    st.session_state["trips"] = st.session_state.get("trips", 0) + 1
    st.session_state["train"] = f"trip{st.session_state['trips']}"


with st.container(key="home"):
    st.html(
        "<h1>Flat or hostel?</h1><p class=lead>See what a year near the campus costs one student in a shared flat, a campus hostel or Stanza Living, "
        "with groceries, bills and travel counted, not just rent, and how far each place is from the gate.</p>"
    )
    with st.container(key="start"):
        st.html("<h2>Do you live near the campus already?</h2>")
        with st.container(key="new"):
            if st.button("**No, I'm still choosing** See what every flat and hostel costs, side by side.", key="home-new"):
                st.switch_page("views/compare.py")
        st.html("<p class=or>Yes, I live in&hellip;</p>")
        with st.container(key="homes"):
            for place in HOMES:
                if st.button(f"**{SHORT.get(place, place)}** {ABOUT[place]}", key=f"home-{place}"):
                    st.session_state["home"] = place
                    st.session_state.pop("mine_home", None)
                    st.switch_page("views/mine.py")
    look = st.session_state.get("look", "day")
    if st.session_state.get("train", "arrive") != "arrive":
        st.html(trip(look, st.session_state["trips"]))
    with st.container(key="train"):
        st.button("Switch to day" if look == "night" else "Switch to night", on_click=next_look, key="next-look")
    st.html(drawing(look))
with st.container(key="homenote"):
    price_note()
