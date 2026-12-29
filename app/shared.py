"""What every page uses: the look, the data files and small pieces of HTML."""

import sys
from base64 import b64encode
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

FONTS = "".join(  # inside the page itself, because the host serves the app from a sub-path where links to font files break
    f"@font-face{{font-family:'Anek Tamil';font-weight:100 800;font-stretch:75% 125%;font-display:swap;"
    f"src:url(data:font/woff2;base64,{b64encode((ROOT / 'app' / 'static' / f'anek-tamil-{subset}.woff2').read_bytes()).decode()}) format('woff2');unicode-range:{chars}}}"
    for subset, chars in (
        ("latin", "U+0-FF, U+131, U+152-153, U+2000-200B, U+200E-206F, U+20AC, U+2212"),
        ("latin-ext", "U+100-17F, U+20B9"),
        ("tamil", "U+B82-BFA, U+200C-200D"),  # only the letters in the four area names
    )
)

# Two bands on every page: "sky" on top for the picture and the controls, "ground" below for the detail.
STYLE = FONTS + """
[data-testid=stApp]{background:#4a1236;overflow-x:clip}[data-testid=stMain]{overflow-x:hidden}
[data-testid=stHeader]{display:none}
.block-container{max-width:1200px;padding:0 24px;overflow:visible}
.block-container>[data-testid=stVerticalBlock]{gap:0}
.st-key-nav,.st-key-sky{background:#ff8f6b;box-shadow:0 0 0 100vmax #ff8f6b;clip-path:inset(0 -100vmax)}
.st-key-sky{position:relative;z-index:0;padding:30px 0 0;color:#33091f}
.st-key-ground{padding:28px 0 56px;margin-top:-2px;position:relative;z-index:1;background:#4a1236;box-shadow:0 0 0 100vmax #4a1236;clip-path:inset(0 -100vmax);color:#fff}
/* Type: one family. Headings and amounts are narrow and heavy, reading text is medium weight. */
.block-container :is(p,li,td,dd,dt,label,summary),.lot,.what{font-weight:500}
.block-container :is(strong,b){font-weight:750}
[data-testid=stMarkdownContainer] :is(p,li){line-height:1.55}
[data-testid=stMarkdownContainer] :is(p,li),.lead{max-width:66ch}
.block-container :is(h1,h2,h3){font-stretch:86%;font-weight:800;letter-spacing:.002em;padding:0;text-wrap:balance}
.block-container h1{font-size:clamp(40px,5.2vw,64px);line-height:1.02;margin:0 0 16px}
.block-container h2{font-size:clamp(31px,3.2vw,40px);line-height:1.1;margin:64px 0 8px}
.st-key-ground>:first-child h2{margin-top:10px}
.block-container h3{font-size:26px;line-height:1.15;margin:28px 0 6px}
.lead{font-size:20px;line-height:1.5;margin:0;text-wrap:pretty}
.small{font-size:16px;line-height:1.5;color:#ffd9c9;max-width:72ch;margin:0}
[data-testid=stWidgetLabel] p{font-size:16px;font-weight:700!important}
.st-key-ground :is(p,li,h2,h3,label,summary,td,strong,b,ol,ul){color:inherit}
.st-key-ground a,.st-key-ground [data-testid=stPageLink] p{color:#ffe7a0}
.st-key-ground [data-testid=stPageLink] a{padding:10px 0;background:none;text-decoration:underline;text-underline-offset:4px}.st-key-ground [data-testid=stPageLink] p{font-size:19px;font-weight:750}
.st-key-ground [data-testid=stCaptionContainer]{color:#ffd9c9;opacity:1}
.st-key-sky [data-testid=stCaptionContainer]{color:#33091f;opacity:1}
.block-container iframe{border-radius:4px;display:block}.block-container iframe+*{margin:0}
/* The menu. The site's name leads back to the opening. */
.st-key-nav{padding:14px 0 10px;clip-path:inset(-100vmax -100vmax -2px);gap:30px;align-items:center}
.st-key-nav a{padding:6px 0;margin:0;min-height:44px;border-radius:0}
.st-key-nav a,.st-key-nav a:hover{background:none}
.st-key-nav a:hover{box-shadow:inset 0 -2px 0 #33091f}
.st-key-nav a p{font-size:18px;font-weight:700;color:#33091f}
.st-key-nav>:first-child{margin-right:auto}.st-key-nav>:first-child a{box-shadow:none!important}.st-key-nav>:first-child a p{font-size:25px;font-weight:800;font-stretch:86%}
.st-key-feedback_top button{background:#ffe7a0;border:2px solid #33091f;color:#33091f;min-height:44px;padding:4px 16px}.st-key-feedback_top button:hover{background:#fff}
.st-key-feedback_top button p{font-size:17px;font-weight:750;white-space:nowrap}
.st-key-feedback_end{padding:0 0 30px}.st-key-feedback_end button{background:none;border:2px solid #ffe7a0;color:#ffe7a0;min-height:48px;padding:6px 18px}.st-key-feedback_end button:hover{background:#ffe7a01f}
.st-key-feedback_end button p{font-size:18px;font-weight:750}
[role=dialog]{background:#fff3e6!important;color:#33091f}[role=dialog] h2,[role=dialog] [data-testid=stDialogTitle],[role=dialog]>div:first-child p{font-weight:800!important;font-stretch:86%;font-size:27px!important}
[role=dialog] [data-testid=stButtonGroup] button{background:none;border-color:#33091f}[role=dialog] [data-testid=stButtonGroup] button[aria-checked=true]{background:#33091f}[role=dialog] [data-testid=stButtonGroup] button[aria-checked=true] p{color:#fff}
[role=dialog] [data-testid=stFormSubmitButton] button{background:#4a1236;border:0;min-height:48px;padding:6px 22px}[role=dialog] [data-testid=stFormSubmitButton] button p{color:#fff;font-size:17px;font-weight:750}[role=dialog] [data-testid=stAlertContainer]{background:#ffe7a0;color:#33091f}
[role=dialog] :is(p,label){font-weight:550}[role=dialog] [data-testid=stCaptionContainer]{color:#33091f;opacity:1}
/* The note about prices, on every page that shows them. */
.note{background:#ffe7a0;color:#33091f;padding:14px 18px;margin:18px 0 0;border-radius:4px;font-size:17px;line-height:1.5;font-weight:550}
.st-key-ground :is(.note,.note b){color:#33091f}.note b{font-weight:800}
/* The opening. */
.st-key-home{min-height:calc(100svh - 68px);background:#ff8f6b;box-shadow:0 0 0 100vmax #ff8f6b;clip-path:inset(0 -100vmax);color:#33091f;position:relative;z-index:0;padding-top:clamp(14px,5vh,72px);gap:22px}
.st-key-home h1{font-size:clamp(62px,11.5vw,156px);line-height:.92;margin:0 0 22px;letter-spacing:-.008em}
.st-key-home .lead{font-size:clamp(19px,1.9vw,25px);line-height:1.4;max-width:33em;font-weight:550}
.st-key-start{gap:14px}.st-key-start h2{margin:0;font-size:clamp(27px,2.6vw,34px)}
.st-key-start .or{margin:6px 0 -4px;font-size:21px;font-weight:750}
.st-key-homes{display:grid!important;grid-template-columns:repeat(5,minmax(0,1fr));gap:12px}.st-key-homes>*,.st-key-homes .stButton,.st-key-homes [data-testid=stTooltipHoverTarget]{width:auto!important;height:100%}
.st-key-start button{border:2px solid #33091f;border-radius:4px;padding:14px 16px;text-align:left;justify-content:flex-start;align-items:flex-start;background:#fff3e6;height:100%;width:100%;white-space:normal}
.st-key-start button>div,.st-key-start button span{justify-content:flex-start;text-align:left}.st-key-start button p{font-size:16px;line-height:1.35;font-weight:550;color:#33091f}
.st-key-start button strong{display:block;font-size:23px;line-height:1.15;font-weight:800;font-stretch:86%;margin-bottom:4px}
.st-key-start button:hover{background:#ffe7a0}.st-key-new button{background:#33091f;width:auto;max-width:100%;padding-right:28px}.st-key-new button p{color:#fff}.st-key-new button:hover{background:#4a1236}
/* My place: the boxes sit on a paper panel, so they read as a form. */
.st-key-mineform{background:#fff3e6;border-radius:4px;padding:22px 24px 24px;margin-top:4px}.st-key-mineform h3{margin:0;font-size:25px;display:flex;align-items:center;gap:10px}.st-key-mineform h3 i{font-style:normal;font-size:18px;width:32px;height:32px;border-radius:50%;background:#33091f;color:#fff3e6;display:grid;place-items:center;flex:none}
.st-key-mineform form h3,.st-key-mineform [data-testid=stForm] h3{margin-top:14px}.st-key-mineform [data-testid=stHtml] p{margin:0;font-size:17px;font-weight:550;line-height:1.45;max-width:66ch}.st-key-mineform [data-testid=stHtml] h3+p{margin-top:6px}
.st-key-mineform [data-testid=stForm]{padding:0}.st-key-mineform [data-testid=InputInstructions]{display:none}
.st-key-mineform .stButton button{border:2px solid #33091f;background:none;min-height:48px;padding:6px 20px}.st-key-mineform .stButton button p{font-size:17px;font-weight:750;color:#33091f}.st-key-mineform .stButton button[kind=primary]{background:#33091f}.st-key-mineform .stButton button[kind=primary] p{color:#fff}.st-key-answers{flex-wrap:wrap;gap:12px}
.st-key-mineform [data-testid=stButtonGroup] [role=radiogroup],.st-key-mineform [data-testid=stButtonGroup]>div{flex-wrap:wrap}.st-key-summary{gap:10px 24px;flex-wrap:wrap}.against{margin:14px 0 0!important}
.foot{margin:14px 0 6px}
.new{border:2px solid #ff8f6b;border-radius:4px;padding:16px 20px;margin:20px 0 0}.new h3{margin:0 0 6px!important;font-size:25px}.new p{margin:0;font-size:18px;line-height:1.5}.new b{color:#ffe7a0}
.st-key-mineform [data-testid=stFormSubmitButton] button{background:#33091f;border:0;min-height:52px;padding:6px 28px}.st-key-mineform [data-testid=stFormSubmitButton] button p{color:#fff;font-size:19px;font-weight:750}.st-key-mineform [data-testid=stFormSubmitButton] button:hover{background:#4a1236}
.st-key-mineform [data-testid=stCheckbox] p{font-size:16.5px;font-weight:550}
.st-key-minenotes [data-testid=stAlertContainer]{background:#ffe7a0;color:#33091f}.st-key-minenotes p{font-size:17px;font-weight:600}
.st-key-home>:last-child{margin-top:auto}
.view{margin:0 calc(50% - 50vw);display:flex;justify-content:center;height:clamp(130px,35vh,340px);overflow:hidden}
.view img{height:100%;width:auto;flex:none;display:block}
.st-key-homenote{padding:8px 0 30px}
/* Controls that sit on the sky. */
.st-key-sky [data-testid=stButtonGroup] button{background:none;border-color:#33091f;color:#33091f}
.st-key-sky [data-testid=stButtonGroup] button p{font-weight:600}
.st-key-sky [data-testid=stButtonGroup] button[aria-checked=true],.st-key-sky [data-testid=stButtonGroup] button[aria-checked=true]:hover{background:#33091f;color:#fff}
.st-key-sky [data-testid=stButtonGroup] button[aria-checked=true] p{color:#fff}
[data-testid=stElementToolbar]{display:none}
.st-key-sky :is(input,[data-baseweb=select]){font-weight:700;font-size:17px}
.st-key-sky [data-testid=stExpander] details{border-color:#33091f}.st-key-sky summary p{font-weight:700}
.st-key-ground [data-testid=stExpander] details{border-color:#ff8f6b;background:#4a1236}
.st-key-ground [data-testid=stExpander] summary:hover{color:#ffe7a0}
.st-key-ground [data-testid=stExpander] :is(summary,svg){color:#fff;background:none}
/* Buildings: height is money. Everything stands on one line, and the names sit under it on the ground. */
.town{--air:314px;--sign:78px;--gap:22px;margin:14px calc(50% - 50vw) 0;padding:0 calc(50vw - 50%);
background:repeating-linear-gradient(#0000 0 var(--air),#33091f 0 calc(var(--air) + 6px),#4a1236 0 calc(var(--air) + var(--sign)))}
.street{display:grid;grid-template-columns:repeat(2,minmax(0,1fr)) 118px repeat(2,minmax(0,1fr));column-gap:var(--gap)}
.options{--air:342px;--sign:104px}.options .street{grid-template-columns:repeat(4,minmax(0,1fr)) 118px repeat(2,minmax(0,1fr))}
.lot{display:grid;grid-template-rows:var(--air) var(--sign);text-align:center;min-width:0}
.stand{display:flex;flex-direction:column;justify-content:flex-end;position:relative}
.stand>strong{font-weight:800;font-stretch:84%;font-size:32px;line-height:1.2;white-space:nowrap}
.sign{color:#fff;padding-top:16px;line-height:1.25}.sign b{display:block;font-size:19px;font-weight:750}.sign span{font-size:16px;color:#ffd9c9}
.house{background:#b2435a;padding:12px 11px}.house.near,.house.flat{background:#4a1236}.house.stanza{background:#7d3a2c}
.win{display:grid;height:100%;grid-template-columns:repeat(10,minmax(0,1fr));grid-auto-rows:minmax(0,1fr);gap:7px 6px}
.options .win{grid-template-columns:repeat(6,minmax(0,1fr));gap:7px}
.house.mine{background:#ffe7a0;outline:3px solid #33091f;outline-offset:-3px}.house.mine .win i{background:#ff8f6b!important}.house.mine .win i.lit{background:#33091f!important}
.lots7 .street{grid-template-columns:repeat(5,minmax(0,1fr)) 104px repeat(2,minmax(0,1fr))}.lots7.inside .street{grid-template-columns:repeat(4,minmax(0,1fr)) 104px repeat(3,minmax(0,1fr))}.lots5 .street{grid-template-columns:repeat(4,minmax(0,1fr)) 118px repeat(1,minmax(0,1fr))}
.win i{background:#ffffff1f}.win i.lit{background:#ffe7a0}
.open{border:2px dashed #33091f;border-bottom:0;height:20px;flex:none}
.empty{border:2px dashed #33091f;border-bottom:0;height:84px;display:grid;place-items:center;font-size:16px;font-weight:600;padding:6px}
.arch{height:84px;width:92px;margin:0 auto;border:solid #33091f;border-width:16px 14px 0;flex:none}
.gate .stand::before{content:"";position:absolute;z-index:-1;left:50%;bottom:-64px;width:230px;height:230px;margin-left:-115px;border-radius:50%;background:#ffd28a} /* the sun, setting behind the gate */
.key{display:flex;flex-wrap:wrap;gap:6px 24px;margin:16px 0 6px;font-weight:600}.key span::before{content:"";display:inline-block;width:14px;height:14px;margin-right:8px;vertical-align:-2px}
.key .hostel::before,.bar.hostel u{background:#b2435a}.key .stanza::before,.bar.stanza u{background:#ff8f6b}.key .flat::before,.bar.flat u{background:#ffe7a0}
.bar{display:grid;grid-template-columns:290px minmax(0,1fr) 112px;column-gap:20px;align-items:center;padding:9px 0;border-bottom:1px solid #ffffff2e}
.bar>b{text-align:right;font-size:18px}.bar u{display:block;height:20px}.what{font-weight:650;line-height:1.3}.what span{display:block;font-size:16px;font-weight:500;color:#ffd9c9}
.bar.flat .what,.bar.mine .what{font-weight:800}.key .mine::before,.bar.mine u{background:#fff}.bar.mine{background:#ffffff1f;box-shadow:0 0 0 8px #ffffff1f;border-radius:2px}
.places .mine{border:0;background:#ffe7a0;color:#33091f;padding:18px 18px 10px;border-radius:4px}.st-key-ground .places .mine :is(h3,p,dt,dd){color:#33091f}.places .mine dl div{border-color:#33091f33}
.places{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:44px 40px;margin:24px 0 16px}
.places section{border-top:8px solid #b2435a;padding-top:14px}.places .flat{border-color:#ffe7a0}.places .stanza{border-color:#ff8f6b}
.places h3{margin:0;font-size:28px}.places p{margin:4px 0 10px;color:#ffd9c9;line-height:1.4}.places dl{margin:0!important;padding:0!important}.places dl div{display:flex;justify-content:space-between;align-items:baseline;gap:10px;padding:7px 0;border-bottom:1px solid #ffffff2e}
dd{margin:0!important}.places dd{white-space:nowrap;font-weight:650}.places .sum :is(dt,dd){font-weight:800}.places .sum:last-child{font-size:23px;border:0;padding-top:10px}
table.four th:first-child,table.four td:first-child{font-weight:750;color:#fff}
/* The calculator's two buildings. */
@media(min-width:641px){ /* the buildings stay in view while the boxes scroll, then stand on the ground */
.st-key-calc [data-testid=stColumn]:has(.st-key-buildings){align-self:stretch}
.st-key-calc [data-testid=stColumn]:has(.st-key-buildings)>[data-testid=stVerticalBlock]{height:100%;justify-content:flex-end}
.st-key-calc :has(>.st-key-buildings){position:sticky;bottom:0}}
.st-key-calc{gap:22px}.st-key-boxes{padding-bottom:40px}.st-key-boxes [data-testid=stHorizontalBlock]{align-items:flex-end}
.pairs{--full:clamp(300px,100vh - 250px,600px);display:grid;grid-template-columns:1fr 1fr;gap:26px;align-items:end;padding:20px 22px 0;background:linear-gradient(#33091f 0 6px,#4a1236 0) bottom/100% 78px no-repeat}
.b{text-align:center;min-width:0}.b>strong{font-weight:800;font-stretch:84%;font-size:clamp(28px,4vw,48px);line-height:1.15;display:block}
.b>em{display:block;font-style:normal;font-weight:700;font-size:18px;line-height:1.2;margin-bottom:8px}
.b>b{display:flex;flex-direction:column;justify-content:center;color:#fff;height:78px;padding-top:6px;line-height:1.25}
.floors{display:flex;flex-direction:column-reverse}
.floors>div{background:#4a1236;color:#fff;border-top:3px solid #ff8f6b;display:flex;justify-content:space-between;align-items:center;gap:8px;padding:0 14px;line-height:1.1;text-align:left;font-weight:600;overflow:hidden}
.floors>div:last-child{border-top:0}.hostel .floors>div{background:#b2435a}.floors b{color:#ffe7a0;font-weight:750}.hostel .floors b{color:#fff}
.floors>div.gap,.hostel .floors>div.gap{background:none;color:#33091f;border:2px dashed #33091f;border-bottom:0;min-height:46px;font-size:15px;justify-content:center;text-align:center;padding:4px 8px}
/* Every room, as a row of buildings on a laptop and as a list on anything narrower. */
.row13{display:flex;align-items:start;gap:12px;padding-top:20px}.row13>div{flex:1;min-width:0;text-align:center;font-size:14.5px;line-height:1.25;font-weight:550}
.row13 .up{display:flex;flex-direction:column;justify-content:flex-end;height:230px;border-bottom:3px solid #ff8f6b}
.row13 strong{font-stretch:84%;font-weight:800;font-size:21px}.row13 u{display:block;background:#b2435a;margin-top:3px}.row13 .picked u{background:#ff8f6b}.row13 .flat u{background:#ffe7a0}
.row13 span{display:block;padding-top:9px}.row13 .flat{font-weight:800}
.rooms{display:none}
.room{display:grid;grid-template-columns:minmax(0,1fr) 100px;column-gap:14px;padding:9px 12px;border-bottom:1px solid #ffffff33;align-items:center;line-height:1.3}
.room b{text-align:right}.room span{font-size:15.5px;color:#ffd9c9}.room em{font-style:normal;font-weight:650}.room.flat{background:#ffe7a0;color:#33091f;border:0}.room.flat em{font-weight:800}.st-key-ground .room.flat b{color:#33091f}.room.picked em{font-weight:800}
/* Ranges and tables on the ground. */
.line{display:grid;grid-template-columns:270px minmax(0,1fr);column-gap:20px;align-items:center;padding:11px 0;border-bottom:1px solid #ffffff2e}
.ci{position:relative;height:30px}.ci::before{content:"";position:absolute;left:0;top:-11px;bottom:-11px;width:1px;background:#ffffff80}
.ci u{position:absolute;top:13px;height:4px;border-radius:2px;background:#d98a86}.ci s{position:absolute;top:8px;width:14px;height:14px;margin-left:-7px;border-radius:50%;background:#ffb79d;box-shadow:0 0 0 2px #4a1236}
.main .ci u,.main .ci s{background:#ffe7a0}.main .what{font-weight:800}
table.plain{border-collapse:collapse;width:100%;font-size:17px;line-height:1.4;margin:12px 0}
table.plain th{text-align:left;font-weight:700;font-size:16px;color:#ffd9c9;border-bottom:2px solid #ff8f6b;padding:6px 16px 8px 0;vertical-align:bottom}
table.plain td{border-bottom:1px solid #ffffff2e;padding:11px 16px 11px 0;vertical-align:top}
table.plain .n{text-align:right;white-space:nowrap;padding-right:0}table.plain td.n{font-weight:650}
table.plain td.n+td.n,table.plain th.n+th.n{padding-left:16px}
@media(max-width:1000px){.st-key-homes{grid-template-columns:repeat(3,minmax(0,1fr))}
.row13{display:none}.rooms{display:block}
.town{--gap:12px}.street,.options .street{grid-template-columns:repeat(4,minmax(0,1fr)) 84px repeat(2,minmax(0,1fr))}.street:not(.options *){grid-template-columns:repeat(2,minmax(0,1fr)) 96px repeat(2,minmax(0,1fr))}
.options .stand>strong{font-size:clamp(20px,2.75vw,27px)}.options .sign b{font-size:clamp(14px,1.75vw,17px)}.options .sign span{font-size:14px}.options .arch{width:74px;height:72px;border-width:13px 11px 0}
.street:not(.options *) .sign b{font-size:16px}
.gate .stand::before{width:170px;height:170px;margin-left:-85px;bottom:-50px}
.places{grid-template-columns:repeat(2,minmax(0,1fr))}.pairs{gap:16px;padding-inline:14px}.floors>div{padding:0 10px}}
@media(max-height:500px){.st-key-home{gap:14px}.st-key-home h1{font-size:60px;margin-bottom:10px}}
@media(max-width:640px){
.block-container{padding-inline:18px}
.st-key-nav{gap:4px 8px;justify-content:space-between;flex-wrap:wrap;padding:8px 0 6px}
.st-key-nav>:first-child{flex:1 0 calc(100% - 170px)!important;margin:0}.st-key-nav>*{order:2}.st-key-nav>:first-child{order:0}.st-key-nav>:has(.st-key-feedback_top),.st-key-nav>.st-key-feedback_top{order:1}.st-key-feedback_top button{min-height:40px;padding:2px 12px}.st-key-feedback_top button p{font-size:16px}.st-key-nav>:first-child a{min-height:36px;padding:2px 0}
.st-key-nav a p{font-size:17px;white-space:nowrap}
.st-key-sky{padding-top:22px}.lead{font-size:18px}
.st-key-home{min-height:calc(100svh - 104px)}.st-key-home h1{font-size:min(23vw,120px);margin-bottom:14px}.view{height:clamp(150px,34vh,300px)}
.st-key-home{padding-top:20px}.st-key-start{gap:12px}.st-key-homes{grid-template-columns:minmax(0,1fr);gap:10px}.st-key-start button{padding:11px 14px}.st-key-boxes [data-testid=stButtonGroup] button{padding-inline:9px}.st-key-sky [data-testid=stHorizontalBlock]{row-gap:20px}
/* All four areas fit side by side, so the gate steps aside. */
.gate{display:none!important}.town{--gap:8px}
.street:not(.options *){grid-template-columns:repeat(4,minmax(0,1fr))}.street:not(.options *) .sign b{font-size:min(12.5px,3.2vw)}.sign [lang=ta]{display:none}.town:not(.options){--sign:56px}.street:not(.options *) .win{grid-template-columns:repeat(5,minmax(0,1fr))}.street:not(.options *) .win i:nth-child(even){display:none}.stand>strong{font-size:22px}
.options{--air:326px;--sign:88px;--gap:14px}.options .street{grid-template-columns:repeat(3,minmax(0,1fr))}.lots7{--gap:9px}.options.lots7 .street{grid-template-columns:repeat(4,minmax(0,1fr))}.options.lots7 .stand>strong{font-size:17.5px}.options.lots7 .sign b{font-size:13.5px}.options.lots7 .sign span{font-size:12.5px}.st-key-mineform{padding:18px 16px 20px}.options .stand>strong{font-size:23px}.options .sign b{font-size:15px}
.places{grid-template-columns:minmax(0,1fr);gap:36px}
.bar{grid-template-columns:minmax(0,1fr) auto;row-gap:6px}.bar .track{grid-row:2;grid-column:1/-1}.bar u{height:11px}
table.four{font-size:14.5px!important}table.four td,table.four th{hyphens:auto}
.house{padding:9px 7px}.house .win{gap:6px 2px}.empty{font-size:13.5px}
/* On a phone the buildings come straight after the answer, then the boxes. */
.st-key-calc [data-testid=stHorizontalBlock]:has(.st-key-buildings){flex-direction:column}
.st-key-calc [data-testid=stHorizontalBlock]:has(.st-key-buildings)>*{width:100%;flex:none}.st-key-calc [data-testid=stColumn]:has(.st-key-buildings){order:-1}
.pairs{--full:290px;gap:14px;padding-inline:10px}.b>b{font-size:15px}.b>em{font-size:15.5px}.floors>div{padding:0 8px;gap:4px;font-size:14px}
.line{grid-template-columns:minmax(0,1fr);row-gap:8px}
table.plain{font-size:15.5px}table.plain th{font-size:14.5px;white-space:normal!important}table.plain td,table.plain th{padding-right:8px}
table.plain td.n+td.n,table.plain th.n+th.n{padding-left:6px}table.plain td.n:last-child{white-space:normal}
}
"""


