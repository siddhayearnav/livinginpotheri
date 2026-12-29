"""Checks for what counts as a real entry. Every number here is SYNTHETIC."""

import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import checker  # noqa: E402

USUAL = {"Estancia": {"bhk": 3, "people": 6, "rent_flat": 67500, "deposit_flat": 390000, "electricity": 18750, "maid": 3750, "wifi": 1100,
                      "water and gas": 1250, "groceries": 3000, "cook": 1500, "fare": 110, "petrol": 1625}}
NOW = datetime(2027, 1, 10, 6, 30, tzinfo=UTC)  # noon in India


def entry(minutes=0, day=1, open=True, by_owner=False, visit=None, **costs):
    sent = NOW - timedelta(days=day, minutes=minutes)
    costs = {"society": "Estancia", "bhk": 3, "people": 6, "visit": visit or f"{day}-{minutes}", **costs}
    return {"sent": sent, "costs": costs, "open": open, "by_owner": by_owner}


def verdicts(*entries, now=NOW):
    entries = sorted(entries, key=lambda e: e["sent"], reverse=True)
    checker.check(entries, USUAL, now)
    return [(e["verdict"], e["why"]) for e in entries]


def test_real_looking_entries_count_after_midnight_in_india():
    late = entry(rent_flat=66000)
    late["sent"] = datetime(2027, 1, 9, 18, 29, tzinfo=UTC)  # 11:59 pm on the 9th in India
    early = {**entry(rent_flat=65000, visit="b"), "sent": datetime(2027, 1, 9, 18, 31, tzinfo=UTC)}  # 12:01 am on the 10th
    assert verdicts(late, early) == [("waits", ""), ("counts", "")]
    assert verdicts(late, early, now=NOW + timedelta(days=1)) == [("counts", ""), ("counts", "")]


@pytest.mark.parametrize("costs,why", [
    ({"rent_flat": 6000}, "rent looks wrong"), ({"rent_flat": "66000"}, "rent looks wrong"), ({"rent_flat": float("nan")}, "rent looks wrong"),
    ({"rent_flat": 10**400}, "rent looks wrong"), ({"rent_flat": 66000, "maid": 90000, "wifi": 1}, "costs look wrong"),
    ({"rent_flat": 66000, "people": 40}, "too many people"), ({"society": ["x"]}, "can't be read"),
])
def test_odd_entries_are_held(costs, why):
    assert verdicts(entry(**costs)) == [("held", why)]


def test_a_rush_pushing_one_way_is_held_but_a_busy_hour_is_not():
    assert verdicts(*[entry(14 * i, rent_flat=40000 + i) for i in range(5)]) == [("held", "many like it at once")] * 5
    assert verdicts(*[entry(i, rent_flat=90000 + i) for i in range(20)]) == [("held", "many like it at once")] * 20
    assert verdicts(*[entry(i, rent_flat=66000, groceries=5000 + i) for i in range(5)]) == [("held", "many like it at once")] * 5
    assert all(v == "counts" for v, _ in verdicts(*[entry(i / 2, rent_flat=60000 + 700 * i) for i in range(25)]))


def test_removing_some_of_a_rush_does_not_free_the_rest():
    assert verdicts(*[entry(i, rent_flat=90000 + i, open=i > 2) for i in range(5)])[3:] == [("held", "many like it at once")] * 2


def test_only_as_many_copies_as_people_in_the_flat():
    assert [v for v, _ in verdicts(*[entry(60 * i, rent_flat=66000) for i in range(8)])] == ["held"] * 2 + ["counts"] * 6


def test_a_correction_today_waits_like_everything_else():
    old, new = entry(rent_flat=60000, visit="same"), entry(day=0, rent_flat=66000, visit="same")
    assert verdicts(new, old) == [("waits", ""), ("counts", "")]
    assert verdicts(new, old, now=NOW + timedelta(days=1)) == [("counts", ""), ("out", "they sent a newer one")]


def test_the_owner_has_the_last_word():
    assert verdicts(entry(rent_flat=66000, people=40, by_owner=True)) == [("counts", "you counted it")]
    assert verdicts(entry(rent_flat=66000, by_owner=True, open=False)) == [("out", "you left it out")]
    assert verdicts(entry(day=0, rent_flat=66000, people=40, by_owner=True)) == [("waits", "you counted it")]
    assert verdicts(entry(rent_flat=130000, by_owner=True)) == [("counts", "you counted it")]
    assert verdicts(entry(rent_flat="x", by_owner=True)) == [("held", "rent looks wrong")]  # no number to count
