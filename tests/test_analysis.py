"""Tests for the analysis. Every record made here is SYNTHETIC and lives in memory or a temporary folder."""

import shutil

import numpy as np
import pandas as pd
import pytest

from flatorhostel import analyse, clean
from flatorhostel.check_data import ROOT
from flatorhostel.costs import FlatCost, assumption_values, compare, flat_cost, place_cost, verdict
from flatorhostel.premium import (
    distance_model, fit_premium, guideline_comparison, rent_groups, typical_flat,
)
from flatorhostel.schema import FILES

from .test_check_data import LISTING

PREMIUM = 0.25


def market(per_zone=60, noise=0.05, premium=PREMIUM):
    """SYNTHETIC cleaned listings whose near-campus premium is known."""
    random = np.random.default_rng(1)
    n = 2 * per_zone
    table = pd.DataFrame({"listing_id": [f"SYNTHETIC-{i}" for i in range(n)]})
    table["zone"] = ["near", "comparison"] * per_zone
    table["locality"] = table["zone"].map({"near": "Potheri", "comparison": "Urapakkam"})
    table["society"] = ""
    table["bhk_rooms"] = random.choice([1, 2, 3], n)
    table["bhk"] = table["bhk_rooms"].astype(str)
    table["area_sqft"] = 450 * table["bhk_rooms"] + random.uniform(0, 300, n)
    table["furnishing"] = random.choice(["unfurnished", "semi-furnished", "furnished"], n)
    table["dist_station_km"] = random.uniform(0.2, 4, n)
    table["dist_campus_km"] = random.uniform(0.2, 9, n).round(2)
    log_rent = (
        6 + 0.5 * np.log(table["area_sqft"]) + 0.1 * table["bhk_rooms"]
        + np.log(1 + premium) * (table["zone"] == "near")
        + table["furnishing"].map({"unfurnished": 0, "semi-furnished": 0.1, "furnished": 0.3})
        + random.normal(0, noise, n)
    )
    table["rent_monthly_inr"] = np.exp(log_rent)
    return table


def test_regression_recovers_a_known_premium():
    table = market()
    result = fit_premium(table, typical_flat(table))
    assert result.percent == pytest.approx(25, abs=4)
    assert result.percent_low < 25 < result.percent_high
    assert result.rupees == pytest.approx(result.comparison_rent * result.percent / 100)
    assert result.rupees_low < result.rupees < result.rupees_high
    assert (result.n_near, result.n_comparison) == (60, 60)


def test_station_distance_is_used_when_both_zones_have_it():
    table = market()
    assert fit_premium(table, typical_flat(table), station=True).percent == pytest.approx(25, abs=4)


@pytest.mark.parametrize("usable, runs", [(29, False), (30, True)])
def test_regression_needs_30_usable_listings_in_each_zone(usable, runs):
    table = market()
    near = table.index[table["zone"] == "near"]
    table.loc[near[usable:], "area_sqft"] = np.nan  # listed, but not usable
    result = fit_premium(table, typical_flat(table))
    assert (result.reason_not_run == "") is runs
    assert np.isnan(result.percent) is not runs
    assert result.n_near == usable


def test_flats_in_one_complex_count_as_related():
    table = market(noise=0.2)
    alone = fit_premium(table, typical_flat(table))
    repeated = pd.concat([table.assign(society="SYNTHETIC " + table["listing_id"])] * 3)
    together = fit_premium(repeated, typical_flat(table))
    # Three copies of each flat hold no new evidence, so the range must not shrink much.
    assert together.percent_high - together.percent_low > 0.9 * (alone.percent_high - alone.percent_low)


def test_small_groups_are_hidden_but_counted():
    table = pd.DataFrame({"locality": ["A"] * 5 + ["B"] * 4, "rent_monthly_inr": range(1, 10)})
    groups = rent_groups(table, ["locality"]).set_index("locality")
    assert groups.loc["A", "median"] == 3
    assert groups.loc["B", "n"] == 4
    assert groups.loc["B", ["median", "lowest", "highest"]].isna().all()


def test_distance_line_needs_enough_places():
    table = market()
    assert "percent_per_km" in distance_model(table)
    few = table.assign(dist_campus_km=np.where(table["zone"] == "near", 1.0, 5.0))
    assert "different distances" in distance_model(few)["reason_not_run"]
    assert "30 usable" in distance_model(table.head(40))["reason_not_run"]


