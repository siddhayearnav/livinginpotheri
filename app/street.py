"""The street on the opening page: a picture, not data."""

from functools import cache

from gate import with_fences
from shared import LIT, LOOKS
from svg import as_picture, panes
from train import trains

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


def windows(left: int, width: int, height: int, lit: bool) -> list[tuple[float, float]]:
    """Where one building's windows are, the lit ones or the dark ones. About one in five is lit."""
    across, down = (width - 10) // 18, (height - 10) // 20
    x0, y0 = left + (width - across * 18 + 7) / 2, GROUND - height + 12
    return [(x0 + 18 * i, y0 + 20 * j) for i in range(across) for j in range(down) if ((i * 7 + j * 11 + left) % 5 == 0) == lit]


def picture(shapes: str, kind: str, words: str = "") -> str:
    return f'<img class={kind} src="{as_picture(shapes, "-500 0 2634 360")}" alt="{words}">'


def street(name: str) -> str:
    paint = LOOKS[name]
    back = "".join(f"<rect x='{x}' y='{GROUND - h}' width='{w}' height='{h}' fill='{paint['haze']}'/>" for x, w, h in BACK)
    front = "".join(f"<rect x='{x}' y='{GROUND - h}' width='{w}' height='{h}' fill='{paint[c]}'/>" for x, w, h, c in FRONT)
    front += "".join(panes([spot for x, w, h, _ in FRONT for spot in windows(x, w, h, lit)], 11, 12, colour) for lit, colour in ((True, LIT), (False, "#ffffff24")))
    stars = "".join(f"<circle cx='{(i * 397) % 2600 - 480}' cy='{(i * 53) % 150 + 6}' r='{1.6 + i % 3 * .7:.1f}' fill='#fff3e6'/>" for i in range(46))
    return (
        f"{stars if name == 'night' else ''}<circle cx='760' cy='206' r='124' fill='{paint['sun']}'/>{back}{front}{with_fences(name)}"
        f"<rect x='-3000' y='{GROUND}' width='8000' height='70' fill='{paint['ground']}'/><rect x='-3000' y='{GROUND + 54}' width='8000' height='6' fill='{paint['line']}'/>"
    )


@cache
def drawing(look: str) -> str:
    """The street by day, the same street by night to fade in over it, and the trains on top."""
    words = "Flats and hostels on either side of the campus gate, with a train passing"
    return f"<div class=view>{picture(street('day'), 'day', words)}{picture(street('night'), 'night')}{trains(look)}</div>"
