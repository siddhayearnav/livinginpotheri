"""Tests for the cleaner. Every record made here is SYNTHETIC and lives in memory or a temporary folder."""

import pandas as pd
import pytest

from flatorhostel import fetch_osm
from flatorhostel.check_data import check_file
from flatorhostel.clean import clean_listings, clean_survey, distance_km, main, outside_usual_range
from flatorhostel.fetch_osm import to_table
from flatorhostel.schema import FILES, SURVEY_QUESTIONS

from .test_check_data import LISTING


def empty(name):
    return pd.DataFrame(columns=[c.name for c in FILES[name]])


def cleaned(*changes, points=None, societies=None):
    """Clean SYNTHETIC listings that differ from the standard one only by `changes`."""
    rows = [LISTING | {"listing_id": f"SYNTHETIC-{i}"} | c for i, c in enumerate(changes, 1)]
    points = empty("osm_points.csv") if points is None else points
    societies = empty("society_points.csv") if societies is None else societies
    return clean_listings(pd.DataFrame(rows), points, societies)


ANSWERS = {
    "consent": "Yes",
    "stay_type": "A rented flat or house",
    "locality": "Potheri",
    "flatmate_answered": "No",
    "bhk": "2 BHK",
    "furnishing": "Semi-furnished",
    "people": "4",
    "rent_monthly_inr": "20000",
    "food_monthly_inr": "3000",
}


def survey(*changes):
    """Clean SYNTHETIC form answers that differ from ANSWERS only by `changes`."""
    rows = []
    for change in changes:
        row = {"Timestamp": "SYNTHETIC"}
        row |= {title: (ANSWERS | change).get(c.name, "") for title, c in SURVEY_QUESTIONS}
        rows.append(row)
    return clean_survey(pd.DataFrame(rows))


def test_an_exact_repeat_is_removed_and_the_earliest_kept():
    kept, dropped = cleaned({"date_logged": "02-02-2026"}, {"date_logged": "2026-02-01"})
    assert list(kept["listing_id"]) == ["SYNTHETIC-2"]
    assert list(dropped["reason"]) == ["same listing as SYNTHETIC-2"]


@pytest.mark.parametrize(
    "change", [{"area_sqft": "901"}, {"furnishing": "furnished"}, {"society": "SYNTHETIC B"}]
)
def test_different_flats_at_one_rent_are_both_kept(change):
    kept, dropped = cleaned({}, change)
    assert len(kept) == 2 and dropped.empty
    assert (kept["possible_duplicate_of"] == "").all()


@pytest.mark.parametrize("change", [{"area_sqft": ""}, {"society": ""}, {"deposit_inr": ""}])
def test_a_repeat_with_a_missing_detail_is_only_marked(change):
    kept, dropped = cleaned({}, change)
    assert dropped.empty
    assert list(kept["possible_duplicate_of"]) == ["", "SYNTHETIC-1"]


def test_outliers_are_flagged_but_kept():
    rents = [{"rent_monthly_inr": r, "society": f"SYNTHETIC {r}"} for r in
             ("10000", "10500", "11000", "11500", "12000", "90000")]
    kept, _ = cleaned(*rents)
    assert len(kept) == 6
    assert list(kept.loc[kept["outlier_reason"] != "", "rent_monthly_inr"]) == [90000]


def test_small_groups_are_never_flagged():
    assert not outside_usual_range(pd.Series([1.0, 1.0, 1.0, 99.0])).any()


@pytest.mark.parametrize(
    ("included", "amount", "total"),
    [("yes", "", 11111), ("no", "1111", 12222), ("not stated", "", None)],
)
def test_unknown_maintenance_is_not_treated_as_zero(included, amount, total):
    kept, _ = cleaned({"maintenance_included": included, "maintenance_monthly_inr": amount})
    result = kept["rent_plus_maintenance_inr"][0]
    assert pd.isna(result) if total is None else result == total


