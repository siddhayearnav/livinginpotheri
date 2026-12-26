"""What every page uses: the look, the data files and small pieces of HTML."""

import sys
from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:  # so `streamlit run app/app.py` finds srm_premium
    sys.path.insert(0, str(ROOT))

from srm_premium.text import rupees  # noqa: E402

NAME = "flatorhostel"  # the site's name, used in the browser tab and the footer
RESULTS = ROOT / "data" / "results"
RAW = ROOT / "data" / "raw"
INK, NIGHT, SKY, LIT, FAR = "#33091f", "#4a1236", "#ff8f6b", "#ffe7a0", "#b2435a"

FONTS = "".join(
    f"@font-face{{font-family:'Anek Tamil';font-weight:100 800;font-stretch:75% 125%;font-display:swap;"
    f"src:url('/app/static/anek-tamil-{subset}.woff2') format('woff2');unicode-range:{chars}}}"
    for subset, chars in (
        ("latin", "U+0-FF, U+131, U+152-153, U+2000-200B, U+200E-206F, U+20AC, U+2212"),
        ("latin-ext", "U+100-17F, U+20B9"),
        ("tamil", "U+B82-BFA, U+200C-200D"),
    )
)

# Two bands on every page: "sky" on top for the picture and the controls, "ground" below for the detail.
STYLE = FONTS + """
[data-testid=stApp]{background:#4a1236;overflow-x:clip}
[data-testid=stHeader]{display:none}
.block-container{max-width:1200px;padding:0 24px;overflow:visible}
.block-container>[data-testid=stVerticalBlock]{gap:0}
.st-key-nav,.st-key-sky{background:#ff8f6b;box-shadow:0 0 0 100vmax #ff8f6b;clip-path:inset(0 -100vmax)}
.st-key-nav{padding:12px 0 10px;clip-path:inset(-100vmax -100vmax -2px);gap:28px}
.st-key-nav a{padding:6px 0;margin:0;min-height:44px;border-radius:0}
.st-key-nav a,.st-key-nav a:hover{background:none}
.st-key-nav a:hover{box-shadow:inset 0 -2px 0 #33091f}
.st-key-nav a p{font-size:18px;font-weight:650;color:#33091f}
.st-key-sky{padding:26px 0 0;color:#33091f}
.st-key-ground{padding:36px 0 40px;color:#fff}
.st-key-ground :is(p,li,h2,h3,label,summary,td,strong,b,ol,ul){color:inherit}
.st-key-ground a,.st-key-ground [data-testid=stPageLink] p{color:#ffe7a0}
.st-key-ground [data-testid=stPageLink] a{padding:10px 0;background:none;text-decoration:underline;text-underline-offset:4px}.st-key-ground [data-testid=stPageLink] p{font-size:18px;font-weight:700}
.block-container :is(h1,h2,h3){font-stretch:78%;font-weight:800;letter-spacing:0;padding:0;line-height:1.05}
.block-container h1{font-size:clamp(40px,6vw,74px);line-height:.98;margin:0 0 12px;max-width:18ch}.st-key-calc h1{font-size:clamp(38px,4.8vw,60px)}.block-container iframe+*{margin:0}
.block-container h2{font-size:34px;margin:40px 0 4px}.st-key-ground>:first-child h2{margin-top:0}
.block-container h3{font-size:25px;margin:26px 0 4px}
[data-testid=stMarkdownContainer] :is(p,li),.lead{max-width:66ch}
.lead{font-size:19px;line-height:1.45;margin:0 0 6px}
.small{font-size:16px;line-height:1.45;color:#ffd9c9;max-width:66ch}
.st-key-ground [data-testid=stCaptionContainer]{color:#ffd9c9;opacity:1}
.st-key-sky [data-testid=stCaptionContainer]{color:#33091f;opacity:1}
/* Controls that sit on the sky. */
.st-key-sky [data-testid=stButtonGroup] button{background:none;border-color:#33091f;color:#33091f}
.st-key-sky [data-testid=stButtonGroup] button[aria-checked=true],.st-key-sky [data-testid=stButtonGroup] button[aria-checked=true]:hover{background:#33091f;color:#fff}
.st-key-sky [data-testid=stButtonGroup]{position:relative;z-index:2} /* above the tall columns, which would block clicks */
[data-testid=stElementToolbar]{display:none}
.st-key-sky [data-testid=stButtonGroup] button[aria-checked=true] p{color:#fff}
.st-key-sky :is(input,[data-baseweb=select]){font-weight:650;font-size:17px}
.st-key-sky [data-testid=stExpander] details{border-color:#33091f}
.st-key-ground [data-testid=stExpander] details{border-color:#ff8f6b;background:#4a1236}
.st-key-ground [data-testid=stExpander] summary:hover{color:#ffe7a0}
.st-key-ground [data-testid=stExpander] :is(summary,svg){color:#fff;background:none}
/* Buildings: height is money. */
.town{overflow-x:auto;margin:-96px calc(50% - 50vw) 0;padding:0 calc(50vw - 50%);scrollbar-width:thin}
.st-key-sunny{position:relative}.st-key-sunny::after{content:"";position:absolute;z-index:-1;right:12%;top:96px;width:180px;height:180px;border-radius:50%;background:#ffd28a}
.st-key-sky{z-index:0}
.street{display:grid;grid-template-columns:repeat(2,minmax(0,1fr)) 104px repeat(2,minmax(0,1fr));gap:22px;align-items:end;height:430px}
.lot{display:flex;flex-direction:column;justify-content:flex-end;height:100%;text-align:center;line-height:1.25}
.lot>b,.gate b{font-size:19px;font-weight:700;padding-top:8px}.lot>span{font-size:15px}.lot>span:last-child{padding-bottom:14px}
.lot>strong{font-weight:800;font-stretch:80%;font-size:31px;line-height:1.15}
.house{background:#b2435a;padding:10px 10px 0;overflow:hidden}.house.near{background:#4a1236}
.win{display:grid;grid-template-columns:repeat(10,minmax(0,1fr));gap:6px 5px}.win i{height:14px;background:#ffffff1f}.win i.lit{background:#ffe7a0}
.empty{border:2px dashed #33091f;border-bottom:0;height:80px;display:grid;place-items:center;font-size:15px;padding:6px}
.gate{text-align:center;padding-bottom:58px;line-height:1.1}.gate i{display:block;width:70px;height:56px;margin:auto;border:12px solid #33091f;border-width:14px 12px 0;outline:0}.gate b{display:block;white-space:nowrap;line-height:1.3}
/* The options on the first page. */
.options{margin-top:18px}.options .street{grid-template-columns:repeat(4,minmax(0,1fr)) 96px repeat(2,minmax(0,1fr));height:420px}
.options .win{grid-template-columns:repeat(6,minmax(0,1fr));gap:7px}.house.hostel,.key .hostel::before,.bar.hostel u{background:#b2435a}.house.flat{background:#4a1236}.house.stanza{background:#7d3a2c}
.open{border:2px dashed #33091f;border-bottom:0;height:20px;flex:none}
.key{display:flex;flex-wrap:wrap;gap:6px 22px;margin:14px 0 4px}.key span::before{content:"";display:inline-block;width:14px;height:14px;margin-right:8px;vertical-align:-2px}
.key .stanza::before,.bar.stanza u{background:#ff8f6b}.key .flat::before,.bar.flat u{background:#ffe7a0}
.bar{display:grid;grid-template-columns:270px minmax(0,1fr) 104px;column-gap:18px;align-items:center;padding:7px 0;border-bottom:1px solid #ffffff2e}
.bar>b{text-align:right}.bar u{display:block;height:18px}.bar.flat .what{font-weight:750}.bar.flat .what span{font-weight:400}
.places{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:34px 36px;margin:20px 0 10px}
.places section{border-top:8px solid #b2435a;padding-top:10px}.places .flat{border-color:#ffe7a0}.places .stanza{border-color:#ff8f6b}
.places h3{margin:0}.places p{margin:4px 0 8px;color:#ffd9c9;line-height:1.35}.places dl{margin:0!important;padding:0!important}.places dl div{display:flex;justify-content:space-between;gap:10px;padding:5px 0;border-bottom:1px solid #ffffff2e}
dd{margin:0!important}.places dd{white-space:nowrap}.places .sum{font-weight:800}.places .sum:last-child{font-size:21px;border:0}
table.four th:first-child,table.four td:first-child{font-weight:700;color:#fff}
/* The calculator's two buildings. */
@media(min-width:641px){ /* the buildings stay in view while the boxes scroll, then stand on the ground */
.st-key-calc [data-testid=stColumn]:has(.st-key-buildings){align-self:stretch}
.st-key-calc [data-testid=stColumn]:has(.st-key-buildings)>[data-testid=stVerticalBlock]{height:100%;justify-content:flex-end}
.st-key-calc :has(>.st-key-buildings){position:sticky;bottom:0}}
.pairs{--full:clamp(300px,100vh - 290px,600px);display:grid;grid-template-columns:1.12fr 1fr;gap:26px;align-items:end;padding-top:20px}
.b{text-align:center}.b>strong{font-weight:800;font-stretch:80%;font-size:clamp(30px,4vw,46px);line-height:1.1;display:block}
.b>b{display:block;background:#4a1236;color:#fff;margin-inline:-13px;padding:10px 6px 14px;min-height:64px;line-height:1.25}
.floors{display:flex;flex-direction:column-reverse}
.floors>div{background:#4a1236;color:#fff;border-top:3px solid #ff8f6b;display:flex;justify-content:space-between;align-items:center;gap:8px;padding:0 14px;line-height:1.1;text-align:left;overflow:hidden}
.floors>div:last-child{border-top:0}.hostel .floors>div{background:#b2435a}.floors b{color:#ffe7a0;font-weight:700}.hostel .floors b{color:#fff}
.floors>div.gap,.hostel .floors>div.gap{background:none;color:#33091f;border:2px dashed #33091f;border-bottom:0;min-height:46px;font-size:15px;justify-content:center;text-align:center;padding:4px 8px}
.st-key-boxes{padding-bottom:34px}h1,h2{text-wrap:balance}
/* Every room, as a row of buildings on a laptop and as a list on a phone. */
.row13{display:flex;align-items:end;gap:12px;padding-top:16px}.row13>div{flex:1;min-width:0;text-align:center;font-size:14px;line-height:1.2}
.row13 strong{font-stretch:80%;font-size:19px}.row13 u{display:block;background:#b2435a;margin-top:3px}.row13 .picked u{background:#ff8f6b}.row13 .flat u{background:#ffe7a0}
.row13 span{display:block;min-height:68px;padding-top:7px;hyphens:auto}.row13 .flat{font-weight:750}
.rooms{display:none}
.room{display:grid;grid-template-columns:minmax(0,1fr) 96px;column-gap:14px;padding:8px 10px;border-bottom:1px solid #ffffff33;align-items:center;line-height:1.25}
.room b{text-align:right}.room span{font-size:15px;color:#ffd9c9}.room em{font-style:normal}.room.flat{background:#ffe7a0;color:#33091f;font-weight:800;border:0}.st-key-ground .room.flat b{color:#33091f}.room.picked em{font-weight:800}
/* Bars, ranges and tables on the ground. */
.line{display:grid;grid-template-columns:250px minmax(0,1fr);column-gap:20px;align-items:center;padding:9px 0;border-bottom:1px solid #ffffff2e}
.what{line-height:1.25}.what span{display:block;font-size:15.5px;color:#ffd9c9}
.ci{position:relative;height:30px}.ci::before{content:"";position:absolute;left:0;top:-9px;bottom:-9px;width:1px;background:#ffffff80}
.ci u{position:absolute;top:13px;height:4px;border-radius:2px;background:#d98a86}.ci s{position:absolute;top:8px;width:14px;height:14px;margin-left:-7px;border-radius:50%;background:#ffb79d;box-shadow:0 0 0 2px #4a1236}
.main .ci u,.main .ci s{background:#ffe7a0}.main{font-weight:750}.main .what span{font-weight:400}
table.plain{border-collapse:collapse;width:100%;font-size:17px;margin:8px 0}
table.plain th{text-align:left;font-weight:600;font-size:15.5px;color:#ffd9c9;border-bottom:2px solid #ff8f6b;padding:6px 14px 6px 0}
table.plain td{border-bottom:1px solid #ffffff2e;padding:9px 14px 9px 0;vertical-align:top}
table.plain .n{text-align:right;white-space:nowrap;padding-right:0}
table.plain td.n+td.n,table.plain th.n+th.n{padding-left:14px}
iframe{border-radius:4px;display:block}
@media(max-width:820px){.options .lot>strong{font-size:23px}.options .street{column-gap:12px}.places{grid-template-columns:repeat(2,minmax(0,1fr))}.lot>b{font-size:15px}.lot>span{font-size:12px}}
@media(max-width:640px){
.block-container{padding-inline:16px}
.st-key-nav{gap:8px;justify-content:space-between;flex-wrap:nowrap;padding:6px 0}
.st-key-nav a{margin:0}.st-key-nav a p{font-size:16px;white-space:nowrap}
.block-container h2{font-size:30px}
.st-key-sunny::after{width:84px;height:84px;right:6%;top:auto;bottom:330px}
.town{margin-top:22px}
/* All four areas fit side by side, so the gate steps aside. */
.gate{display:none}.street{grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;height:400px}.lot>b{font-size:min(12px,3.1vw)}.lot>[lang=ta]{display:none}.lot>span:last-child{font-size:13px}.lot>strong{font-size:23px}
.st-key-sunny:has(.options)::after{display:none}.options .street{grid-template-columns:repeat(3,minmax(0,1fr));height:auto;row-gap:22px;column-gap:12px}.options .lot{height:350px}.options .lot>b{font-size:14px}.options .lot>span{font-size:13px}
.places{grid-template-columns:minmax(0,1fr)}
.bar{grid-template-columns:minmax(0,1fr) auto;row-gap:5px}.bar .track{grid-row:2;grid-column:1/-1}.bar u{height:10px}
table.four{font-size:14px!important}table.four td,table.four th{hyphens:auto}
.house{padding:8px 6px 0}.house .win{gap:6px 2px}.empty{font-size:13px}
.pairs{--full:290px;gap:20px}.b>b{margin-inline:-10px;font-size:15px}.floors>div{padding:0 7px;gap:4px;font-size:13px}
/* On a phone the answer comes first, then the buildings, then the boxes. */
.st-key-calc [data-testid=stColumn]:first-child,.st-key-calc [data-testid=stColumn]:first-child>[data-testid=stVerticalBlock]{display:contents}
.st-key-calc [data-testid=stHorizontalBlock]:has(.st-key-answer){flex-direction:column;flex-wrap:nowrap}
:has(>.st-key-answer){order:1}.st-key-calc [data-testid=stColumn]:has(.st-key-buildings){order:2;width:100%;flex:none}:has(>.st-key-boxes){order:3;background:#ff8f6b}
.row13{display:none}.rooms{display:block}
.line{grid-template-columns:minmax(0,1fr);row-gap:6px}
table.plain{font-size:15px}table.plain th{font-size:14px;vertical-align:bottom;white-space:normal!important}table.plain td,table.plain th{padding-right:8px}
table.plain td.n+td.n,table.plain th.n+th.n{padding-left:6px}table.plain td.n:last-child{white-space:normal}
}
"""


