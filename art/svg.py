"""Turns shapes into an SVG, as a file of its own or as an address to put inside a page."""

from urllib.parse import quote


def as_file(shapes: str, view: str) -> str:
    return f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='{view}'>{shapes}</svg>"


def as_picture(shapes: str, view: str) -> str:
    """An SVG as an address. Only what must be escaped is, which keeps it shorter than base64."""
    return "data:image/svg+xml," + quote(as_file(shapes, view), safe=" =/:;,.()-+*!~")


def panes(spots: list[tuple[float, float]], width: float, height: float, colour: str) -> str:
    """Many equal windows as one shape."""
    return f"<path fill='{colour}' d='" + "".join(f"M{x:g} {y:g}h{width:g}v{height:g}h-{width:g}z" for x, y in spots) + "'/>"
