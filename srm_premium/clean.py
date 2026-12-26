"""Clean the raw CSVs. It reads data/raw/ and writes data/processed/.

Run from the project folder:
    python -m srm_premium.clean

Nothing in data/raw/ is changed. Asking rents (listings) and actual rents (the student
form) go to separate files and are never joined.
"""

import argparse
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from .check_data import ROOT, cell_problem, check_file, parse_date, read_csv
from .schema import (
    FILES,
    LOCALITY_ZONES,
    MIN_GROUP_SIZE,
    MIN_ZONE_SIZE,
    SOCIETY_BHK,
    SURVEY_QUESTIONS,
    SURVEY_TIMESTAMP,
)

# A flat's rooms as a number for the regression. A 1RK has no separate bedroom.
BHK_ROOMS = {"1RK": 0.5, "1": 1, "2": 2, "2.5": 2.5, "2.75": 2.75, "3": 3, "4+": 4}
FORM_BHK = {"1 RK": "1RK", "1 BHK": "1", "2 BHK": "2", "3 BHK": "3", "4 BHK or more": "4+"}

NUMBERS = [c.name for c in FILES["listings.csv"] if c.kind == "number"]
IQR_MULTIPLIER = 1.5  # Tukey's usual rule for "unusually far from the rest"
EARTH_RADIUS_KM = 6371.0


def distance_km(lat1, lon1, lat2, lon2) -> float:
    """Straight-line distance over the ground between two map points."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    half_lat = math.sin((p2 - p1) / 2) ** 2
    half_lon = math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(half_lat + math.cos(p1) * math.cos(p2) * half_lon))


def use_known_layouts(table: pd.DataFrame) -> pd.DataFrame:
    """Set the BHK of complexes with a single layout, and keep what the advert said."""
    return table.assign(
        bhk_advertised=table["bhk"], bhk=table["society"].map(SOCIETY_BHK).fillna(table["bhk"])
    )


def remove_duplicates(table: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Drop repeats of one listing, and mark pairs that might be repeats.

    Certain: the society is named and every detail below matches, so the earliest is kept.
    Possible: area, BHK and rent match, no detail contradicts, but something is missing
    (often the society's name). Both rows stay, because two different flats can look alike.
    """
    table = table.sort_values(["date_logged", "listing_id"], kind="stable").reset_index(drop=True)
    society = table["society"].str.strip().str.casefold()
    details = ["area_sqft", "furnishing", "deposit_inr", "maintenance_monthly_inr", "available_from"]
    values = {c: table[c].replace({"not stated": np.nan, "": np.nan}) for c in details}

    removed, reasons = [], []
    possible = [""] * len(table)
    groups = table.groupby(["locality", "bhk", "rent_monthly_inr"], sort=False).indices
    for rows in groups.values():
        kept: list[int] = []
        for row in rows:
            match = None
            for other in kept:
                if society[row] and society[other] and society[row] != society[other]:
                    continue
                pairs = [(values[c][row], values[c][other]) for c in details]
                if any(pd.notna(a) and pd.notna(b) and a != b for a, b in pairs):
                    continue
                same = all((pd.isna(a) and pd.isna(b)) or a == b for a, b in pairs)
                named = society[row] and society[row] == society[other]
                has_area = pd.notna(values["area_sqft"][row])
                if same and named and has_area:
                    match = other
                    break
                possible[row] = possible[row] or table["listing_id"][other]
            if match is None:
                kept.append(row)
            else:
                removed.append(row)
                reasons.append(f"same listing as {table['listing_id'][match]}")

    table["possible_duplicate_of"] = possible
    dropped = table.loc[removed].assign(reason=reasons)
    return table.drop(index=removed).reset_index(drop=True), dropped


def outside_usual_range(values: pd.Series) -> pd.Series:
    """True where a value is far from the others in its group.

    On a log scale, so "twice the usual" and "half the usual" count as equally far. The
    limits sit 1.5 times the middle-half spread beyond the quarter and three-quarter marks.
    Groups under the minimum size are never flagged, because they show no usual range.
    """
    logs = np.log(values)
    if logs.notna().sum() < MIN_GROUP_SIZE:
        return pd.Series(False, index=values.index)
    q1, q3 = logs.quantile(0.25), logs.quantile(0.75)
    margin = IQR_MULTIPLIER * (q3 - q1)
    return (logs < q1 - margin) | (logs > q3 + margin)


def flag_outliers(table: pd.DataFrame) -> pd.Series:
    """Say why a rent looks unusual. Flagged rows are kept, never deleted."""
    rent = table.groupby(["zone", "bhk"])["rent_monthly_inr"].transform(outside_usual_range)
    per_sqft = table.groupby("zone")["rent_per_sqft_inr"].transform(outside_usual_range)
    reason = np.where(rent.astype(bool), "rent for its zone and BHK; ", "")
    reason = pd.Series(reason, index=table.index)
    reason += np.where(per_sqft.astype(bool), "rent per sq ft for its zone; ", "")
    return reason.str.removesuffix("; ")


