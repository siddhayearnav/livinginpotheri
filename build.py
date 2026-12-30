"""Builds the website into dist/. The host runs this after every push, so new figures in data/ go live by themselves.

    python build.py

It needs nothing installed. `python serve.py` builds it and opens it on your computer.
"""

import csv
import hashlib
import json
import os
import re
import shutil
from html import escape
from pathlib import Path

from art import gate, looks, street, train
from server import prices

ROOT = Path(__file__).resolve().parent
SITE, DIST = ROOT / "site", ROOT / "dist"
NAME = "flatorhostel"
TITLE = f"{NAME}: what a flat or hostel near campus costs"
ABOUT = "Flat or hostel? See what a year near the campus really costs a student."
PAGES = {  # address: (name, title, what a link to it says)
    "": ("home", TITLE, ABOUT),
    "compare": ("compare", f"Compare | {NAME}", "Flats, campus hostels and Stanza Living side by side, with rent, food, bills and travel counted."),
    "my-place": ("mine", f"My place | {NAME}", "Put what you pay beside the other flats and hostels near the campus."),
    "calculator": ("calculator", f"Calculator | {NAME}", "Change any number and see what a year in a shared flat costs you, beside a hostel room."),
    "areas": ("areas", f"Areas | {NAME}", "How much more rent is near the campus than further away."),
    "method": ("method", f"Method | {NAME}", "How every figure was worked out, and what it can't tell you."),
}


def rows(folder: str, name: str) -> list[dict]:
    """One data file, with numbers as numbers and blanks as None."""
    def value(text: str):
        if text == "":
            return None
        try:
            number = float(text)
        except ValueError:
            return text
        return int(number) if number.is_integer() else number

    with open(ROOT / "data" / folder / name, encoding="utf-8", newline="") as file:
        return [{k: value(v) for k, v in row.items()} for row in csv.DictReader(file)]


def pick(row: dict, *names: str) -> dict:
    return {name: row[name] for name in names}


def figures() -> dict:
    """What the comparison pages need. The live prices take the place of `prices` when they arrive."""
    fees = [r for r in rows("raw", "hostel_fees.csv") if r["checked_against_pdf"] == "yes"]
    away = {}
    for r in rows("results", "distance_groups.csv"):
        away.setdefault(r["society"], r["dist_campus_km"])  # straight line to the main gate, in km
    return {
        "assumed": {r["name"]: r["value"] for r in rows("raw", "assumptions.csv")},
        "fees": [pick(r, "student_group", "hostel", "on_campus", "ac", "washroom", "sharing_min", "sharing_max", "hostel_fee_inr", "mess_fee_inr", "total_inr") for r in fees],
        "away": away,
        "beds": sorted(
            (pick(r, "residence", "society", "locality", "beds_per_room", "price_per_bed_month_inr") for r in rows("raw", "private_hostels.csv")),
            key=lambda r: r["price_per_bed_month_inr"],
        ),
        "prices": prices.figures([]) | {"saving": True},
        "looks": looks.LOOKS,
    }


def area_figures() -> dict:
    groups = [r for r in rows("results", "rent_groups.csv") if r["rent_type"] == "asking" and r["grouped_by"] in ("locality", "locality and bhk")]
    return {
        "rents": {r["group"]: pick(r, "median", "lowest", "highest", "hidden") for r in groups},
        "checks": rows("results", "premium.csv"), "flat": rows("results", "typical_flat.csv")[0],
    }


# ---- the method page, from docs/method.md

def words(text: str) -> str:
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escape(text, quote=False))
    return re.sub(r"`(.+?)`", r"<code>\1</code>", text)


def as_html(text: str) -> str:
    """The Markdown that docs/method.md uses: paragraphs, lists, quotes, tables, bold and code."""
    html = ""
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = block.split("\n")
        if lines[0].startswith("|"):
            table = [[words(cell.strip()) for cell in line.strip("|").split("|")] for line in lines]
            head = "".join(f"<th>{cell}</th>" for cell in table[0])
            html += f"<table><thead><tr>{head}</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in table[2:]) + "</tbody></table>"
        elif lines[0].startswith("> "):
            html += f"<blockquote><p>{words(' '.join(line.removeprefix('> ') for line in lines))}</p></blockquote>"
        elif found := re.match(r"(- |\d+\. )", lines[0]):
            kind = "ul" if found[1] == "- " else "ol"
            items = re.split(r"\n(?=- |\d+\. )", block)
            html += f"<{kind}>" + "".join(f"<li>{words(' '.join(re.sub(r'^(- |[0-9]+[.] )', '', item).split()))}</li>" for item in items) + f"</{kind}>"
        else:
            html += f"<p>{words(' '.join(line.strip() for line in lines))}</p>"
    return html


