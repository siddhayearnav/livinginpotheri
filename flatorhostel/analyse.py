"""Run the analysis. It reads data/processed/ and data/raw/ and writes data/results/.

Run from the project folder, after `python -m flatorhostel.clean`:
    python -m flatorhostel.analyse
"""

import argparse
import sys
from itertools import product
from pathlib import Path

import pandas as pd

from .check_data import ROOT, check_file, read_csv
from .costs import (
    PEOPLE_PER_BEDROOM, SOCIETIES, assumption_values, compare, flat_cost, place_cost, rents_by_furnishing, starting_values,
)
from .premium import distance_model, guideline_comparison, premium_checks, rent_groups, typical_flat
from .schema import MIN_GROUP_SIZE
from .text import rupees

RAW_FILES = (
    "vacancies.csv", "living_costs.csv", "travel_fares.csv", "electricity_bills.csv",
    "hostel_fees.csv", "guideline_values.csv", "assumptions.csv",
)
ZONE_NAMES = {"near": "Near campus", "comparison": "Further away"}
TRAVEL_NAMES = {"auto": "autos alone", "petrol": "own vehicle"}


def markdown_table(rows: list[dict]) -> list[str]:
    heads = list(rows[0])
    lines = ["| " + " | ".join(heads) + " |", "|" + "---|" * len(heads)]
    return lines + ["| " + " | ".join(str(row[h]) for h in heads) + " |" for row in rows]


def group_rows(groups: pd.DataFrame) -> list[dict]:
    rows = []
    for g in groups.to_dict("records"):
        zone, _, bhk = g["group"].partition(", ")
        name = ZONE_NAMES.get(zone, zone) + (f", {bhk}" + " BHK" * (bhk != "1RK") if bhk else "")
        row = {"Group": name, "Listings": g["n"]}
        shown = not g["hidden"]
        row["Median"] = rupees(g["median"]) if shown else "hidden"
        row["Range"] = f"{rupees(g['lowest'])} to {rupees(g['highest'])}" if shown else g["hidden"]
        rows.append(row)
    return rows


def all_groups(listings: pd.DataFrame, actual: pd.DataFrame) -> pd.DataFrame:
    """Every median the app may show. Asking and actual rents keep separate rows."""
    parts = []
    for rent_type, table in (("asking", listings), ("actual", actual)):
        if table.empty:
            continue
        for by in (["zone"], ["locality"], ["locality", "bhk"], ["zone", "bhk"], ["zone", "bhk", "furnishing"], ["society", "bhk"]):
            groups = rent_groups(table, by)
            groups.insert(0, "group", groups[by].astype(str).agg(", ".join, axis=1))
            groups.insert(0, "grouped_by", " and ".join(by))
            groups.insert(0, "rent_type", rent_type)
            parts.append(groups.drop(columns=by))
    return pd.concat(parts, ignore_index=True)


def people_text(row: dict) -> str:
    """How many people make a flat no dearer than a hostel room, in words."""
    low, high = row["people_needed_low_cost"], row["people_needed_high_cost"]
    if pd.isna(low):
        return "never"
    star = "*" if low > row["crowded_above"] else ""
    if row["missing_costs"]:
        return f"at least {low:.0f}{star}"
    if pd.isna(high):
        return f"{low:.0f} or more{star}"
    return f"{low:.0f}{star}" if low == high else f"{low:.0f} to {high:.0f}{star}"


