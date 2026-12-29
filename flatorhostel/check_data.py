"""Check that the CSVs are filled in correctly. It reads files and changes nothing.

Run from the project folder:
    python -m flatorhostel.check_data
"""

import argparse
import re
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

from .schema import FILES, LOCALITY_ZONES, MIN_GROUP_SIZE, MIN_ZONE_SIZE, Column

ROOT = Path(__file__).resolve().parent.parent
SQFT_PER_SQM = 10.764

# Excel in India rewrites 2026-01-31 as 31-01-2026 when it saves, so both the
# year-first and day-first forms are accepted. Month-first is never assumed.
DATE_FORMATS = ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y")

# Ten digits starting 6 to 9, optionally split by spaces or hyphens. Links are
# removed first, because listing links often hold long numbers.
PHONE = re.compile(r"(?<!\d)[6-9](?:[ -]?\d){9}(?!\d)")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.\w+")
LINK = re.compile(r"https?://\S+")


def read_csv(path: Path) -> pd.DataFrame:
    """Read every cell as text, so nothing is silently converted."""
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")


def parse_date(text: str) -> datetime | None:
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def cell_problem(value: str, column: Column) -> str | None:
    """Say what is wrong with one cell, or return None if it is fine."""
    value = value.strip()
    if not value:
        return "is empty" if column.required else None
    if column.allowed and value not in column.allowed:
        return f"is '{value}'. Use one of: {', '.join(column.allowed)}"
    if column.kind == "date":
        date = parse_date(value)
        if date is None:
            return f"is '{value}'. Write dates like 2026-01-31"
        if date > datetime.now():
            return f"is '{value}', which is in the future"
    if column.kind in ("number", "integer"):
        if not re.fullmatch(r"-?\d+(\.\d+)?", value):
            return f"is '{value}'. Use digits only, with no commas or Rs"
        number = float(value)
        if column.kind == "integer" and not number.is_integer():
            return f"is '{value}'. Use a whole number"
        if column.low is not None and number < column.low:
            return f"is {value}, below the lowest accepted value of {column.low:g}"
        if column.high is not None and number > column.high:
            return f"is {value}, above the highest accepted value of {column.high:g}"
    return None


def row_problems(file_name: str, row: dict[str, str], synthetic: bool) -> list[str]:
    """Checks that need more than one cell, or that apply to every cell."""
    problems = []
    for name, value in row.items():
        text = LINK.sub("", value)
        # osm_id is a public map number and can look like a phone number.
        if name != "osm_id" and (PHONE.search(text) or EMAIL.search(text)):
            problems.append(f"{name} looks like it holds a phone number or email. Remove it")

    if "data_label" in row:
        wanted = "SYNTHETIC" if synthetic else "REAL"
        if row["data_label"] in ("REAL", "SYNTHETIC") and row["data_label"] != wanted:
            problems.append(f"data_label is {row['data_label']}, but this folder only takes {wanted}")

    if file_name == "listings.csv":
        if row["maintenance_included"] == "no" and not row["maintenance_monthly_inr"].strip():
            problems.append(
                "maintenance_included is 'no' but no amount is given. "
                "Add the amount, or write 'not stated'"
            )

    ranges = {
        "travel_fares.csv": ("fare_low_inr", "fare_high_inr"),
        "living_costs.csv": ("cost_low_inr", "cost_high_inr"),
        "electricity_bills.csv": ("lowest_bill_inr", "highest_bill_inr"),
        "hostel_fees.csv": ("sharing_min", "sharing_max"),
    }
    if file_name in ranges:
        low, high = ranges[file_name]
        if float(row[low]) > float(row[high]):
            problems.append(f"{low} is larger than {high}")

    if file_name == "hostel_fees.csv":
        hostel, mess, total = (
            float(row[c]) for c in ("hostel_fee_inr", "mess_fee_inr", "total_inr")
        )
        if hostel + mess != total:
            problems.append(f"hostel fee plus mess fee is {hostel + mess:g}, but total_inr is {total:g}")

    if file_name == "guideline_values.csv" and row["value_per_sqm_inr"].strip():
        expected = float(row["value_per_sqft_inr"]) * SQFT_PER_SQM
        if abs(float(row["value_per_sqm_inr"]) - expected) > 0.05 * expected:
            problems.append(
                "the per sq ft and per sq m values disagree. "
                f"1 sq m is {SQFT_PER_SQM} sq ft, so expected about {expected:.0f} per sq m"
            )
    return problems