def windows(lit: int | None, height: float, columns: int = 10) -> str:
    """A grid of windows that fills a building. With no number given, a fifth are lit, just for looks."""
    rows = max(-(-(lit or 0) // columns), int((height - 10) // 20))
    lit = rows * columns // 5 if lit is None else lit
    spots = sorted(range(rows * columns), key=lambda i: (i * 7919 + 31) % 1009)[:lit]
    return "<div class=win>" + "".join("<i class=lit></i>" if i in spots else "<i></i>" for i in range(rows * columns)) + "</div>"


@st.cache_data
def load(name: str, modified: float) -> pd.DataFrame:
    """Read one CSV. `modified` is only there so a new file replaces the remembered one."""
    path = RESULTS / name if (RESULTS / name).exists() else RAW / name
    return pd.read_csv(path)


def table(name: str) -> pd.DataFrame:
    path = RESULTS / name if (RESULTS / name).exists() else RAW / name
    if not path.exists():
        st.error(f"{name} is missing. Run the analysis first: the README has the command.")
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
        "<p class=small style='border-top:2px solid #ff8f6b;padding-top:14px;margin-bottom:48px'>"
        f"{NAME} is an independent student project, not run by the university. It compares costs and has no flats to rent out. "
        "Station positions are from OpenStreetMap.</p>"
    )


__all__ = ["FAR", "INK", "LIT", "NAME", "NIGHT", "RESULTS", "ROOT", "SKY", "STYLE", "footer", "hostel_group", "plain_table", "rupees", "table", "windows"]
