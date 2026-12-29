"""The opening: what the site is for and where to start. The street is a picture, not data."""

from base64 import b64encode

import streamlit as st

from places import ABOUT, HOMES, SHORT
from shared import FAR, INK, LIT, NIGHT, price_note

GROUND = 300  # where the drawing's ground line sits
# (left, width, height, colour): a hazy row at the back, then the street, with a gap for the campus gate
BACK = [
    (-480, 120, 190), (-330, 100, 130), (-190, 130, 215), (-20, 130, 150), (130, 90, 205), (240, 150, 120), (420, 110, 185), (560, 80, 235),
    (900, 120, 215), (1050, 170, 140), (1250, 90, 240), (1360, 140, 165), (1520, 110, 210), (1690, 130, 145), (1850, 100, 225), (1990, 130, 160),
]
BRICK = "#7d3a2c"
FRONT = [
    (-508, 130, 116, FAR), (-364, 98, 214, NIGHT), (-252, 128, 150, BRICK), (-110, 96, 104, FAR), (0, 120, 120, FAR), (134, 96, 190, NIGHT), (244, 150, 96, FAR),
    (408, 104, 226, NIGHT), (526, 120, 142, BRICK), (872, 130, 110, FAR), (1016, 100, 206, NIGHT), (1130, 140, 134, FAR), (1284, 92, 244, NIGHT),
    (1390, 130, 158, BRICK), (1534, 100, 98, FAR), (1648, 104, 196, NIGHT), (1766, 134, 126, FAR), (1914, 96, 222, NIGHT), (2024, 120, 140, BRICK),
]


def windows(left: int, width: int, height: int) -> str:
    """Evenly spaced windows, about one in five lit."""
    across, down = (width - 10) // 18, (height - 10) // 20
    x0, y0 = left + (width - across * 18 + 7) / 2, GROUND - height + 12
    return "".join(
        f"<rect x='{x0 + 18 * i:g}' y='{y0 + 20 * j}' width='11' height='12' fill='{LIT if (i * 7 + j * 11 + left) % 5 == 0 else '#ffffff24'}'/>"
        for i in range(across) for j in range(down)
    )


def drawing() -> str:
    back = "".join(f"<rect x='{x}' y='{GROUND - h}' width='{w}' height='{h}' fill='#f0785a'/>" for x, w, h in BACK)
    front = "".join(f"<rect x='{x}' y='{GROUND - h}' width='{w}' height='{h}' fill='{c}'/>{windows(x, w, h)}" for x, w, h, c in FRONT)
    gate = f"<path d='M696 {GROUND}v-104h128v104h-20v-82h-88v82z' fill='{INK}'/>"
    coach = f"<rect width='196' height='40' rx='4' fill='{LIT}'/><rect y='27' width='196' height='5' fill='{FAR}'/>" + "".join(
        f"<rect x='{12 + 25 * i}' y='8' width='16' height='13' fill='{INK}'/>" for i in range(7)
    )
    train = "".join(f"<g transform='translate({520 + 200 * i},{GROUND + 14})'>{coach}</g>" for i in range(3))
    motion = (  # the train pulls in once, unless the visitor's device asks for less motion
        "<style>.t{animation:a 5s cubic-bezier(.16,.8,.3,1) both}@keyframes a{from{transform:translateX(1700px)}}"
        "@media(prefers-reduced-motion:reduce){.t{animation:none}}</style>"
    )
    svg = (
        f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='-500 0 2634 360'>{motion}"
        f"<circle cx='760' cy='206' r='124' fill='#ffd28a'/>{back}{front}{gate}"
        f"<rect x='-3000' y='{GROUND}' width='8000' height='70' fill='{NIGHT}'/><rect x='-3000' y='{GROUND + 54}' width='8000' height='6' fill='{INK}'/>"
        f"<g class='t'>{train}</g></svg>"
    )
    picture = b64encode(svg.encode()).decode()
    return f"<div class=view><img src='data:image/svg+xml;base64,{picture}' alt='Flats and hostels on either side of the campus gate, with a train passing'></div>"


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
    st.html(drawing())
with st.container(key="homenote"):
    price_note()
