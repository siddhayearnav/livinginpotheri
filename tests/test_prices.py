"""Checks for what the site stores and what it makes of it. Every entry here is SYNTHETIC."""

import io
import json
from datetime import UTC, datetime, timedelta
from http.client import IncompleteRead, RemoteDisconnected
from urllib.error import URLError

import pytest

from server import github as store
from server import prices


class GitHub:
    """Stands in for the private repository."""

    def __init__(self):
        self.issues, self.works, self.private = [], True, True

    def __call__(self, request, timeout):
        if not self.works:
            raise URLError("offline")
        if request.data:
            self.issues.insert(0, {**json.loads(request.data), "state": "open", "created_at": datetime.now(UTC).isoformat()})
            return io.BytesIO(b"{}")
        page = int(request.full_url.rsplit("page=", 1)[1]) if "/issues?" in request.full_url else 0
        return io.BytesIO(json.dumps(self.issues[(page - 1) * 100:page * 100] if page else {"private": self.private}).encode())

    def add(self, society="Estancia", bhk=3, hours=None, **numbers):
        """An entry from yesterday or before, five hours apart from the last, unless `hours` says how long ago."""
        body = {"society": society, "bhk": bhk, "visit": f"visit {len(self.issues)}", **numbers}
        self.issues.insert(0, {"title": f"Costs: {society}", "body": f"```json\n{json.dumps(body)}\n```", "state": "open",
                               "created_at": (datetime.now(UTC) - timedelta(hours=24 + 5 * len(self.issues) if hours is None else hours)).isoformat()})
        self.issues.sort(key=lambda issue: issue["created_at"], reverse=True)


@pytest.fixture
def github(monkeypatch):
    stand_in = GitHub()
    monkeypatch.setattr(store, "urlopen", stand_in)
    monkeypatch.setenv("feedback_token", "made-up")
    monkeypatch.delenv("live_prices", raising=False)
    prices.shelf.update(next=0.0, read=False, entries=[])
    return stand_in


@pytest.fixture
def figures(github):
    """The rent the site would show for a society after whatever is stored."""

    def now():
        prices.shelf["next"] = 0.0
        return prices.today()[0]

    def read(item="rent_flat", society="Estancia"):
        return next(s[item] for s in now()["starts"] if s["society"] == society)

    read.furnishing = lambda level: next(r["rent_flat"] for r in now()["furnishing"] if (r["society"], r["furnishing"]) == ("Estancia", level))
    return read


def test_one_student_changes_nothing(github, figures):
    before = figures()
    github.add(rent_flat=60000)
    assert figures() == before == 67500


def test_fifteen_students_move_the_rent(github, figures):
    for rent in (62000, 63000, 64000, 65000, 65000, 66000, 66000) * 2:
        github.add(rent_flat=rent)
    assert figures() == 67500
    github.add(rent_flat=64000)
    assert 62000 < figures() < 67500


@pytest.mark.parametrize("wrong", [6000, 30000, 600000, 11250, 0, -5, "60000", True, float("nan")])
def test_a_wrong_rent_is_ignored(github, figures, wrong):
    """A 60,000 flat typed as 6,000 or 30,000, or one person's share typed as the whole flat."""
    for _ in range(16):
        github.add(rent_flat=64000)
    before = figures()
    for _ in range(20):
        github.add(rent_flat=wrong, electricity=9000)
    assert figures() == before and figures("electricity") == 18750


def test_a_believable_lie_hardly_moves_it(github, figures):
    for rent in (64000, 65000, 66000, 67000, 68000, 69000, 70000, 71000) * 2:
        github.add(rent_flat=rent)
    before = figures()
    github.add(rent_flat=40000)
    assert abs(figures() - before) <= 500


def test_many_lies_can_only_go_so_far(github, figures):
    for _ in range(300):
        github.add(rent_flat=40000)
    assert figures() == 60800  # a tenth below our own figure


def test_a_correction_replaces_the_first_try(github, figures):
    for _ in range(16):
        github.add(rent_flat=60000, visit="same visit")
    assert figures() == 67500


def test_another_size_leaves_the_flat_alone_but_counts_food(github, figures):
    for _ in range(16):
        github.add(bhk=2, rent_flat=45000, electricity=10000, groceries=4000)
    assert figures() == 67500 and figures("electricity") == 18750 and figures("groceries") > 3000


def test_visitors_fill_a_furnishing_level_we_had_no_rent_for(github, figures):
    assert figures.furnishing("semi") is None
    for rent in (50000, 52000, 54000, 55000, 56000) * 3:
        github.add(rent_flat=rent, furnishing="semi")
    assert figures.furnishing("semi") == 54000


def test_broken_entries_and_an_outage_do_no_harm(github, figures):
    for body in ("hello", "```json\n[1]\n```", '```json\n{"society": "Nowhere"}\n```', "```json\nnull\n```", None):
        github.issues.append({"title": "Costs: x", "body": body or "", "state": "open", "created_at": datetime.now(UTC).isoformat()})
    for _ in range(16):
        github.add(rent_flat=60000)
    shown = figures()
    github.works = False
    assert figures() == shown < 67500