def write_report(listings, groups, checks, distance, distance_groups, guideline, costs, comparison, values, flat) -> str:
    main = checks[0]
    lines = [
        "# Results",
        "",
        "Written by `python -m flatorhostel.analyse`. `docs/method.md` explains every formula.",
        "Rents are asking rents from listings, unless a line says otherwise.",
        "",
        "## The premium near campus",
        "",
    ]
    if main.reason_not_run:
        lines.append(f"Not estimated: it {main.reason_not_run}.")
    else:
        lines += [
            f"Being near campus is associated with a **{main.percent:.0f}% higher rent** for flats alike in "
            f"size, bedrooms and furnishing. The 95% range is {main.percent_low:.0f}% to {main.percent_high:.0f}% "
            f"(n = {main.n_near} near, {main.n_comparison} further away).",
            "",
            f"For a {flat['bhk_rooms']:g} BHK, {flat['furnishing']} flat of {flat['area_sqft']:,.0f} sq ft, that is about "
            f"**{rupees(main.rupees)} a month**, with a 95% range of {rupees(main.rupees_low)} to "
            f"{rupees(main.rupees_high)}, on top of about {rupees(main.comparison_rent)} further away.",
            "",
            "This doesn't show that the campus causes the gap. Nearby offices, newer towers and shared "
            "facilities may also raise rents.",
        ]
    lines += ["", "### Does it hold if one choice changes?", ""]
    lines += markdown_table(
        [
            {
                "Version": c.name, "Near": c.n_near, "Further away": c.n_comparison,
                "Premium": f"{c.percent:.0f}%" if not c.reason_not_run else "not run",
                "95% range": f"{c.percent_low:.0f}% to {c.percent_high:.0f}%"
                if not c.reason_not_run else c.reason_not_run,
            }
            for c in checks
        ]
    )
    asking = groups[groups["rent_type"] == "asking"]
    lines += ["", "## Medians and ranges", ""]
    shown = asking[asking["grouped_by"].isin(["zone", "locality", "zone and bhk"])]
    lines += markdown_table(group_rows(shown))
    actual = int(groups.loc[(groups["rent_type"] == "actual") & (groups["grouped_by"] == "zone"), "n"].sum())
    lines += ["", f"**Actual rents:** {actual} so far. A group needs {MIN_GROUP_SIZE} to be shown."]

    lines += ["", "## Rent and distance from campus", ""]
    if distance["reason_not_run"]:
        lines.append(
            f"No line was fitted: it {distance['reason_not_run']}. Listings with a distance, size and "
            f"furnishing: {distance['n_near']} near and {distance['n_comparison']} further away, "
            f"at {distance['places']} distances."
        )
    else:
        lines.append(
            f"Each extra km is associated with a {distance['percent_per_km']:.0f}% change in rent (95% range "
            f"{distance['percent_low']:.0f}% to {distance['percent_high']:.0f}%, n = "
            f"{distance['n_near'] + distance['n_comparison']})."
        )
    lines += ["", *markdown_table(
        [{"Complex": r["society"], "To campus": f"{r['dist_campus_km']:.1f} km"} | row
         for r, row in zip(distance_groups.to_dict("records"), group_rows(distance_groups))]
    )] if len(distance_groups) else []

    lines += ["", "## Rent per sq ft and the guideline value", ""]
    lines += markdown_table(
        [
            {
                "Area": g["locality"], "Listings": g["n_listings"],
                "Median rent per sq ft": "hidden" if pd.isna(g["rent_per_sqft_inr"]) else f"₹{g['rent_per_sqft_inr']:.1f}",
                "Streets": g["n_streets"],
                "Median guideline value": rupees(g["guideline_per_sqft_inr"]) or "not entered yet",
                "A year's rent as % of it": "" if pd.isna(g["year_rent_percent_of_value"])
                else f"{g['year_rent_percent_of_value']:.0f}%",
            }
            for g in guideline.to_dict("records")
        ]
    )

    lines += ["", "## Flat or hostel", ""]
    lines.append(
        f"Hostel prices are SRM's full fee for the academic year, room and mess together. Flats pay "
        f"{values['rent_months_per_year']:g} months of rent, so that is the main comparison. A second one counts "
        f"only the {values['months_compared']:g} months of the academic year. Living costs always cover "
        f"{values['months_compared']:g} months. Travel by auto counts "
        f"{values['campus_days_per_month']:g} days a month, there and back."
    )
    rows = []
    for c in costs:
        low, high = c.per_person(c.people) if c.people else (None, None)
        rows.append(
            {
                "Flat": f"{c.society}, {'rent quoted per place' if c.rent_is_per_person else c.bhk + ' BHK'}",
                "Rent paid for": f"{c.rent_months:g} months", "Travel": TRAVEL_NAMES[c.travel], "Rents": c.n, "People": c.people or "not given",
                "Cost per person": "" if low is None
                else f"{rupees(low)} or more" if c.missing else f"{rupees(low)} to {rupees(high)}",
                "Not included yet": ", ".join(c.missing) or "nothing",
            }
        )
    lines += ["", *markdown_table(rows)] if rows else ["", "No society has enough listings yet."]
    if rows:
        lines += [
            "",
            "Electricity comes from one flat's bills in each society, and DCC Aishwarya's is approximate, so treat it as an example. "
            "Real bills vary a lot with AC use.",
        ]
    if len(comparison):
        whole = comparison[comparison["bhk"] != "one place"].copy()
        whole["flat"] = whole["society"] + ", " + whole["travel"].map(TRAVEL_NAMES)
        whole["people_text"] = [people_text(r) for r in whole.to_dict("records")]
        lines += [
            "",
            "### People needed for the flat to cost no more than the hostel",
            "",
            "The first number uses the low costs and the second the high ones. \"At least\" means some costs "
            f"are missing. A star means over {PEOPLE_PER_BEDROOM} people per bedroom.",
        ]
        for rent_months, basis in whole.groupby("rent_months", sort=False):
            table = []
            for (total, ac, washroom), part in basis.groupby(["hostel_total_inr", "ac", "washroom"]):
                row = {
                    "Hostel price": rupees(total),
                    "Room": f"{'AC' if ac == 'yes' else 'Non-AC'}, {washroom} washroom",
                    "Hostels": ", ".join(sorted(part["hostel"].unique())),
                }
                row |= dict(part.drop_duplicates("flat")[["flat", "people_text"]].to_numpy())
                table.append(row)
            lines += ["", f"**With {rent_months:g} months of rent**", "", *markdown_table(table)]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Work out the premium and the hostel comparison.")
    parser.add_argument("--raw", type=Path, default=ROOT / "data" / "raw")
    parser.add_argument("--processed", type=Path, default=ROOT / "data" / "processed")
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "results")
    parser.add_argument("--synthetic", action="store_true", help="the folders hold SYNTHETIC test data")
    args = parser.parse_args(argv)
    if args.synthetic and args.output == ROOT / "data" / "results":
        parser.error("choose another --output, so SYNTHETIC data can't reach the results")

    cleaned = args.processed / "asking_rents.csv"
    problems = [] if cleaned.exists() else ["run `python -m flatorhostel.clean` first"]
    problems += [f"{n}: {p}" for n in RAW_FILES for p in check_file(args.raw / n, args.synthetic)[1]]
    if not problems:
        text_columns = ("bhk", "society", "available_from", "outlier_reason")
        listings = pd.read_csv(cleaned, dtype=dict.fromkeys(text_columns, str))
        actual = pd.read_csv(args.processed / "actual_rents.csv", dtype={"bhk": str})
        if not args.synthetic and (listings["data_label"] != "REAL").any():
            problems.append("asking_rents.csv: holds SYNTHETIC rows. Clean the real data again")
        raw = {name.removesuffix(".csv"): read_csv(args.raw / name) for name in RAW_FILES}
        try:
            values = assumption_values(raw["assumptions"])
        except ValueError as error:
            problems.append(str(error))
    if problems:
        print("Fix these first, then run this again:")
        print("\n".join(f"  {p}" for p in problems))
        return 1

    groups = all_groups(listings, actual)
    checks = premium_checks(listings)
    distance = distance_model(listings)
    placed = listings.dropna(subset=["dist_campus_km", "society"]).copy()
    placed["group"] = placed["bhk"] + " BHK"
    distance_groups = rent_groups(placed, ["society", "dist_campus_km", "group"])
    distance_groups = distance_groups[distance_groups["hidden"] == ""].sort_values("dist_campus_km")
    guideline = guideline_comparison(listings, raw["guideline_values"])

    # Unchecked fees stay out, because a machine read them from the PDFs.
    hostels = raw["hostel_fees"][raw["hostel_fees"]["checked_against_pdf"] == "yes"]
    sources = (raw["living_costs"], raw["travel_fares"], raw["electricity_bills"], values)
    costs = []
    # First what a flat really costs, then the same number of months as the hostel.
    bases = dict.fromkeys((values["rent_months_per_year"], values["months_compared"]))
    for rent_months, society, travel in product(bases, SOCIETIES, TRAVEL_NAMES):
        sizes = set(listings.loc[listings["society"] == society, "bhk"]) - {"1RK", "4+"}
        costs += [flat_cost(society, bhk, listings, *sources, travel, rent_months) for bhk in sorted(sizes)]
        costs.append(place_cost(society, raw["vacancies"], *sources, travel, rent_months))
    costs = [c for c in costs if c]
    parts = [compare(c, hostels, values["months_compared"]) for c in costs]
    comparison = pd.concat([p for p in parts if len(p)], ignore_index=True) if any(map(len, parts)) else pd.DataFrame()
    breakdown = pd.DataFrame(
        [
            {"society": c.society, "bhk": c.bhk, "n": c.n, "travel": c.travel, "rent_months": c.rent_months, "item": item,
             "split_between_flatmates": "yes" if group is c.shared else "no", "year_low_inr": low, "year_high_inr": high}
            for c in costs for group in (c.shared, c.personal) for item, (low, high) in group.items()
        ]
    )

    flat = typical_flat(listings)
    args.output.mkdir(parents=True, exist_ok=True)
    outputs = {
        "rent_groups.csv": groups,
        "premium.csv": pd.DataFrame([c.row() for c in checks]),
        "premium_coefficients.csv": checks[0].coefficients,
        "guideline_comparison.csv": guideline,
        "flat_costs.csv": breakdown,
        "flat_vs_hostel.csv": comparison,
        "calculator_start.csv": pd.DataFrame(
            [starting_values(s, listings, raw["vacancies"], *sources) for s in SOCIETIES]
        ),
        "furnishing_rents.csv": rents_by_furnishing(listings, *sources),
        "distance_groups.csv": distance_groups,
        "typical_flat.csv": pd.DataFrame([flat]),
    }
    for name, table in outputs.items():
        if table is None:  # no regression ran, so an old file mustn't stay behind
            (args.output / name).unlink(missing_ok=True)
        else:
            table.to_csv(args.output / name, index=False, encoding="utf-8")
    text = write_report(
        listings, groups, checks, distance, distance_groups, guideline, costs, comparison, values, flat
    )
    if args.synthetic:
        text = "**SYNTHETIC test data. These are not results.**\n\n" + text
    (args.output / "results.md").write_text(text, encoding="utf-8")
    print(text)
    print(f"Files written to {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
