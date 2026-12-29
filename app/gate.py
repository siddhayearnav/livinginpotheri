"""The campus gate: a stone arch by day and by night, for the opening's street and the plots on Compare, My place and Areas."""

from base64 import b64encode
from math import cos, pi, sin

COLOURS = {
    "day": {"stone": "#8a2b48", "edge": "#c9566a", "shade": "#4d1030", "iron": "#33091f", "gold": "#ffe7a0", "glow": 0},
    "night": {"stone": "#4a3a94", "edge": "#7d68cf", "shade": "#221a55", "iron": "#070519", "gold": "#ffdf93", "glow": 0.55},
}
MIDDLE, SPRING = 758, 244  # the centre of the arch, and the height where it starts to curve


def box(x: float, y: float, width: float, height: float, colour: str) -> str:
    return f"<rect x='{x:g}' y='{y:g}' width='{width:g}' height='{height:g}' fill='{colour}'/>"


def shape(points: str, colour: str) -> str:
    return f"<path d='{points}' fill='{colour}'/>"


def line(points: str, colour: str, width: float) -> str:
    return f"<path d='{points}' stroke='{colour}' stroke-width='{width}' fill='none'/>"


def lamp(x: float, y: float, paint: dict) -> str:
    glow = "".join(f"<circle cx='{x}' cy='{y}' r='{r}' fill='#fff3c4' opacity='{paint['glow'] * share:.2f}'/>" for r, share in ((13.6, .45), (8, .6)))
    return f"{glow if paint['glow'] else ''}<circle cx='{x}' cy='{y}' r='4' fill='{paint['gold']}'/>"


def fence(left: float, paint: dict) -> str:
    """Spiked railings on a low wall, 60 wide."""
    spikes = "".join(shape(f"M{left + 4 + 9 * i} 252l2 -5l2 5V292h-4z", paint["iron"]) for i in range(6))
    return box(left, 258, 60, 3, paint["iron"]) + box(left, 292, 60, 8, paint["stone"]) + box(left, 292, 60, 2.5, paint["edge"]) + spikes


def tower(x: float, paint: dict) -> str:
    """One leg of the gate, with its shaded side, stone courses and foot."""
    courses = "".join(f"<rect x='{x + 6}' y='{y}' width='36' height='2' fill='{paint['shade']}' opacity='.55'/>" for y in range(206, 292, 17))
    return (
        box(x, 186, 42, 114, paint["stone"]) + shape(f"M{x + 42} 186l9 -6V300h-9z", paint["shade"]) + box(x, 186, 6, 114, paint["edge"]) + courses
        + box(x - 5, 290, 52, 10, paint["edge"]) + shape(f"M{x + 47} 290l9 -5V300h-9z", paint["shade"])
    )


def gate(look: str) -> str:
    """The arch itself, standing on 300 with its middle near 760, between 660 and 868."""
    paint = COLOURS[look]
    stone, edge, shade, iron, gold = (paint[name] for name in ("stone", "edge", "shade", "iron", "gold"))
    turns = [pi * i / 10 for i in range(1, 10)]
    joints = "".join(line(f"M{MIDDLE - cos(a) * 38:.1f} {SPRING - sin(a) * 38:.1f}L{MIDDLE - cos(a) * 51:.1f} {SPRING - sin(a) * 51:.1f}", edge, 2) for a in turns)
    wall = (
        shape("M714 176H802V300H796V244A38 38 0 0 0 720 244V300H714z", stone) + shape("M796 300V244A38 38 0 0 0 720 244H727A34 34 0 0 1 785 244V300z", shade)
        + joints + line("M707 244A51 51 0 0 1 809 244", edge, 3) + shape("M750 188H766L763 210H753z", gold)
    )
    top = (
        box(662, 174, 194, 12, edge) + shape("M856 174l9 -6v12l-9 6z", shade) + box(662, 184, 194, 3, shade)
        + shape("M700 174Q758 128 816 174z", stone) + shape("M700 174Q758 128 816 174L823 170Q765 122 708 166z", edge)
        + f"<circle cx='758' cy='163' r='7' fill='{gold}'/><circle cx='758' cy='163' r='3.5' fill='{shade}'/>"
    )
    flags = "".join(
        box(x - 12, 160, 24, 14, stone) + box(x - 15, 157, 30, 4, edge) + line(f"M{x} 157V122", iron, 3) + shape(f"M{x} 122l24 7l-24 8z", gold) + lamp(x, 232, paint)
        for x in (693, 823)
    )
    doors = "".join(
        "".join(line(f"M{hinge + way * 5.2 * i:.1f} {250 + 2 * i}V300", iron, 2.4) for i in range(4))
        + line(f"M{hinge} 262L{hinge + way * 16} 267M{hinge} 284L{hinge + way * 16} 286", iron, 2.4)
        for hinge, way in ((727, 1), (785, -1))
    )
    return tower(672, paint) + tower(802, paint) + wall + top + flags + doors


def with_fences(look: str) -> str:
    return fence(612, COLOURS[look]) + fence(850, COLOURS[look]) + gate(look)


def small(look: str) -> str:
    """The gate as a picture of its own, for a plot on a street of buildings."""
    svg = f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='660 118 212 182'>{gate(look)}</svg>"
    return f"<img class={look} src='data:image/svg+xml;base64,{b64encode(svg.encode()).decode()}' alt=''>"
