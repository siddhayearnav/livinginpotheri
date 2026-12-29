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


def part(kind: str, x: int, y: int, width: int, height: int, shapes: str) -> str:
    """One piece of the train as its own picture, placed on the street, so that it can move by itself."""
    svg = f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {width} {height}'>{shapes}</svg>"
    place = f"left:{(x + 500) / 26.34:.3f}%;top:{y / 3.6:.3f}%;width:{width / 26.34:.3f}%;height:{height / 3.6:.3f}%"
    return f"<img class='{kind}' style='{place}' src='data:image/svg+xml;base64,{b64encode(svg.encode()).decode()}' alt=''>"


def train() -> str:
    """Three coaches with the driver on the left, a headlight, a honk and the lines it leaves behind."""
    glass = "".join(f"<rect x='{12 + 25 * i}' y='8' width='16' height='13' fill='#33091f'/>" for i in range(7))
    front = glass.replace("<rect x='12'", "<path d='M9 21l5-13h14v13z' fill='#33091f'/><rect x='-40'") + "<circle cx='7' cy='30' r='4' fill='#fff'/>"
    stripe = "<rect y='27' width='196' height='5' fill='#b2435a'/>"
    coach = f"<rect width='196' height='40' rx='4' fill='{LIT}'/>{stripe}{glass}"
    driver = f"<path d='M14 0H192a4 4 0 0 1 4 4V36a4 4 0 0 1-4 4H5a5 5 0 0 1-5-6Q3 12 14 0z' fill='{LIT}'/><path d='M2 27H196v5H1z' fill='#b2435a'/>{front}"
    beam = (
        "<defs><linearGradient id='g' x1='1' x2='0'><stop stop-color='#fff6cf' stop-opacity='.95'/><stop offset='1' stop-color='#fff6cf' stop-opacity='0'/></linearGradient></defs>"
        "<path d='M190 26L0 0V46L190 34z' fill='url(#g)'/>"
    )
    honk = "<g fill='none' stroke='#ffe7a0' stroke-width='5' stroke-linecap='round'><path d='M58 44Q48 34 58 22'/><path d='M42 54Q24 34 42 12'/><path d='M26 64Q0 34 26 2'/></g>"
    lines = "<g stroke='#ffe7a0' stroke-width='4' stroke-linecap='round'><path d='M4 6H90M4 18H150M4 30H70'/></g>"
    y = GROUND + 14
    return (
        "<div class=train>" + part("beam", 334, y, 190, 46, beam) + part("lines", 1124, y + 2, 156, 36, lines)
        + part("coach one", 520, y, 196, 40, driver) + part("coach two", 720, y, 196, 40, coach) + part("coach three", 920, y, 196, 40, coach)
        + part("honk", 450, y - 40, 64, 68, honk) + "</div>"
    )


def drawing() -> str:
    """The street by day, the same street by night to fade in over it, and the train on top."""
    words = "Flats and hostels on either side of the campus gate, with a train passing"
    return f"<div class=view>{picture(street(LOOKS['day']), 'day', words)}{picture(street(LOOKS['night']), 'night')}{train()}</div>"


def trip(n: int) -> str:
    """The train's trip: it hops, honks with its headlight flashing, rolls back to wind up, then pulls away one coach at a time.

    It comes back with its light on, and the coaches bump together as it stops.
    """
    hop = [(0, "none"), (1.5, "scaleY(.84)"), (4, "translateY(-30%) scaleY(1.08)"), (6.5, "scaleY(.9)"), (8, "none")]
    frames = {
        f"trip{n}": "0%,16%{transform:none;animation-timing-function:ease-in-out}22%{transform:translateX(.9%);animation-timing-function:cubic-bezier(.6,0,.9,.5)}"
        "45%{transform:translateX(-80%)}45.01%,52%{transform:translateX(80%);animation-timing-function:cubic-bezier(.16,.8,.3,1)}100%{transform:none}",
        f"beam{n}": "0%,4%{opacity:0}5%,7%{opacity:1}8%,10%{opacity:.1}11%,86%{opacity:1}100%{opacity:var(--rest)}",
        f"honk{n}": "0%,4%{opacity:0;transform:scale(.4)}6%{opacity:1}9%{opacity:0;transform:scale(1.15)}10%{opacity:0;transform:scale(.4)}12%{opacity:1}17%,100%{opacity:0;transform:scale(1.3)}",
        f"lines{n}": "0%,24%{opacity:0;transform:scaleX(.2)}32%,60%{opacity:.9;transform:none}76%,100%{opacity:0;transform:scaleX(.2)}",
    }
    for i, name in enumerate(("one", "two", "three")):
        jump = "".join(f"{at + 3 * i:g}%{{transform:{move}}}" for at, move in hop)
        slack = f"translateX({6 * i}%)"  # a coach further back waits for its coupling to pull
        frames[f"{name}{n}"] = ("" if not i else "0%{transform:none}") + jump + (
            f"22%{{transform:none}}27%{{transform:{slack}}}34%{{transform:none}}46%,86%{{transform:{slack}}}{91 + i}%{{transform:translateX(-{1.6 * i:g}%)}}{95 + i}%{{transform:translateX({.6 * i:g}%)}}100%{{transform:none}}"
        )
    moves = "".join(f"@keyframes {name}{{{steps}}}" for name, steps in frames.items())
    rules = "".join(f".train .{name}{{animation:{name}{n} 5.4s both}}" for name in ("beam", "honk", "lines", "one", "two", "three"))
    return f"<style>{moves}@media(prefers-reduced-motion:no-preference){{.view .train{{animation-duration:5.4s}}{rules}}}</style>"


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
    if st.session_state.get("train", "arrive") != "arrive":
        st.html(trip(st.session_state["trips"]))
    with st.container(key="train"):
        st.button("Switch to day" if st.session_state.get("look") == "night" else "Switch to night", on_click=next_look, key="next-look")
    st.html(drawing())
with st.container(key="homenote"):
    price_note()