def method() -> dict:
    text = (ROOT / "docs" / "method.md").read_text(encoding="utf-8")
    sections = {part.split("\n", 1)[0]: as_html(part.split("\n", 1)[1]) for part in text.split("\n## ")[1:]}
    return {
        "limits": sections.pop("Limitations"), "formulas": sections,
        "land": [pick(r, "locality", "rent_per_sqft_inr", "year_rent_percent_of_value", "n_streets") for r in rows("results", "guideline_comparison.csv") if r["rent_per_sqft_inr"] is not None],
        "assumed": [pick(r, "meaning", "value", "unit", "source") for r in rows("raw", "assumptions.csv")],
    }


# ---- putting it together

def module(**values) -> str:
    return "".join(f"export const {name} = {json.dumps(value, ensure_ascii=False, allow_nan=False)};\n" for name, value in values.items())


def build(folder: Path = DIST) -> None:
    shutil.rmtree(folder, ignore_errors=True)
    made = {
        "js/made/figures.js": module(FIGURES=figures()), "js/made/areas.js": module(AREAS=area_figures()), "js/made/method.js": module(METHOD=method()),
        "js/made/trains.js": module(TRAINS={name: train.train(name) for name in looks.LOOKS}, TRIPS={name: train.trip(name) for name in looks.LOOKS}),
        **{f"art/gate-{name}.svg": gate.small(name) for name in looks.LOOKS}, **{f"art/street-{name}.svg": street.street(name) for name in looks.LOOKS},
    }
    kept = {str(f.relative_to(SITE)): f.read_bytes() for f in sorted(SITE.rglob("*")) if f.is_file() and f.name != "page.html"}
    everything = kept | {name: text.encode() for name, text in made.items()}
    # The files sit in a folder named after what's in them, so browsers can keep them for good and still see every change.
    version = hashlib.sha256(b"".join(name.encode() + data for name, data in sorted(everything.items()))).hexdigest()[:12]
    files = folder / "files" / version
    for name, data in everything.items():
        (files / name).parent.mkdir(parents=True, exist_ok=True)
        (files / name).write_bytes(data)
    home = os.environ.get("VERCEL_PROJECT_PRODUCTION_URL", f"{NAME}.vercel.app")
    analytics = os.environ.get("google_analytics_id", "").strip()
    if analytics and not re.fullmatch(r"G-[A-Z0-9]{4,20}", analytics):
        raise SystemExit("google_analytics_id should look like G-XXXXXXXXXX")
    page = (SITE / "page.html").read_text(encoding="utf-8")
    shared = [f"js/{name}.js" for name in ("main", "ui", "options", "money", "share", "state", "feedback", "analytics", "made/figures")]
    for address, (name, title, about) in PAGES.items():
        own = [f"js/pages/{name}.js", *{"home": ["js/made/trains.js"], "areas": ["js/made/areas.js"], "method": ["js/made/method.js"]}.get(name, [])]
        text = page
        for key, value in {
            "FILES": f"/files/{version}", "TITLE": title, "ABOUT": about, "ADDRESS": f"https://{home}/{address}", "HOME": f"https://{home}", "ANALYTICS": analytics,
        }.items():
            text = text.replace(f"%{key}%", escape(value))
        text = text.replace("%PRELOAD%", "".join(f'<link rel="modulepreload" href="/files/{version}/{f}">\n' for f in shared + own))
        (folder / f"{address or 'index'}.html").write_text(text, encoding="utf-8")
    addresses = "".join(f"<url><loc>https://{home}/{address}</loc></url>" for address in PAGES)
    (folder / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{addresses}</urlset>', encoding="utf-8")
    (folder / "robots.txt").write_text(f"User-agent: *\nDisallow: /api/\nSitemap: https://{home}/sitemap.xml\n", encoding="utf-8")


if __name__ == "__main__":
    build()
    print(f"Built {len(PAGES)} pages into {DIST.name}/")
