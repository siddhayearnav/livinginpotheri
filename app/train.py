"""The two trains on the opening page: a boxy yellow local by day and a sleek express by night. Tapping one sends it off, and the other comes in."""

from base64 import b64encode

TRACK = 314  # where the coaches' roofs sit in the street's drawing, which is 2634 by 360 and starts at -500
SECONDS = 5.4
CREAM, PLUM, RED = "#ffe7a0", "#33091f", "#b2435a"
PEARL, SHADE, GLASS, CORAL, ICE = "#f4f0ff", "#c3b8ee", "#17103f", "#ff5f7e", "#7de8ff"


def part(kind: str, x: float, y: float, width: float, height: float, shapes: str) -> str:
    """One piece of a train as its own picture, placed on the street, so that it can move by itself."""
    svg = f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {width} {height}'>{shapes}</svg>"
    place = f"left:{(x + 500) / 26.34:.3f}%;top:{y / 3.6:.3f}%;width:{width / 26.34:.3f}%;height:{height / 3.6:.3f}%"
    return f"<img class='{kind}' style='{place}' src='data:image/svg+xml;base64,{b64encode(svg.encode()).decode()}' alt=''>"


def fade(name: str, colour: str, left: float, right: float) -> str:
    return (
        f"<defs><linearGradient id='{name}'><stop stop-color='{colour}' stop-opacity='{left}'/><stop offset='1' stop-color='{colour}' stop-opacity='{right}'/></linearGradient></defs>"
    )


def local() -> str:
    """Three square coaches with doors and a frame on the roof that reaches for the wire. It honks."""
    def coach(first: bool) -> str:
        body = "M14 14H192a4 4 0 0 1 4 4V50a4 4 0 0 1-4 4H5a5 5 0 0 1-5-6Q3 26 14 14z" if first else "M4 14H192a4 4 0 0 1 4 4V50a4 4 0 0 1-4 4H4a4 4 0 0 1-4-4V18a4 4 0 0 1 4-4z"
        panes = "".join(f"<rect x='{12 + 25 * i}' y='22' width='16' height='13' fill='{PLUM}'/>" for i in range(1 if first else 0, 7) if i != 3)
        cab = f"<path d='M9 35l5-13h14v13z' fill='{PLUM}'/><circle cx='7' cy='44' r='4' fill='#fff'/>" if first else ""
        door = f"<path d='M86 20H104V54H86z' fill='#f3c766'/><path d='M95 20V54' stroke='{PLUM}' stroke-width='1.5'/><path d='M89 24h4v10h-4zM97 24h4v10h-4z' fill='{PLUM}'/>"
        roof = "".join(f"<rect x='{x}' y='9' width='26' height='6' rx='1.5' fill='#d9a94f'/>" for x in (34, 134))
        wire = "<path d='M84 14L98 6L88 1M106 14L92 6L102 1M80 1H110' fill='none' stroke='#d9a94f' stroke-width='2.4'/>" if first else ""
        return f"{wire}{roof}<path d='{body}' fill='{CREAM}'/><path d='M1 41H196v5H0z' fill='{RED}'/>{panes}{door}{cab}"

    beam = fade("g", "#fff6cf", 0, .95) + "<path d='M190 26L0 0V46L190 34z' fill='url(#g)'/>"
    honk = f"<g fill='none' stroke='{CREAM}' stroke-width='5' stroke-linecap='round'><path d='M58 44Q48 34 58 22'/><path d='M42 54Q24 34 42 12'/><path d='M26 64Q0 34 26 2'/></g>"
    lines = f"<g stroke='{CREAM}' stroke-width='4' stroke-linecap='round'><path d='M4 6H90M4 18H150M4 30H70'/></g>"
    return (
        part("beam", 334, TRACK, 190, 46, beam) + part("lines", 1124, TRACK + 2, 156, 36, lines)
        + "".join(part(f"coach {name}", 520 + 200 * i, TRACK - 14, 196, 54, coach(not i)) for i, name in enumerate(("one", "two", "three")))
        + part("honk", 450, TRACK - 40, 64, 68, honk)
    )


