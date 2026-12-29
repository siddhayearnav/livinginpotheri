"""The opening: what the site is for and where to start. The street is a picture, not data."""

from base64 import b64encode

import streamlit as st

from places import ABOUT, HOMES, SHORT
from shared import LIT, LOOKS, price_note

GROUND = 300  # where the drawing's ground line sits
# (left, width, height, kind of building): a hazy row at the back, then the street, with a gap for the campus gate
BACK = [
    (-480, 120, 190), (-330, 100, 130), (-190, 130, 215), (-20, 130, 150), (130, 90, 205), (240, 150, 120), (420, 110, 185), (560, 80, 235),
    (900, 120, 215), (1050, 170, 140), (1250, 90, 240), (1360, 140, 165), (1520, 110, 210), (1690, 130, 145), (1850, 100, 225), (1990, 130, 160),
]
FRONT = [
    (-508, 130, 116, "hostel"), (-364, 98, 214, "flat"), (-252, 128, 150, "stanza"), (-110, 96, 104, "hostel"), (0, 120, 120, "hostel"), (134, 96, 190, "flat"), (244, 150, 96, "hostel"),
    (408, 104, 226, "flat"), (526, 120, 142, "stanza"), (872, 130, 110, "hostel"), (1016, 100, 206, "flat"), (1130, 140, 134, "hostel"), (1284, 92, 244, "flat"),
    (1390, 130, 158, "stanza"), (1534, 100, 98, "hostel"), (1648, 104, 196, "flat"), (1766, 134, 126, "hostel"), (1914, 96, 222, "flat"), (2024, 120, 140, "stanza"),
]


def windows(left: int, width: int, height: int) -> str:
    """Evenly spaced windows, about one in five lit."""
    across, down = (width - 10) // 18, (height - 10) // 20
    x0, y0 = left + (width - across * 18 + 7) / 2, GROUND - height + 12
    return "".join(
        f"<rect x='{x0 + 18 * i:g}' y='{y0 + 20 * j}' width='11' height='12' fill='{LIT if (i * 7 + j * 11 + left) % 5 == 0 else '#ffffff24'}'/>"
        for i in range(across) for j in range(down)
    )


def picture(shapes: str, kind: str, words: str = "") -> str:
    svg = f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='-500 0 2634 360'>{shapes}</svg>"
    return f"<img class={kind} src='data:image/svg+xml;base64,{b64encode(svg.encode()).decode()}' alt='{words}'>"


def street(paint: dict[str, str]) -> str:
    back = "".join(f"<rect x='{x}' y='{GROUND - h}' width='{w}' height='{h}' fill='{paint['haze']}'/>" for x, w, h in BACK)
    front = "".join(f"<rect x='{x}' y='{GROUND - h}' width='{w}' height='{h}' fill='{paint[c]}'/>{windows(x, w, h)}" for x, w, h, c in FRONT)
    stars = "".join(f"<circle cx='{(i * 397) % 2600 - 480}' cy='{(i * 53) % 150 + 6}' r='{1.6 + i % 3 * .7:.1f}' fill='#fff3e6'/>" for i in range(46))
    return (
        f"{stars if paint is LOOKS['night'] else ''}<circle cx='760' cy='206' r='124' fill='{paint['sun']}'/>{back}{front}"
        f"<path d='M696 {GROUND}v-104h128v104h-20v-82h-88v82z' fill='{paint['line']}'/>"
        f"<rect x='-3000' y='{GROUND}' width='8000' height='70' fill='{paint['ground']}'/><rect x='-3000' y='{GROUND + 54}' width='8000' height='6' fill='{paint['line']}'/>"
    )


def drawing() -> str:
    """The street by day, the same street by night to fade in over it, and the train on its own so it can move."""
    coach = f"<rect width='196' height='40' rx='4' fill='{LIT}'/><rect y='27' width='196' height='5' fill='#b2435a'/>" + "".join(
        f"<rect x='{12 + 25 * i}' y='8' width='16' height='13' fill='#33091f'/>" for i in range(7)
    )
    coaches = "".join(f"<g transform='translate({520 + 200 * i},{GROUND + 14})'>{coach}</g>" for i in range(3))
    words = "Flats and hostels on either side of the campus gate, with a train passing"
    return f"<div class=view>{picture(street(LOOKS['day']), 'day', words)}{picture(street(LOOKS['night']), 'night')}{picture(coaches, 'train')}</div>"


def next_look() -> None:
    """Send the train off and bring it back in the other colours. A new name each time makes the browser play the trip again."""
    st.session_state["look"] = "day" if st.session_state.get("look") == "night" else "night"
    st.session_state["trips"] = st.session_state.get("trips", 0) + 1
    st.session_state["train"] = f"trip{st.session_state['trips']}"


with st.container(key="home"):
    st.html(
        "<h1>Flat or hostel?</h1><p class=lead>See what a year near the campus costs one student in a shared flat, a campus hostel or Stanza Living, "
        "with food, bills and travel counted, and how far each place is from the gate.</p>"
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
    st.html(
        f"<style>@keyframes trip{st.session_state.get('trips', 0)}{{0%{{transform:none;animation-timing-function:cubic-bezier(.6,0,.9,.5)}}"
        "32%{transform:translateX(-80%)}32.01%,45%{transform:translateX(80%);animation-timing-function:cubic-bezier(.16,.8,.3,1)}100%{transform:none}}</style>"
    )
    with st.container(key="train"):
        st.button("Switch to day" if st.session_state.get("look") == "night" else "Switch to night", on_click=next_look, key="next-look")
    st.html(drawing())
with st.container(key="homenote"):
    price_note()