def test_prices_stay_put_until_midnight(github, figures):
    for i in range(16):
        github.add(rent_flat=63000 + i, hours=0)
    assert figures() == 67500
    tomorrow = prices.midnight(datetime.now(UTC)) + timedelta(days=1, seconds=1)
    assert len(prices.fetch("made-up", prices.base(), tomorrow)) == 16


def test_entries_only_count_while_prices_are_live(github, figures, monkeypatch):
    for _ in range(16):
        github.add(rent_flat=60000)
    assert figures() < 67500
    monkeypatch.setenv("live_prices", "false")
    assert figures() == 67500


@pytest.mark.parametrize("problem", [RemoteDisconnected("gone"), IncompleteRead(b""), ConnectionResetError(), TimeoutError()])
def test_a_dropped_connection_keeps_the_last_prices(figures, monkeypatch, problem):
    def drop(*_, **__):
        raise problem

    assert figures() == 67500
    monkeypatch.setattr(store, "urlopen", drop)
    assert figures() == 67500
    prices.shelf.update(next=0.0, read=False)
    with pytest.raises(store.FAULTS):  # nothing was ever read, so the site keeps the figures it was built with
        prices.today()


def test_the_owner_has_the_last_word(github, figures):
    for i in range(15):
        github.add(rent_flat=63000 + i)
    assert figures() < 67500
    github.issues[0]["state"] = "closed"
    assert figures() == 67500
    github.add(rent_flat=120000 + 5000, society="Estancia", people=40)  # held for its rent
    assert figures() == 67500
    github.issues[0]["state"] = "open"
    assert figures() < 67500


def test_a_held_entry_counts_once_the_owner_says_so(github, figures):
    for i in range(14):
        github.add(rent_flat=63000 + i)
    github.add(rent_flat=63500, people=40)
    held = next(issue for issue in github.issues if '"people": 40' in issue["body"])
    assert figures() == 67500
    held["title"] += " (counted)"
    assert figures() < 67500



# ---- storing

SENT = {"society": "Estancia", "bhk": 3, "people": 6, "furnishing": None, "rent_flat": 66000, "visit": "0123456789ab"}


def test_a_good_entry_is_stored_as_numbers_only(github):
    assert prices.save(SENT | {"brokerage": 30000, "name": "someone", "maid": 99000, "wifi": 1000}) == "saved"
    kept = json.loads(github.issues[0]["body"].strip("`json\n"))
    assert kept == SENT | {"wifi": 1000}  # no brokerage, nothing we didn't ask for, nothing unbelievable
    assert github.issues[0]["title"] == "Costs: Estancia"


@pytest.mark.parametrize("wrong", [
    {"society": "Nowhere"}, {"society": ["Estancia"]}, {"bhk": 4}, {"bhk": "3"}, {"people": 0}, {"people": 16}, {"people": 2.5}, {"people": True}, {"furnishing": "gold"},
    {"rent_flat": 6000}, {"rent_flat": "66000"}, {"rent_flat": None}, {"rent_flat": float("nan")}, {"rent_flat": -1}, {"wifi": float("inf")}, {"visit": "```"}, {"visit": None},
])
def test_anything_else_is_refused(github, wrong):
    assert prices.save(SENT | wrong) == "refused" and not github.issues


def test_nothing_is_stored_in_a_public_place_or_without_a_key(github, monkeypatch):
    github.private = False
    assert prices.save(SENT) == "failed"
    github.private = True
    monkeypatch.setenv("feedback_token", "")
    assert prices.save(SENT) == "failed" and not github.issues and not prices.today()[0]["saving"]


def test_a_flood_stops_at_the_hourly_limit(github, monkeypatch):
    monkeypatch.setitem(store.PER_HOUR, "costs", 3)
    monkeypatch.setitem(store.PER_HOUR, "feedback", 1)
    assert [prices.save(SENT) for _ in range(4)] == ["saved"] * 3 + ["full"]
    message = {"kind": "Idea", "words": "hello", "page": "Compare"}
    assert [store.feedback(message) for _ in range(2)] == ["saved", "full"]  # counted apart
    for issue in github.issues:
        issue["created_at"] = (datetime.now(UTC) - timedelta(minutes=61)).isoformat()
    assert prices.save(SENT) == "saved"


def test_feedback_is_kept_without_contacts_or_tags(github):
    assert store.feedback({"kind": "Wrong price", "words": "I pay 9000, call +91 9876543210 or me@example.com ```` @someone", "page": "opening"}) == "saved"
    issue = github.issues[0]
    assert "I pay 9000" in issue["body"] and "opening page" in issue["body"] and issue["title"] == "Wrong price (opening)"
    assert "9876543210" not in issue["body"] and "example.com" not in issue["body"]
    assert issue["body"].count("````") == 2  # the visitor can't close the plain-text block


@pytest.mark.parametrize("wrong", [{"words": "  "}, {"words": "a" * 1001}, {"words": 5}, {"kind": "Costs: Estancia"}, {"page": "@someone"}])
def test_other_feedback_is_refused(github, wrong):
    assert store.feedback({"kind": "Idea", "words": "hello", "page": "Compare"} | wrong) == "refused" and not github.issues