def express() -> str:
    """One smooth shape with a long nose at both ends, a ribbon of dark glass and a light under the floor."""
    def lights(first: float, count: int) -> str:
        return "".join(f"<rect x='{first + 21 * i:g}' y='11' width='15' height='7' rx='2' fill='{CREAM if i % 4 != 2 else ICE}'/>" for i in range(count))

    nose = (
        f"<path d='M1 37Q10 28 44 18Q92 1 140 1H240V40H5Q-1 40 1 37z' fill='{PEARL}'/><path d='M1 37Q30 33 70 33H240V40H5Q-1 40 1 37z' fill='{SHADE}'/>"
        f"<path d='M3 35Q60 25 128 24H240V28H130Q64 29 2 37z' fill='{CORAL}'/><path d='M66 18Q92 7 122 6L112 18z' fill='{GLASS}'/><path d='M126 8H240V21H118z' fill='{GLASS}'/>{lights(134, 5)}"
    )
    front = nose + f"<path d='M15 31Q26 25 40 21' stroke='{ICE}' stroke-width='3.5' stroke-linecap='round' fill='none'/>"
    tail = f"<g transform='matrix(-1 0 0 1 240 0)'>{nose}<path d='M15 31Q26 25 40 21' stroke='#ff2f4f' stroke-width='3.5' stroke-linecap='round' fill='none'/></g>"
    middle = f"<path d='M0 1H172V40H0z' fill='{PEARL}'/><path d='M0 33H172V40H0z' fill='{SHADE}'/><path d='M0 24H172V28H0z' fill='{CORAL}'/><path d='M0 8H172V21H0z' fill='{GLASS}'/>{lights(5, 8)}"
    beam = fade("g", "#d9f6ff", 0, .95) + "<path d='M260 28L0 2V48L260 35z' fill='url(#g)'/>"
    glow = f"<defs><radialGradient id='u'><stop stop-color='{ICE}' stop-opacity='.95'/><stop offset='1' stop-color='{ICE}' stop-opacity='0'/></radialGradient></defs><ellipse cx='330' cy='8' rx='330' ry='8' fill='url(#u)'/>"
    streaks = fade("s", ICE, .95, 0) + "<path d='M0 4H420V8H0zM0 17H300V20H0zM0 29H480V34H0z' fill='url(#s)'/>"
    return (
        part("glow", 487, TRACK + 34, 660, 16, glow) + part("beam", 250, TRACK, 260, 48, beam) + part("lines", 1140, TRACK + 1, 480, 38, streaks)
        + part("coach one", 490, TRACK, 240, 40, front) + part("coach two", 731, TRACK, 172, 40, middle) + part("coach three", 904, TRACK, 240, 40, tail)
    )


def trains(look: str) -> str:
    """This look's train standing at the gate, and the other one, which only shows while it leaves."""
    other = "day" if look == "night" else "night"
    kinds = {"day": local, "night": express}
    return "".join(f"<div class='train {name} {role}'>{kinds[name]()}</div>" for name, role in ((other, "going"), (look, "coming")))


