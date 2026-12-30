"""What every page uses: the look, the data files and small pieces of HTML."""

import sys
from base64 import b64encode
from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:  # so `streamlit run app/app.py` finds flatorhostel
    sys.path.insert(0, str(ROOT))

from gate import small  # noqa: E402

from flatorhostel.text import rupees  # noqa: E402

NAME = "flatorhostel"  # the site's name, used in the browser tab and the footer
TITLE = f"{NAME}: what a flat or hostel near campus costs"  # the browser tab, search results and the preview of a pasted link
RESULTS = ROOT / "data" / "results"
RAW = ROOT / "data" / "raw"
SKY, LIT = "#ff8f6b", "#ffe7a0"
# The site's two looks. The train on the opening switches between them.
LOOKS = {
    "day": {
        "sky": "#ff8f6b", "ink": "#33091f", "on-ink": "#ffffff", "ground": "#4a1236", "line": "#33091f", "flat": "#4a1236",
        "hostel": "#b2435a", "stanza": "#7d3a2c", "sun": "#ffd28a", "haze": "#f0785a", "night": "0",
    },
    "night": {
        "sky": "#1f1a4d", "ink": "#fff3e6", "on-ink": "#1f1a4d", "ground": "#110d2e", "line": "#070519", "flat": "#5a45a8",
        "hostel": "#c4506a", "stanza": "#a8553c", "sun": "#f6ecc9", "haze": "#2d2668", "night": "1",
    },
}

FONTS = {  # inside the page itself, because the host serves the app from a sub-path where links to font files break
    subset: f"@font-face{{font-family:'Anek Tamil';font-weight:400 800;font-stretch:84% 100%;font-display:swap;"
    f"src:url(data:font/woff2;base64,{b64encode((ROOT / 'app' / 'static' / f'anek-tamil-{subset}.woff2').read_bytes()).decode()}) format('woff2');unicode-range:{chars}}}"
    for subset, chars in (
        ("latin", "U+20-7E, U+A0, U+B7, U+D7, U+E9, U+2013-2014, U+2018-2019, U+201C-201D, U+2022, U+2026, U+2212"),
        ("latin-ext", "U+20B9"),
        ("tamil", "U+B82-BFA, U+200C-200D"),  # only the letters in the four area names, and only the Areas page loads it
    )
}

# Two bands on every page: "sky" on top for the picture and the controls, "ground" below for the detail.
STYLE = FONTS["latin"] + FONTS["latin-ext"] + (ROOT / "app" / "style.css").read_text(encoding="utf-8")


def look() -> dict[str, str]:
    """The colours this visitor is seeing."""
    return LOOKS[st.session_state.get("look", "day")]


def windows(lit: int | None, height: float, columns: int = 10) -> str:
    """Rows of windows spread evenly over a building. With no number given, a fifth are lit, just for looks."""
    rows = max(1, -(-(lit or 0) // columns), round((height - 17) / 21))
    lit = rows * columns // 5 if lit is None else lit
    spots = sorted(range(rows * columns), key=lambda i: (i * 7919 + 31) % 1009)[:lit]
    return "<div class=win>" + "".join("<i class=lit></i>" if i in spots else "<i></i>" for i in range(rows * columns)) + "</div>"


def grow(name: str, height: float) -> str:
    """Where a building's height starts from: its last height, or the ground when the page has just opened."""
    before = st.session_state.setdefault("heights", {})
    start = before.get(name, 0)
    before[name] = height
    return f"--from:{start:.0f}px"


GATE = f"<div class='lot gate'><div class=stand><div class=arch>{small('day')}{small('night')}</div></div><div class=sign><b>Campus gate</b></div></div>"


def lot(picture: str, name: str, detail: str) -> str:
    """One plot on the street: a building above the ground line and its name below."""
    return f"<div class=lot><div class=stand>{picture}</div><div class=sign><b>{escape(name)}</b>{detail}</div></div>"


def street(lots: list[str], label: str, kind: str = "") -> str:
    return f"<div class='town {kind}' role=group aria-label=\"{escape(label)}\"><div class=street>{''.join(lots)}</div></div>"


def electricity_note() -> None:
    """The footnote for every "Electricity*" on the page."""
    st.html(
        "<p class='small foot'>*Electricity is billed every two months and depends entirely on how much the flat uses, so treat the amount here as an example. "
        "Some flats use individual meters. The amounts shown here divide the total bill equally among the students living in the flat.</p>"
    )


def price_note() -> None:
    """Say that prices move, and where each kind comes from."""
    from visitors import changed  # here because visitors.py reads its tables through this file

    flats = "advertised prices and from students who entered their own" if changed() else "advertised prices"
    st.html(
        f"<p class=note><b>Prices aren't fixed.</b> Living costs come from students, flat rents from {flats}, and hostel fees from the "
        "university's 2026-27 lists. Stanza Living's are the starting prices on its own site. <b>Flat rents usually go up as the year goes on,</b> so check the current price before you decide.</p>"
    )


@st.cache_data
def load(name: str, modified: float) -> pd.DataFrame:
    """Read one CSV. `modified` is only there so a new file replaces the remembered one."""
    path = RESULTS / name if (RESULTS / name).exists() else RAW / name
    return pd.read_csv(path)


def table(name: str) -> pd.DataFrame:
    path = RESULTS / name if (RESULTS / name).exists() else RAW / name
    if not path.exists():
        st.error(f"{name} is missing. Run `python -m flatorhostel.analyse` first.")
        st.stop()
    return load(name, path.stat().st_mtime)


def plain_table(heads: list[str], rows: list[list], numbers: set[int]) -> str:
    """A simple HTML table. `numbers` holds the columns to line up on the right."""
    def cell(tag, i, value):
        return f"<{tag}{' class=n' if i in numbers else ''}>{escape(str(value))}</{tag}>"

    head = "".join(cell("th", i, h) for i, h in enumerate(heads))
    body = "".join("<tr>" + "".join(cell("td", i, v) for i, v in enumerate(r)) + "</tr>" for r in rows)
    return f"<div style='overflow-x:auto'><table class=plain><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>"


def hostel_group(page, year_box, who_box, groups) -> str:
    """Ask for a year, then boys or girls, and return the matching hostel list. The choice carries over to other pages."""
    kept = st.session_state.setdefault("hostel_list", {"year": "1st", "who": "Boys"})
    for name in kept:
        st.session_state.setdefault(f"{page}_{name}", kept[name])  # Streamlit forgets a control when its page closes
    kept["year"] = year_box.segmented_control("Your year", ["1st", "2nd", "3rd", "4th or 5th"], required=True, key=f"{page}_year")
    kept["who"] = who_box.segmented_control("Hostels for", ["Boys", "Girls"], required=True, key=f"{page}_who")
    start = f"{kept['year'].replace('or', 'and')} year {kept['who'].lower()}"
    return next(g for g in groups if g.startswith(start))


def footer() -> None:
    st.html(
        "<p class=small style='border-top:2px solid #ff8f6b;padding:18px 0 48px;max-width:none'>"
        f"{NAME} is an independent student project, not run by the university. It compares costs and has no flats to rent out. "
        "Station positions are from OpenStreetMap.</p>"
    )


__all__ = [
    "GATE", "LIT", "NAME", "RESULTS", "ROOT", "SKY", "STYLE", "TITLE", "electricity_note", "footer", "grow", "hostel_group", "look", "lot", "plain_table", "price_note",
    "rupees", "street", "table", "windows",
]