@pytest.mark.parametrize(
    ("tenants", "answer"),
    [("any", "yes"), ("bachelors", "yes"), ("family only", "no"), ("company only", "no"),
     ("not stated", "not stated")],
)
def test_flats_students_cannot_rent_are_marked(tenants, answer):
    kept, _ = cleaned({"tenants_allowed": tenants})
    assert kept["students_can_rent"][0] == answer


def test_listing_links_do_not_leave_the_raw_folder():
    kept, dropped = cleaned({}, {})
    assert "listing_ref" not in kept and "listing_ref" not in dropped


def test_distance_matches_a_known_length():
    # One degree of latitude is about 111.2 km everywhere.
    assert distance_km(12, 80, 13, 80) == pytest.approx(111.2, abs=0.1)


def test_blank_distances_come_from_the_nearest_point():
    points = pd.DataFrame(
        {"category": ["railway_station"] * 2, "lat": ["12.80", "12.90"], "lon": ["80.0", "80.0"]}
    )
    societies = pd.DataFrame({"society": ["synthetic"], "lat": ["12.81"], "lon": ["80.0"]})
    blank = {"dist_station_km": "", "dist_campus_km": ""}
    kept, _ = cleaned(blank, {"rent_monthly_inr": "9999"}, blank | {"society": ""},
                      points=points, societies=societies)
    table = kept.set_index("listing_id")
    assert table["dist_station_km"]["SYNTHETIC-1"] == pytest.approx(1.11, abs=0.01)
    assert table["dist_station_km"]["SYNTHETIC-2"] == 0.5  # measured by hand, so kept
    assert pd.isna(table["dist_station_km"]["SYNTHETIC-3"])  # no society, so not guessed
    assert table["dist_campus_km"].isna().sum() == 2  # no gate on the map, so not guessed


def test_a_flat_counts_once_but_every_student_counts():
    flats, students, aside = survey({}, {"flatmate_answered": "Yes", "food_monthly_inr": "4000"})
    assert len(flats) == 1 and len(students) == 2 and aside.empty
    assert flats["rent_per_person_inr"][0] == 5000
    assert flats["rent_type"][0] == "actual"
    assert (flats["bhk"][0], flats["furnishing"][0]) == ("2", "semi-furnished")


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"consent": "No"}, "no consent"),
        ({"stay_type": "SRM hostel"}, "doesn't live in a rented flat"),
        ({"locality": "Somewhere else"}, "outside the four areas"),
        ({"rent_monthly_inr": "about 20k"}, "unusable answer: rent_monthly_inr"),
    ],
)
def test_unusable_forms_are_set_aside_without_their_answers(change, reason):
    flats, students, aside = survey(change)
    assert flats.empty and students.empty
    assert aside.to_dict("records") == [{"form_row": 2, "reason": reason}]


def test_the_same_form_sent_twice_counts_once():
    flats, _, aside = survey({}, {})
    assert len(flats) == 1
    assert list(aside["reason"]) == ["every answer matches an earlier form"]


def test_no_timestamps_leave_the_raw_folder():
    flats, students, aside = survey({})
    assert not any("Timestamp" in table for table in (flats, students, aside))


def test_map_answers_become_rows():
    answer = {"elements": [
        {"type": "node", "id": 1, "lat": 12.8, "lon": 80.0, "tags": {"railway": "station", "name": "SYNTHETIC"}},
        {"type": "way", "id": 2, "center": {"lat": 12.8, "lon": 80.0}, "tags": {"shop": "bakery"}},
        {"type": "node", "id": 3, "lat": 12.8, "lon": 80.0, "tags": {"barrier": "gate"}},
        {"type": "node", "id": 4, "lat": 12.8, "lon": 80.0, "tags": {"tourism": "hotel"}},
        {"type": "way", "id": 2, "center": {"lat": 12.8, "lon": 80.0}, "tags": {"shop": "bakery"}},
    ]}
    table = to_table(answer, "2026-01-31")
    assert sorted(table["category"]) == ["campus_gate", "railway_station", "shop"]


