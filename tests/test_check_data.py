"""Tests for the data checker. Every record made here is SYNTHETIC and lives in a temporary folder."""

import csv
from datetime import datetime, timedelta

import pytest

from flatorhostel.check_data import ROOT, check_file, main, read_csv
from flatorhostel.schema import FILES, SURVEY_QUESTIONS

LISTING = {
    "listing_id": "SYNTHETIC-1",
    "date_logged": "2026-01-31",
    "source": "SYNTHETIC",
    "listing_ref": "https://example.com/9876543210",
    "locality": "Potheri",
    "society": "SYNTHETIC",
    "bhk": "2",
    "area_sqft": "900",
    "area_type": "built-up",
    "furnishing": "semi-furnished",
    "tenants_allowed": "any",
    "rent_monthly_inr": "11111",
    "maintenance_included": "no",
    "maintenance_monthly_inr": "1111",
    "deposit_inr": "55555",
    "dist_station_km": "0.5",
    "dist_campus_km": "0.7",
    "location_precision": "pin",
    "available_from": "",
    "data_label": "SYNTHETIC",
    "notes": "",
}
VACANCY = {
    "vacancy_id": "SYNTHETIC-1",
    "date_logged": "2026-01-31",
    "source": "SYNTHETIC",
    "locality": "Potheri",
    "society": "",
    "open_to": "any",
    "rent_per_person_inr": "1111",
    "deposit_per_person_inr": "",
    "available_from": "",
    "data_label": "SYNTHETIC",
    "notes": "",
}
FARE = {
    "date_logged": "2026-01-31",
    "source": "SYNTHETIC",
    "society": "SYNTHETIC",
    "mode": "auto",
    "fare_low_inr": "11",
    "fare_high_inr": "22",
    "trip": "round trip",
    "fare_covers": "not stated",
    "data_label": "SYNTHETIC",
    "notes": "",
}
LIVING_COST = {
    "date_logged": "2026-01-31",
    "source": "SYNTHETIC",
    "society": "SYNTHETIC",
    "item": "cook",
    "cost_low_inr": "111",
    "cost_high_inr": "222",
    "cost_covers": "not stated",
    "data_label": "SYNTHETIC",
    "notes": "",
}
BILL = {
    "date_logged": "2026-01-31",
    "source": "SYNTHETIC",
    "society": "SYNTHETIC",
    "lowest_bill_inr": "111",
    "highest_bill_inr": "222",
    "months_per_bill": "2",
    "people": "3",
    "data_label": "SYNTHETIC",
    "notes": "",
}
FEE = {
    "academic_year": "SYNTHETIC",
    "student_group": "SYNTHETIC",
    "hostel": "SYNTHETIC",
    "on_campus": "yes",
    "ac": "no",
    "washroom": "common",
    "sharing_min": "4",
    "sharing_max": "5",
    "hostel_fee_inr": "100",
    "mess_fee_inr": "200",
    "total_inr": "300",
    "laundry_optional_inr": "",
    "source_url": "SYNTHETIC",
    "checked_against_pdf": "no",
}
GUIDELINE = {
    "date_looked_up": "2026-01-31",
    "locality": "Potheri",
    "sub_registrar_office": "SYNTHETIC",
    "registration_village": "SYNTHETIC",
    "street_or_area": "SYNTHETIC",
    "land_class": "SYNTHETIC",
    "value_per_sqft_inr": "100",
    "value_per_sqm_inr": "1076",
    "effective_date": "",
    "notes": "",
}


def problems_in(folder, name, *rows, synthetic=True):
    path = folder / name
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return check_file(path, synthetic)[1]


@pytest.mark.parametrize("name", FILES)
def test_templates_have_the_right_columns(name):
    table = read_csv(ROOT / "data" / "templates" / name)
    assert list(table.columns) == [column.name for column in FILES[name]]


