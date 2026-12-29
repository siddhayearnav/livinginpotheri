"""Download campus gates, railway stations, bus stops and shops from OpenStreetMap.

Run from the project folder, with an internet connection:
    python -m flatorhostel.fetch_osm

It replaces data/raw/osm_points.csv, but keeps rows you typed yourself (osm_type `manual`).
Map data is (c) OpenStreetMap contributors, ODbL.
"""

import argparse
import json
import sys
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

import pandas as pd

from .check_data import ROOT, read_csv
from .schema import FILES

SERVER = "https://overpass-api.de/api/interpreter"
COLUMNS = {column.name: column for column in FILES["osm_points.csv"]}
BOX = ",".join(
    str(edge)
    for edge in (COLUMNS["lat"].low, COLUMNS["lon"].low, COLUMNS["lat"].high, COLUMNS["lon"].high)
)

# "out center" gives one middle point for shapes such as a station building.
QUERY = f"""
[out:json][timeout:90];
(
  nwr["railway"~"^(station|halt)$"]({BOX});
  node["highway"="bus_stop"]({BOX});
  nwr["shop"]({BOX});
);
out center;
// Gates stand on the roads near the campus edge, not on its outline.
way["name"~"^SRM Institute"]({BOX})->.campus;
(
  node(around.campus:100)["barrier"~"^(gate|lift_gate|entrance)$"];
  node(around.campus:100)["entrance"];
);
out tags center qt;
"""


def category(tags: dict[str, str]) -> str | None:
    """Decide which kind of place this is, or None if the project doesn't use it."""
    if tags.get("railway") in ("station", "halt"):
        return "railway_station"
    if tags.get("highway") == "bus_stop":
        return "bus_stop"
    if tags.get("barrier") in ("gate", "lift_gate", "entrance") or "entrance" in tags:
        return "campus_gate"
    if "shop" in tags:
        return "shop"
    return None


def to_table(answer: dict, fetched: str) -> pd.DataFrame:
    """Turn the server's answer into the columns of osm_points.csv."""
    rows = []
    for item in answer["elements"]:
        tags = item.get("tags", {})
        kind = category(tags)
        point = item if "lat" in item else item.get("center", {})
        if kind and "lat" in point:
            rows.append(
                {
                    "osm_type": item["type"],
                    "osm_id": item["id"],
                    "category": kind,
                    "name": tags.get("name:en") or tags.get("name", ""),
                    "lat": point["lat"],
                    "lon": point["lon"],
                    "date_fetched": fetched,
                }
            )
    table = pd.DataFrame(rows, columns=list(COLUMNS))
    return table.drop_duplicates(["osm_type", "osm_id"]).sort_values(["category", "osm_id"])


def download() -> dict:
    data = urllib.parse.urlencode({"data": QUERY}).encode()
    request = urllib.request.Request(SERVER, data, {"User-Agent": "rent-study/1.0"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.load(response)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Download map points from OpenStreetMap.")
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "raw" / "osm_points.csv")
    args = parser.parse_args(argv)
    try:
        answer = download()
    except OSError as error:
        print(f"Couldn't reach OpenStreetMap, so nothing was changed: {error}")
        return 1
    # The server can answer with an error note and half a result.
    if "remark" in answer or not answer.get("elements"):
        print(f"OpenStreetMap sent no usable result, so nothing was changed: {answer.get('remark', 'empty')}")
        return 1
    table = to_table(answer, f"{date.today():%Y-%m-%d}")
    if args.output.exists():
        old = read_csv(args.output)
        table = pd.concat([old[old["osm_type"] == "manual"], table])
    table.to_csv(args.output, index=False, encoding="utf-8")
    print(table["category"].value_counts().to_string())
    print(f"Saved {len(table)} places to {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