def test_a_new_download_keeps_points_typed_by_hand(tmp_path, monkeypatch):
    path = tmp_path / "osm_points.csv"
    gate = {"osm_type": "manual", "category": "campus_gate", "name": "SYNTHETIC gate",
            "lat": "12.8", "lon": "80.0", "date_fetched": "2026-01-31"}
    old = {"osm_type": "node", "osm_id": "9", "category": "shop"}
    pd.concat([empty("osm_points.csv"), pd.DataFrame([gate, old])]).to_csv(path, index=False)
    station = {"type": "node", "id": 1, "lat": 12.8, "lon": 80.0, "tags": {"railway": "halt"}}
    monkeypatch.setattr(fetch_osm, "download", lambda: {"elements": [station]})
    assert fetch_osm.main(["--output", str(path)]) == 0
    table, problems = check_file(path)
    assert problems == []
    assert list(table["category"]) == ["campus_gate", "railway_station"]


def test_a_failed_download_changes_nothing(tmp_path, monkeypatch):
    path = tmp_path / "osm_points.csv"
    path.write_text("unchanged")
    monkeypatch.setattr(fetch_osm, "download", lambda: {"elements": [], "remark": "timed out"})
    assert fetch_osm.main(["--output", str(path)]) == 1
    assert path.read_text() == "unchanged"


def synthetic_folder(path, **changes):
    for name in FILES:
        empty(name).to_csv(path / name, index=False)
    pd.DataFrame([LISTING | changes]).to_csv(path / "listings.csv", index=False)
    return ["--folder", str(path), "--output", str(path / "out")]


def test_the_whole_run_writes_its_files(tmp_path):
    assert main([*synthetic_folder(tmp_path), "--synthetic"]) == 0
    assert {p.name for p in (tmp_path / "out").iterdir()} == {
        "asking_rents.csv", "removed_duplicates.csv", "actual_rents.csv",
        "student_costs.csv", "forms_set_aside.csv", "cleaning_report.md",
    }


def test_known_flats_join_actual_rents_not_listings(tmp_path):
    arguments = synthetic_folder(tmp_path)
    flat = {"flat_id": "SYNTHETIC-1", "date_logged": "2026-01-31", "source": "SYNTHETIC",
            "locality": "Potheri", "bhk": "3", "furnishing": "furnished", "people": "4",
            "rent_monthly_inr": "20000", "data_label": "SYNTHETIC"}
    pd.concat([empty("known_flats.csv"), pd.DataFrame([flat])]).to_csv(
        tmp_path / "known_flats.csv", index=False
    )
    assert main([*arguments, "--synthetic"]) == 0
    actual = pd.read_csv(tmp_path / "out" / "actual_rents.csv")
    assert list(actual["rent_per_person_inr"]) == [5000]
    assert list(actual["rent_type"]) == ["actual"]
    assert len(pd.read_csv(tmp_path / "out" / "asking_rents.csv")) == 1


def test_abode_flats_share_one_layout_and_keep_the_advertised_bhk():
    kept, _ = cleaned({"society": "Abode Valley", "bhk": "3"}, {"bhk": "3"})
    assert list(kept["bhk"]) == ["2.75", "3"]
    assert list(kept["bhk_rooms"]) == [2.75, 3]
    assert list(kept["bhk_advertised"]) == ["3", "3"]


def test_synthetic_rows_stop_a_real_run(tmp_path, capsys):
    assert main(synthetic_folder(tmp_path)) == 1
    assert "only takes REAL" in capsys.readouterr().out
    assert not (tmp_path / "out").exists()


def test_synthetic_data_cannot_be_written_to_the_results_folder(tmp_path):
    with pytest.raises(SystemExit):
        main(["--folder", str(tmp_path), "--synthetic"])


def test_a_mistake_in_the_listings_stops_the_run(tmp_path, capsys):
    arguments = synthetic_folder(tmp_path, rent_monthly_inr="11,111")
    assert main([*arguments, "--synthetic"]) == 1
    assert "digits only" in capsys.readouterr().out