def windows(lit: int | None, height: float, columns: int = 10) -> str:
    """Rows of windows spread evenly over a building. With no number given, a fifth are lit, just for looks."""
    rows = max(1, -(-(lit or 0) // columns), round((height - 17) / 21))
    lit = rows * columns // 5 if lit is None else lit
    spots = sorted(range(rows * columns), key=lambda i: (i * 7919 + 31) % 1009)[:lit]
    return "<div class=win>" + "".join("<i class=lit></i>" if i in spots else "<i></i>" for i in range(rows * columns)) + "</div>"


GATE = "<div class='lot gate'><div class=stand><div class=arch></div></div><div class=sign><b>Campus gate</b></div></div>"


def lot(picture: str, name: str, detail: str) -> str:
    """One plot on the street: a building above the ground line and its name below."""
    return f"<div class=lot><div class=stand>{picture}</div><div class=sign><b>{escape(name)}</b>{detail}</div></div>"


def street(lots: list[str], label: str, kind: str = "") -> str:
    return f"<div class='town {kind}' role=group aria-label=\"{escape(label)}\"><div class=street>{''.join(lots)}</div></div>"


def electricity_note() -> None:
    """The footnote for every "Electricity*" on the page."""
    st.html(
        "<p class='small foot'>*Electricity costs may vary. Some flats use individual meters. "
        "The amounts shown here divide the total bill equally among the students living in the flat.</p>"
    )


def price_note() -> None:
    """Say that prices move, and where each kind comes from."""
    from visitors import changed  # here because visitors.py reads its tables through this file

    flats = "advertised prices and from students who entered their own" if changed() else "advertised prices"
    st.html(
        f"<p class=note><b>Prices aren't fixed.</b> Living costs come from students, flat rents from {flats}, and hostel fees from the "
        "university's 2026-27 lists. Stanza Living's are the starting prices on its own site. Check the current price before you decide.</p>"
    )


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
        "<p class=small style='border-top:2px solid #ff8f6b;padding:18px 0 48px;max-width:none'>"
        f"{NAME} is an independent student project, not run by the university. It compares costs and has no flats to rent out. "
        "Station positions are from OpenStreetMap.</p>"
    )


__all__ = [
    "FAR", "GATE", "INK", "LIT", "NAME", "NIGHT", "RESULTS", "ROOT", "SKY", "STYLE", "electricity_note", "footer", "hostel_group", "lot", "plain_table", "price_note",
    "rupees", "street", "table", "windows",
]