def test_guideline_comparison():
    listings = pd.DataFrame({"locality": ["Potheri"] * 5, "rent_per_sqft_inr": [20.0] * 5})
    streets = pd.DataFrame({"locality": ["Potheri"] * 5, "value_per_sqft_inr": ["2400"] * 5})
    row = guideline_comparison(listings, streets).iloc[0]
    assert row["year_rent_percent_of_value"] == pytest.approx(10)  # 20 x 12 / 2400
    none = guideline_comparison(listings, streets.head(4)).iloc[0]
    assert pd.isna(none["year_rent_percent_of_value"]) and none["n_streets"] == 4


VALUES = {
    "months_compared": 10, "rent_months_per_year": 12, "deposit_interest_rate": 6,
    "deposit_months_of_rent": 6, "campus_days_per_month": 20, "people_estancia": 4,
}


def costs(society="Estancia", travel="auto", rows=5, bills=True, rent_months=None, **change):
    listing = {
        "society": society, "bhk": "3", "students_can_rent": "yes", "rent_monthly_inr": 40000.0,
        "rent_plus_maintenance_inr": 41000.0, "deposit_inr": np.nan,
    }
    listings = pd.DataFrame([listing | change] * rows)
    living = pd.DataFrame(
        [("Estancia", "cook", "1000", "2000", "whole flat"), ("Estancia", "groceries", "3000", "3000", "one person"),
         ("Estancia", "maid", "2000", "2000", "whole flat"), ("all societies", "wifi", "1000", "1000", "whole flat"),
         ("all societies", "water and gas", "600", "600", "whole flat"), ("all societies", "petrol", "1500", "1700", "one person")],
        columns=["society", "item", "cost_low_inr", "cost_high_inr", "cost_covers"],
    )
    fares = pd.DataFrame(
        [("Estancia", "100", "120", "one way", "whole vehicle")],
        columns=["society", "fare_low_inr", "fare_high_inr", "trip", "fare_covers"],
    )
    bill = pd.DataFrame(
        [("Estancia", "4000", "8000", "2")], columns=["society", "lowest_bill_inr", "highest_bill_inr", "months_per_bill"]
    )
    return flat_cost(society, "3", listings, living, fares, bill if bills else bill.head(0), VALUES, travel, rent_months)


def test_yearly_cost_adds_up():
    cost = costs()
    # Rent 480,000 + maintenance 12,000 + 6% of a 240,000 deposit + cook, maid, Wi-Fi, water
    # and gas for 10 months + electricity at 2,000 to 4,000 a month.
    low = 480000 + 12000 + 14400 + 10000 + 20000 + 10000 + 6000 + 20000
    assert sum(v[0] for v in cost.shared.values()) == pytest.approx(low)
    assert sum(v[1] for v in cost.shared.values()) == pytest.approx(low + 10000 + 20000)
    assert cost.personal == {"groceries": (30000, 30000), "autos": (40000, 48000)}
    assert cost.per_person(4)[0] == pytest.approx(low / 4 + 70000)
    assert cost.people == 4 and cost.missing == []


def test_same_months_changes_only_rent_maintenance_and_interest():
    year, same = costs(), costs(rent_months=10)
    changed = {item for item in year.shared if year.shared[item] != same.shared[item]}
    assert changed == {"rent", "maintenance", "interest lost on deposit"}
    assert same.shared["rent"] == (400000, 400000)
    assert same.shared["interest lost on deposit"][0] == pytest.approx(12000)
    assert same.personal == year.personal


def test_petrol_replaces_autos():
    assert costs(travel="petrol").personal == {"groceries": (30000, 30000), "petrol": (15000, 17000)}


def test_missing_costs_are_named_and_never_zero():
    assert costs(bills=False).missing == ["electricity"]
    other = costs(society="DCC Aishwarya")
    assert other.missing == ["cook", "groceries", "maid", "electricity", "autos"]
    assert other.people is None


def test_too_few_listings_or_closed_to_students_gives_no_cost():
    assert costs(rows=4) is None
    assert costs(students_can_rent="no") is None


def test_one_place_rent_is_not_divided():
    places = pd.DataFrame(
        [{"society": "Estancia", "rent_per_person_inr": "8000", "deposit_per_person_inr": "30000"}] * 5
    )
    nothing = pd.DataFrame(columns=["society", "item"])
    cost = place_cost("Estancia", places, nothing, nothing.assign(fare_covers=""), nothing, VALUES)
    assert cost.personal["rent"] == (96000, 96000)
    assert cost.per_person(2) == cost.per_person(6)
    assert cost.break_even(200000) == (None, None)


def simple(shared, own, missing=(), people=4):
    cost = FlatCost("SYNTHETIC", "3", 3, 5, 1, 1, 1, 1, people, "auto", 12)
    cost.shared["rent"], cost.personal["food"] = shared, own
    cost.missing = list(missing)
    return cost