@pytest.mark.parametrize(
    ("name", "row"),
    [
        ("listings.csv", LISTING),
        ("vacancies.csv", VACANCY),
        ("travel_fares.csv", FARE),
        ("living_costs.csv", LIVING_COST),
        ("electricity_bills.csv", BILL),
        ("hostel_fees.csv", FEE),
        ("guideline_values.csv", GUIDELINE),
    ],
)
def test_a_correct_row_passes(tmp_path, name, row):
    assert problems_in(tmp_path, name, row) == []


@pytest.mark.parametrize("text", ["2026-01-31", "31-01-2026", "31/01/2026"])
def test_excel_date_styles_are_accepted(tmp_path, text):
    assert problems_in(tmp_path, "listings.csv", LISTING | {"date_logged": text}) == []


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"locality": "Tambaram"}, "Use one of"),
        ({"rent_monthly_inr": "11,111"}, "digits only"),
        ({"rent_monthly_inr": ""}, "is empty"),
        ({"rent_monthly_inr": "5"}, "below the lowest"),
        ({"date_logged": "01/31/2026"}, "Write dates like"),
        ({"date_logged": f"{datetime.now() + timedelta(days=2):%Y-%m-%d}"}, "in the future"),
        ({"maintenance_monthly_inr": ""}, "no amount is given"),
        ({"notes": "call 98765 43210"}, "phone number"),
        ({"notes": "someone@example.com"}, "phone number or email"),
    ],
)
def test_listing_mistakes_are_reported(tmp_path, change, message):
    problems = problems_in(tmp_path, "listings.csv", LISTING | change)
    assert len(problems) == 1
    assert message in problems[0]


@pytest.mark.parametrize(("name", "row"), [("listings.csv", LISTING), ("vacancies.csv", VACANCY)])
def test_synthetic_rows_are_refused_in_real_data(tmp_path, name, row):
    problems = problems_in(tmp_path, name, row, synthetic=False)
    assert "only takes REAL" in problems[0]


def test_repeated_listing_ids_are_reported(tmp_path):
    assert "more than once" in problems_in(tmp_path, "listings.csv", LISTING, LISTING)[0]


@pytest.mark.parametrize(
    ("name", "row"),
    [
        ("travel_fares.csv", FARE | {"fare_low_inr": "33"}),
        ("living_costs.csv", LIVING_COST | {"cost_low_inr": "333"}),
        ("electricity_bills.csv", BILL | {"lowest_bill_inr": "333"}),
        ("hostel_fees.csv", FEE | {"sharing_min": "6"}),
    ],
)
def test_ranges_must_be_in_order(tmp_path, name, row):
    problems = problems_in(tmp_path, name, row)
    assert len(problems) == 1
    assert "is larger than" in problems[0]


def test_hostel_total_must_add_up(tmp_path):
    problems = problems_in(tmp_path, "hostel_fees.csv", FEE | {"total_inr": "301"})
    assert "but total_inr is 301" in problems[0]


def test_guideline_units_must_agree(tmp_path):
    problems = problems_in(tmp_path, "guideline_values.csv", GUIDELINE | {"value_per_sqm_inr": "100"})
    assert "disagree" in problems[0]


def test_a_renamed_column_is_reported(tmp_path):
    row = {("rent" if k == "rent_monthly_inr" else k): v for k, v in LISTING.items()}
    assert problems_in(tmp_path, "listings.csv", row) == [
        "column is missing: rent_monthly_inr",
        "column is not expected: rent",
    ]


def test_a_missing_file_fails_the_check(tmp_path):
    assert main(["--folder", str(tmp_path)]) == 1


@pytest.mark.parametrize("file_name", ["create_form.gs", "student_form.md"])
def test_form_wording_matches_the_schema(file_name):
    text = (ROOT / "form" / file_name).read_text(encoding="utf-8")
    for title, column in SURVEY_QUESTIONS:
        assert title in text
        for option in column.allowed:
            assert option in text


def test_a_form_export_can_be_read(tmp_path):
    row = {"Timestamp": "2026/01/31 8:00:00 PM GMT+5:30"}
    for title, column in SURVEY_QUESTIONS:
        row[title] = column.allowed[0] if column.allowed else f"{column.low:g}"
    assert problems_in(tmp_path, "survey_export.csv", row) == []