def check_file(path: Path, synthetic: bool = False) -> tuple[pd.DataFrame | None, list[str]]:
    """Return the table, or None if it can't be read, and its problems."""
    columns = FILES[path.name]
    if not path.exists():
        return None, [f"file is missing. Copy it from data/templates/{path.name}"]
    try:
        table = read_csv(path)
    except UnicodeDecodeError:
        return None, ["file has the wrong encoding. In Excel, save as 'CSV UTF-8'"]
    except (pd.errors.ParserError, pd.errors.EmptyDataError) as error:
        return None, [f"file can't be read as a CSV: {error}"]

    expected = [c.name for c in columns]
    missing = [name for name in expected if name not in table.columns]
    extra = [name for name in table.columns if name not in expected]
    problems = [f"column is missing: {name}" for name in missing]
    problems += [f"column is not expected: {name}" for name in extra]
    if problems:
        return None, problems

    for index, row in enumerate(table.to_dict("records")):
        line = f"row {index + 2}"  # row 1 is the header, as in Excel
        cell_errors = [
            f"{line}: {c.name} {problem}"
            for c in columns
            if (problem := cell_problem(row[c.name], c))
        ]
        problems += cell_errors
        # Sums are only safe to do once every cell has passed.
        if not cell_errors:
            problems += [f"{line}: {p}" for p in row_problems(path.name, row, synthetic)]

    id_column = expected[0]
    if id_column in ("listing_id", "vacancy_id", "flat_id", "society"):
        repeated = table.loc[table[id_column].duplicated(), id_column]
        problems += [f"{id_column} {i} is used more than once" for i in repeated.unique()]
    return table, problems


def progress(tables: dict[str, pd.DataFrame]) -> list[str]:
    """Count records against the project's minimum sample sizes."""
    lines = []
    if "listings.csv" in tables:
        counts = tables["listings.csv"]["locality"].value_counts()
        for zone in ("near", "comparison"):
            n = sum(int(counts.get(p, 0)) for p, z in LOCALITY_ZONES.items() if z == zone)
            lines.append(f"Listings, {zone} zone: {n} of {MIN_ZONE_SIZE} needed for the regression")
        for place in LOCALITY_ZONES:
            n = int(counts.get(place, 0))
            status = "" if n >= MIN_GROUP_SIZE else f" (hidden until it has {MIN_GROUP_SIZE})"
            lines.append(f"  {place}: {n}{status}")
    if "hostel_fees.csv" in tables:
        fees = tables["hostel_fees.csv"]
        checked = int((fees["checked_against_pdf"] == "yes").sum())
        lines.append(f"Hostel fee rows checked against the PDF: {checked} of {len(fees)}")
    if "assumptions.csv" in tables:
        table = tables["assumptions.csv"]
        blank = table.loc[table["value"].str.strip() == "", "name"]
        if len(blank):
            lines.append(f"Assumptions still blank: {', '.join(blank)}")
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check the project's CSV files.")
    parser.add_argument("--folder", type=Path, default=ROOT / "data" / "raw")
    parser.add_argument(
        "--synthetic", action="store_true", help="the folder holds SYNTHETIC test data"
    )
    args = parser.parse_args(argv)

    tables, total = {}, 0
    print(f"Checking {args.folder}\n")
    for name in FILES:
        table, problems = check_file(args.folder / name, args.synthetic)
        total += len(problems)
        rows = "not read" if table is None else f"{len(table)} rows"
        print(f"{'FIX' if problems else 'OK '}  {name} ({rows})")
        for problem in problems:
            print(f"       {problem}")
        if table is not None:
            tables[name] = table

    print("\nProgress")
    for line in progress(tables):
        print(f"  {line}")
    print(f"\n{total} problem(s) to fix." if total else "\nNo problems found.")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
