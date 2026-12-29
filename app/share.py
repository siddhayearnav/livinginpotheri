"""Send a comparison to someone, and open one that was sent.

A link holds the choices behind a comparison. Anyone can write a link by hand, so nothing in it is trusted:
a choice counts only if it's one the page offers, and a number only if it's whole and in range. No part of a
link is ever shown as text, and numbers that arrive in one are never saved to the site's prices.
"""

import re
from urllib.parse import quote, urlencode

import streamlit as st

SITE = "https://flatorhostel.streamlit.app"
WAYS = {"auto": "Auto, alone", "own": "Own vehicle", "walk": "Walk"}
YEARS = {"1": "1st", "2": "2nd", "3": "3rd", "4": "4th or 5th"}
WHO = {"boys": "Boys", "girls": "Girls"}


def slug(words: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", words.lower()).strip("-")


def short(choices: dict[str, str], chosen: str) -> str:
    """The word a link uses for a choice on the page."""
    return next(word for word, choice in choices.items() if choice == chosen)


def number(name: str, most: int, least: int = 1) -> int | None:
    """A whole number from the link, or None when it isn't one or is out of range."""
    raw = st.query_params.get(name, "")
    return int(raw) if re.fullmatch(r"[0-9]{1,8}", raw) and least <= int(raw) <= most else None


def choice(name: str, choices: dict):
    """What the link picked from these choices, or None."""
    return choices.get(st.query_params.get(name, ""))


def arrived() -> bool:
    """Whether this visit has just opened a link with choices in it. Each link counts once, so later changes stay."""
    link = urlencode(sorted(st.query_params.to_dict().items()))
    new = bool(link) and st.session_state.get("link") != link
    st.session_state["link"] = link or st.session_state.get("link")
    return new


def open_shared(page: str) -> None:
    """Set the choices that both comparison pages have: the hostel list and the way to campus."""
    kept = st.session_state.setdefault("hostel_list", {"year": "1st", "who": "Boys"})
    for name, picked in (("year", choice("year", YEARS)), ("who", choice("who", WHO))):
        if picked:
            kept[name] = st.session_state[f"{page}_{name}"] = picked
    if way := choice("way", WAYS):
        st.session_state[f"{page}-way"] = way


def common(way: str) -> dict[str, str]:
    """The same choices, for a new link."""
    kept = st.session_state["hostel_list"]
    return {"year": short(YEARS, kept["year"]), "who": short(WHO, kept["who"]), "way": short(WAYS, way)}


def buttons(words: str, page: str, choices: dict, note: str = "") -> None:
    """Send the comparison on WhatsApp, or copy it for anywhere else."""
    message = f"{words}\n\nSee the comparison: {SITE}/{page}?{urlencode({k: v for k, v in choices.items() if v})}"
    with st.container(key="share", horizontal=True, vertical_alignment="center"):
        st.link_button("Share on WhatsApp", f"https://wa.me/?text={quote(message)}", type="primary")
        with st.popover("Copy to share"):
            st.code(message, language=None, wrap_lines=True)
        if note:
            st.html(f"<p class=small>{note}</p>")