def leaving(look: str) -> dict[str, str]:
    """How each train goes. The local hops, honks and pulls away one coach at a time. The express powers up, shivers and shoots off."""
    if look == "night":
        shiver = "".join(f"{at}%{{transform:translateX({'-' if at % 2 else ''}.12%)}}" for at in range(12, 21))
        return {
            "train": f"0%{{transform:none}}3%{{transform:scaleY(.95)}}7%,11%{{transform:none}}{shiver}27%{{transform:translateX(1.6%);animation-timing-function:cubic-bezier(.7,0,1,.6)}}42%{{transform:translateX(-85%)}}42.1%,100%{{transform:translateX(-85%);visibility:hidden}}",
            "glow": "0%{opacity:.35}4%{opacity:1;transform:scale(1,1.6)}7%{opacity:.3}10%{opacity:1;transform:scale(1,2)}13%{opacity:.5}20%,100%{opacity:1;transform:scale(1.06,2.6)}",
            "beam": "0%{opacity:.7}4%{opacity:.1}10%{opacity:.4;transform:scaleX(.5)}20%,100%{opacity:1;transform:scaleX(1.25)}",
            "lines": "0%,25%{opacity:0;transform:scaleX(.1)}31%,100%{opacity:1;transform:scaleX(1.6)}",
            "one": "0%,20%{transform:none}27%{transform:scaleX(.985)}34%,100%{transform:scaleX(1.05)}",
        }
    hop = ((0, "none"), (1.5, "scaleY(.84)"), (4, "translateY(-28%) scaleY(1.08)"), (6.5, "scaleY(.9)"), (8, "none"))
    frames = {
        "train": "0%,16%{transform:none;animation-timing-function:ease-in-out}22%{transform:translateX(.9%);animation-timing-function:cubic-bezier(.6,0,.9,.5)}44%{transform:translateX(-80%)}44.1%,100%{transform:translateX(-80%);visibility:hidden}",
        "beam": "0%,4%{opacity:0}5%,7%{opacity:1}8%,10%{opacity:.1}11%,100%{opacity:1}",
        "honk": "0%,4%{opacity:0;transform:scale(.4)}6%{opacity:1}9%{opacity:0;transform:scale(1.15)}10%{opacity:0;transform:scale(.4)}12%{opacity:1}17%,100%{opacity:0;transform:scale(1.3)}",
        "lines": "0%,24%{opacity:0;transform:scaleX(.2)}32%,100%{opacity:.9;transform:none}",
    }
    for i, name in enumerate(("one", "two", "three")):
        jump = "".join(f"{at + 3 * i:g}%{{transform:{move}}}" for at, move in hop)
        # a coach further back waits for its coupling to pull
        frames[name] = ("0%{transform:none}" if i else "") + jump + f"22%{{transform:none}}27%{{transform:translateX({6 * i}%)}}34%,100%{{transform:none}}"
    return frames


def arriving(look: str) -> dict[str, str]:
    """How each train comes in. The express glides past its mark and settles as its lights dim. The local's coaches bump together."""
    if look == "night":
        return {
            "train": "0%,51%{transform:translateX(85%);animation-timing-function:cubic-bezier(.1,.75,.3,1)}88%{transform:translateX(-1.1%);animation-timing-function:ease-in-out}100%{transform:none}",
            "glow": "0%,70%{opacity:1;transform:scale(1.06,2.4)}100%{opacity:.35;transform:none}",
            "beam": "0%,74%{opacity:1;transform:scaleX(1.25)}100%{opacity:.7;transform:none}",
            "lines": "0%,60%{opacity:1;transform:scaleX(1.5)}80%,100%{opacity:0;transform:scaleX(.1)}",
        }
    frames = {
        "train": "0%,51%{transform:translateX(80%);animation-timing-function:cubic-bezier(.16,.8,.3,1)}100%{transform:none}",
        "beam": "0%,86%{opacity:1}100%{opacity:0}",
        "lines": "0%,60%{opacity:.9;transform:none}76%,100%{opacity:0;transform:scaleX(.2)}",
    }
    for i, name in enumerate(("one", "two", "three")):
        frames[name] = f"0%,86%{{transform:translateX({6 * i}%)}}{91 + i}%{{transform:translateX(-{1.6 * i:g}%)}}{95 + i}%{{transform:translateX({.6 * i:g}%)}}100%{{transform:none}}"
    return frames


def trip(look: str, n: int) -> str:
    """The style that plays trip number n: one train leaves and this look's train comes in. A new name each time makes the browser play it again."""
    moves, rules = "", ""
    for role, frames in (("going", leaving("day" if look == "night" else "night")), ("coming", arriving(look))):
        for name, steps in frames.items():
            moves += f"@keyframes {role}-{name}{n}{{{steps}}}"
            rules += f".view .train.{role}{'' if name == 'train' else f' .{name}'}{{animation:{role}-{name}{n} {SECONDS}s both}}"
    return f"<style>{moves}@media(prefers-reduced-motion:no-preference){{.view .train.going{{visibility:visible}}{rules}}}</style>"
