"""Puts a drawing inside the page as a picture. Streamlit removes SVG written straight into the page."""

from urllib.parse import quote


def as_picture(shapes: str, view: str, more: str = "") -> str:
    """An SVG as an address. Only what must be escaped is, which keeps it shorter than base64."""
    svg = f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='{view}'{more}>{shapes}</svg>"
    return "data:image/svg+xml," + quote(svg, safe=" =/:;,.()-+*!~")


def panes(spots: list[tuple[float, float]], width: float, height: float, colour: str) -> str:
    """Many equal windows as one shape."""
    return f"<path fill='{colour}' d='" + "".join(f"M{x:g} {y:g}h{width:g}v{height:g}h-{width:g}z" for x, y in spots) + "'/>"