def add_distances(table: pd.DataFrame, points: pd.DataFrame, societies: pd.DataFrame) -> pd.DataFrame:
    """Fill blank distances for named societies. Distances measured by hand are kept.

    A listing without a society on the map stays blank, because its place isn't known.
    """
    places = {
        row["society"].strip().casefold(): (float(row["lat"]), float(row["lon"]))
        for row in societies.to_dict("records")
    }
    targets = {"dist_station_km": "railway_station", "dist_campus_km": "campus_gate"}
    table = table.copy()
    for column, category in targets.items():
        found = points.loc[points["category"] == category, ["lat", "lon"]].astype(float)
        source = pd.Series(np.where(table[column].notna(), "measured by hand", ""), index=table.index)
        for index in table.index[table[column].isna()]:
            place = places.get(table.at[index, "society"].strip().casefold())
            if place and len(found):
                nearest = min(distance_km(*place, *point) for point in found.itertuples(index=False))
                table.at[index, column] = round(nearest, 2)
                source[index] = "from the society's map point"
        table[column.replace("_km", "_source")] = source
    return table


def clean_listings(
    raw: pd.DataFrame, points: pd.DataFrame, societies: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return the cleaned asking rents and the duplicates that were dropped."""
    table = raw.apply(lambda column: column.str.strip())
    table["date_logged"] = table["date_logged"].map(lambda d: f"{parse_date(d):%Y-%m-%d}")
    for column in NUMBERS:
        table[column] = pd.to_numeric(table[column])

    table, dropped = remove_duplicates(use_known_layouts(table))
    table["zone"] = table["locality"].map(LOCALITY_ZONES)
    table["bhk_rooms"] = table["bhk"].map(BHK_ROOMS)
    table["rent_type"] = "asking"
    # "Included" means nothing extra to pay. "Not stated" stays blank, never zero.
    extra = table["maintenance_monthly_inr"].where(table["maintenance_included"] != "yes", 0.0)
    extra = extra.where(table["maintenance_included"] != "not stated")
    table["rent_plus_maintenance_inr"] = table["rent_monthly_inr"] + extra
    table["rent_per_sqft_inr"] = (table["rent_monthly_inr"] / table["area_sqft"]).round(2)
    table["students_can_rent"] = table["tenants_allowed"].map(
        {"any": "yes", "bachelors": "yes", "family only": "no", "company only": "no"}
    ).fillna("not stated")
    table["outlier_reason"] = flag_outliers(table)
    table = add_distances(table, points, societies)
    # The link can lead to an exact address, so it stays behind in data/raw/.
    return table.drop(columns="listing_ref"), dropped.drop(columns="listing_ref")


def clean_survey(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Return one row per flat, one row per student in a flat, and rows set aside."""
    columns = {title: column for title, column in SURVEY_QUESTIONS}
    answers = [title for title in columns]
    table = raw.apply(lambda column: column.str.strip())
    reasons = pd.Series("", index=table.index)

    def set_aside(mask, reason):
        reasons[mask.astype(bool) & (reasons == "")] = reason

    named = table.drop(columns=SURVEY_TIMESTAMP).rename(columns={t: c.name for t, c in columns.items()})
    set_aside(named["consent"] != "Yes", "no consent")
    for title in answers:
        column = columns[title]
        bad = table[title].map(lambda value: cell_problem(value, column) is not None)
        set_aside(bad, f"unusable answer: {column.name}")
    set_aside(named["stay_type"] != "A rented flat or house", "doesn't live in a rented flat")
    set_aside(~named["locality"].isin(LOCALITY_ZONES), "outside the four areas")
    set_aside(named.duplicated(), "every answer matches an earlier form")

    # Only the reason is kept for these rows, so refused consent means nothing is stored.
    aside = pd.DataFrame({"form_row": raw.index + 2, "reason": reasons})[reasons != ""]
    people = named[reasons == ""].drop(columns=["consent", "stay_type"]).copy()
    for column in columns.values():
        if column.name in people and column.kind in ("number", "integer"):
            people[column.name] = pd.to_numeric(people[column.name])
    people["bhk"] = people["bhk"].map(FORM_BHK).fillna("")
    people["furnishing"] = people["furnishing"].str.lower()
    people["zone"] = people["locality"].map(LOCALITY_ZONES)
    people["rent_type"] = "actual"
    people = people.reset_index(drop=True)

    personal = ["food_monthly_inr", "travel_monthly_inr"]
    students = people[["zone", "locality", *personal]]
    # A flat counts once: skip it if a flatmate has already described it.
    first = (people["flatmate_answered"] != "Yes") & people["rent_monthly_inr"].notna()
    flats = people[first].drop(columns=personal).reset_index(drop=True)
    flats["maybe_repeated"] = np.where(flats["flatmate_answered"] == "No", "no", "yes")
    flats["source"] = "student form"
    flats["rent_per_person_inr"] = (flats["rent_monthly_inr"] / flats["people"]).round(0)
    return flats, students, aside


def clean_known_flats(raw: pd.DataFrame) -> pd.DataFrame:
    """Give flats we were told about the same shape as flats from the form."""
    table = use_known_layouts(raw.apply(lambda column: column.str.strip()))
    for column in FILES["known_flats.csv"]:
        if column.kind in ("number", "integer"):
            table[column.name] = pd.to_numeric(table[column.name])
    table["zone"] = table["locality"].map(LOCALITY_ZONES)
    table["rent_type"] = "actual"
    table["maybe_repeated"] = "no"
    table["rent_per_person_inr"] = (table["rent_monthly_inr"] / table["people"]).round(0)
    return table.drop(columns=["flat_id", "date_logged", "data_label", "notes"])


def report(listings, dropped, flats, students, aside) -> str:
    """A plain-English record of what the cleaning did, with counts."""
    possible = listings.loc[listings["possible_duplicate_of"] != ""]
    odd = listings.loc[listings["outlier_reason"] != ""]
    lines = [
        "# What the cleaning did",
        "",
        "Written by `python -m srm_premium.clean`. These are checks, not findings.",
        "",
        "## Asking rents",
        "",
        f"- Read {len(listings) + len(dropped)} listings and removed {len(dropped)} as duplicates.",
        f"- {len(possible)} might repeat another row, and were kept.",
        f"- {len(odd)} have an unusual rent, and were kept.",
        "",
        "| Zone | Listings | Students can rent | Has size | Has station distance | Has campus distance |",
        "|---|---|---|---|---|---|",
    ]
    for zone in ("near", "comparison"):
        part = listings[listings["zone"] == zone]
        lines.append(
            f"| {zone} | {len(part)} | {(part['students_can_rent'] == 'yes').sum()} "
            f"| {part['area_sqft'].notna().sum()} | {part['dist_station_km'].notna().sum()} "
            f"| {part['dist_campus_km'].notna().sum()} |"
        )
        if len(part) < MIN_ZONE_SIZE:
            lines += ["", f"The {zone} zone has under {MIN_ZONE_SIZE}, so no regression can run."]
    for title, rows, column in (
        ("Unusual rents to check", odd, "outlier_reason"),
        ("Possible duplicates to check", possible, "possible_duplicate_of"),
    ):
        if len(rows):
            lines += ["", f"### {title}", "", "| Listing | Area | BHK | Rent | Why |", "|---|---|---|---|---|"]
            why = "" if column == "outlier_reason" else "looks like "
            for row in rows.to_dict("records"):
                place = row["society"] or row["locality"]
                lines.append(
                    f"| {row['listing_id']} | {place} | {row['bhk']} "
                    f"| {row['rent_monthly_inr']:,.0f} | {why}{row[column]} |"
                )
    lines += [
        "",
        "## Actual rents",
        "",
        f"- {len(flats)} flats: {(flats['source'] == 'student form').sum()} from the student form, "
        f"{(flats['source'] != 'student form').sum()} told to us directly.",
        f"- {len(students)} students gave food or travel costs. {len(aside)} forms were set aside.",
    ]
    for reason, count in aside["reason"].value_counts().items():
        lines.append(f"  - {count}: {reason}")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Clean the project's CSV files.")
    parser.add_argument("--folder", type=Path, default=ROOT / "data" / "raw")
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "processed")
    parser.add_argument(
        "--synthetic", action="store_true", help="the folder holds SYNTHETIC test data"
    )
    args = parser.parse_args(argv)
    if args.synthetic and args.output == ROOT / "data" / "processed":
        parser.error("choose another --output, so SYNTHETIC data can't reach the results")

    # A bad cell in the form is a student's typo, so clean_survey sets that row aside.
    # Every other file is typed by us, so its mistakes must be fixed first.
    needed = ["listings.csv", "osm_points.csv", "society_points.csv", "known_flats.csv"]
    problems = [f"{n}: {p}" for n in needed for p in check_file(args.folder / n, args.synthetic)[1]]
    survey_path = args.folder / "survey_export.csv"
    if check_file(survey_path, args.synthetic)[0] is None:
        problems.append("survey_export.csv: the file or its columns can't be read")
    if problems:
        print("Fix these first, then run this again:")
        print("\n".join(f"  {p}" for p in problems))
        return 1

    raw, points, societies, known = (read_csv(args.folder / name) for name in needed)
    listings, dropped = clean_listings(raw, points, societies)
    flats, students, aside = clean_survey(read_csv(survey_path))
    known = clean_known_flats(known)
    flats = pd.concat([part for part in (flats, known) if len(part)] or [flats])

    args.output.mkdir(parents=True, exist_ok=True)
    outputs = {
        "asking_rents.csv": listings,
        "removed_duplicates.csv": dropped,
        "actual_rents.csv": flats,
        "student_costs.csv": students,
        "forms_set_aside.csv": aside,
    }
    for name, table in outputs.items():
        table.to_csv(args.output / name, index=False, encoding="utf-8")
    text = report(listings, dropped, flats, students, aside)
    (args.output / "cleaning_report.md").write_text(text, encoding="utf-8")
    print(text)
    print(f"Files written to {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