@pytest.mark.parametrize("hostel", [110000, 150000, 151000, 200000])
def test_break_even_is_the_smallest_number_that_works(hostel):
    cost = simple((400000, 500000), (50000, 60000))
    for i, people in enumerate(cost.break_even(hostel)):
        assert cost.per_person(people)[i] <= hostel
        assert people == 1 or cost.per_person(people - 1)[i] > hostel


def test_break_even_can_be_impossible():
    assert simple((400000, 500000), (50000, 60000)).break_even(60000) == (40, None)


def test_verdict_never_calls_a_flat_cheaper_with_a_cost_missing():
    assert verdict((90, 95), 100, []) == "flat costs less"
    assert verdict((90, 110), 100, []) == "depends on your bills"
    assert verdict((101, 110), 100, ["electricity"]) == "flat costs more"
    assert verdict((90, 95), 100, ["electricity"]) == "depends on the missing costs"


def test_compare_shows_no_upper_number_when_a_cost_is_missing():
    room = {
        "student_group": "SYNTHETIC", "hostel": "SYNTHETIC", "ac": "no", "washroom": "common",
        "sharing_min": "3", "sharing_max": "3", "on_campus": "yes", "total_inr": "150000",
    }
    row = compare(simple((400000, 400000), (50000, 50000), ["electricity"]), pd.DataFrame([room]), 10).iloc[0]
    assert row["people_needed_low_cost"] == 4 and row["people_needed_high_cost"] is None
    assert row["left_for_missing_per_month_inr"] == 0


def test_blank_assumptions_stop_the_run():
    with pytest.raises(ValueError, match="months_compared"):
        assumption_values(pd.DataFrame({"name": ["months_compared"], "value": [""]}))


def synthetic_run(tmp_path, listings=2):
    raw, processed, results = (tmp_path / n for n in ("raw", "processed", "results"))
    shutil.copytree(ROOT / "data" / "templates", raw)
    rows = [LISTING | {"listing_id": f"SYNTHETIC-{i}", "rent_monthly_inr": str(20000 + i)} for i in range(listings)]
    pd.DataFrame(rows).to_csv(raw / "listings.csv", index=False)
    values = pd.read_csv(raw / "assumptions.csv", dtype=str)
    values.assign(value="10").to_csv(raw / "assumptions.csv", index=False)
    assert clean.main(["--folder", str(raw), "--output", str(processed), "--synthetic"]) == 0
    return ["--raw", str(raw), "--processed", str(processed), "--output", str(results)], results


def test_small_sample_reports_no_premium_and_drops_old_files(tmp_path):
    arguments, results = synthetic_run(tmp_path)
    results.mkdir()
    (results / "premium_coefficients.csv").write_text("SYNTHETIC")
    assert analyse.main([*arguments, "--synthetic"]) == 0
    text = (results / "results.md").read_text(encoding="utf-8")
    assert "SYNTHETIC test data" in text and "Not estimated" in text and "higher rent" not in text
    assert not (results / "premium_coefficients.csv").exists()


def test_synthetic_rows_never_reach_real_results(tmp_path):
    arguments, results = synthetic_run(tmp_path)
    assert analyse.main(arguments) == 1
    assert not results.exists()
    with pytest.raises(SystemExit):
        analyse.main(["--synthetic"])


def test_unchecked_hostel_fees_stay_out(tmp_path):
    arguments, results = synthetic_run(tmp_path, listings=6)
    raw = tmp_path / "raw"
    listings = pd.read_csv(raw / "listings.csv", dtype=str, keep_default_na=False)
    listings.assign(society="Estancia", bhk="3").to_csv(raw / "listings.csv", index=False)
    assert clean.main(["--folder", str(raw), "--output", str(tmp_path / "processed"), "--synthetic"]) == 0
    fee = {c.name: "" for c in FILES["hostel_fees.csv"]} | {
        "academic_year": "2026-27", "student_group": "SYNTHETIC", "on_campus": "yes", "ac": "no",
        "washroom": "common", "sharing_min": "3", "sharing_max": "3", "hostel_fee_inr": "50000",
        "mess_fee_inr": "70000", "total_inr": "120000", "source_url": "https://example.org/SYNTHETIC.pdf",
    }
    rows = [fee | {"hostel": "Checked", "checked_against_pdf": "yes"},
            fee | {"hostel": "Unchecked", "checked_against_pdf": "no"}]
    pd.DataFrame(rows).to_csv(raw / "hostel_fees.csv", index=False)
    assert analyse.main([*arguments, "--synthetic"]) == 0
    assert set(pd.read_csv(results / "flat_vs_hostel.csv")["hostel"]) == {"Checked"}
