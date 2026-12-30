"""Checks for what visitors enter about their own place. Every entry here is SYNTHETIC."""

import io
import json
import re
import sys
import urllib.request
from datetime import UTC, datetime, timedelta
from http.client import IncompleteRead, RemoteDisconnected
from pathlib import Path
from urllib.error import URLError

import pytest
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app"
sys.path[:0] = [str(APP), str(APP.parent)]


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
    import streamlit as st

    st.cache_resource.clear()
    stand_in = GitHub()
    monkeypatch.setattr(urllib.request, "urlopen", stand_in)
    return stand_in


@pytest.fixture
def figures(github, monkeypatch):
    """The rent the site would show for a society after whatever is stored."""
    for name in ("visitors", "feedback"):
        sys.modules.pop(name, None)
    import feedback
    import visitors

    monkeypatch.setattr(feedback, "token", lambda: "made-up")
    monkeypatch.setattr(visitors, "live", lambda: True)

    def read(item="rent_flat", society="Estancia"):
        visitors.shelf()["read"] = False
        return next(s[item] for s in visitors.current_starts() if s["society"] == society)

    read.furnishing = lambda: (visitors.shelf().update(read=False), visitors.current_furnishing())[1]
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
    assert figures.furnishing()["Estancia", "semi"]["rent_flat"] != figures.furnishing()["Estancia", "semi"]["rent_flat"]  # blank
    for rent in (50000, 52000, 54000, 55000, 56000) * 3:
        github.add(rent_flat=rent, furnishing="semi")
    assert figures.furnishing()["Estancia", "semi"]["rent_flat"] == 54000


def test_fifteen_students_fill_a_level_in_the_calculator(github):
    for rent in (*[52000] * 7, 54000, *[56000] * 7):
        github.add(rent_flat=rent, furnishing="semi")

    def calculator(live=True):
        app = AppTest.from_file(str(APP / "app.py"), default_timeout=60)
        app.secrets.update(feedback_token="made-up", live_prices=live)
        app.run().switch_page("views/calculator.py").run()
        app.segmented_control[0].set_value("Estancia").run()
        app.segmented_control(key="calc-Estancia-furnishing").set_value("Semi").run()
        assert not app.exception
        return text(app) + " ".join(c.value for c in app.caption)

    assert "Fill in the rent" in calculator(live=False)
    assert "₹54,000 is the middle rent we found for a whole flat, semi furnished" in calculator()


def test_broken_entries_and_an_outage_do_no_harm(github, figures):
    for body in ("hello", "```json\n[1]\n```", '```json\n{"society": "Nowhere"}\n```', "```json\nnull\n```", None):
        github.issues.append({"title": "Costs: x", "body": body or "", "state": "open", "created_at": datetime.now(UTC).isoformat()})
    for _ in range(16):
        github.add(rent_flat=60000)
    shown = figures()
    github.works = False
    assert figures() == shown < 67500


def test_prices_stay_put_until_midnight(github, figures):
    import visitors

    for i in range(16):
        github.add(rent_flat=63000 + i, hours=0)
    assert figures() == 67500
    tomorrow = visitors.midnight(datetime.now(UTC)) + timedelta(days=1, seconds=1)
    assert len(visitors.fetch("made-up", visitors.base(), tomorrow)) == 16


def test_entries_only_count_while_prices_are_live(github, figures, monkeypatch):
    for _ in range(16):
        github.add(rent_flat=60000)
    assert figures() < 67500
    monkeypatch.setattr(sys.modules["visitors"], "live", lambda: False)
    assert figures() == 67500


@pytest.mark.parametrize("problem", [RemoteDisconnected("gone"), IncompleteRead(b""), ConnectionResetError(), TimeoutError()])
def test_a_dropped_connection_keeps_the_page_up(figures, monkeypatch, problem):
    def drop(*_, **__):
        raise problem

    monkeypatch.setattr(urllib.request, "urlopen", drop)
    assert figures() == 67500


def test_only_one_visitor_reads_at_a_time(github, figures):
    import visitors

    for _ in range(16):
        github.add(rent_flat=60000)
    with visitors.shelf()["reading"]:
        assert figures() == 67500  # someone else is reading, so nobody waits
    assert figures() < 67500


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


# ---- the page

def at_home(place, token="made-up"):
    app = AppTest.from_file(str(APP / "app.py"), default_timeout=60)
    app.secrets["feedback_token"] = token
    app.run()
    app.button(key=f"home-{place}").click().run()
    assert not app.exception
    return app


def press(app, label):
    next(b for b in app.button if b.label == label).click().run()
    assert not app.exception
    return app


def text(app):
    return " ".join([h.proto.body for h in app.get("html")] + [w.value for w in [*app.success, *app.warning, *app.error]])


def fill(app, home, rent, basis="The whole flat's"):
    app.segmented_control(key=f"mine-{home}-basis").set_value(basis)
    app.number_input(key=f"mine-{home}-rent").set_value(rent)
    return press(app, "Compare my place")


def test_new_students_go_straight_to_the_prices(github):
    app = AppTest.from_file(str(APP / "app.py"), default_timeout=60)
    app.run().button(key="home-new").click().run()
    assert not app.exception and "is the cheapest of the shared flats" in text(app) and "New here?" in text(app)


@pytest.mark.parametrize("home,rent", [("Estancia", 66000), ("Abode Valley", 52000), ("DCC Aishwarya", 30000)])
def test_a_resident_sees_their_flat_and_it_is_stored(github, home, rent):
    app = fill(at_home(home), home, rent)
    assert "You pay about" in text(app) and "Your flat" in text(app) and "Thanks" in text(app)
    stored = json.loads(github.issues[0]["body"].strip("`json\n"))
    assert stored["rent_flat"] == rent and "electricity" not in stored  # nothing they didn't type
    assert set(stored) == {"society", "bhk", "people", "furnishing", "rent_flat", "visit"}


def test_a_missing_zero_is_asked_about(github):
    app = fill(at_home("Estancia"), "Estancia", 6000)
    assert "Did you mean ₹60,000?" in text(app) and not github.issues
    app = press(app, "I meant ₹60,000")
    assert "You pay about" in text(app) and '"rent_flat": 60000' in github.issues[0]["body"]


def test_half_the_rent_is_compared_but_never_stored(github):
    app = fill(at_home("Estancia"), "Estancia", 30000)
    assert "Is ₹30,000 right?" in text(app)
    app = press(app, "It's right")
    assert "You pay about" in text(app) and "too far from the usual" in text(app) and not github.issues


def test_a_share_typed_as_the_whole_flat(github):
    app = press(fill(at_home("Estancia"), "Estancia", 11000), "That's only my share")
    assert '"rent_flat": 66000' in github.issues[0]["body"] and "You pay about" in text(app)


def test_no_tick_means_nothing_is_stored(github):
    app = at_home("Estancia")
    app.checkbox(key="mine-Estancia-share").uncheck()
    assert "You pay about" in text(fill(app, "Estancia", 66000)) and not github.issues


def test_numbers_can_be_changed_and_are_remembered(github):
    app = press(fill(at_home("Estancia"), "Estancia", 66000), "Change my numbers")
    assert app.number_input(key="mine-Estancia-rent").value == 66000


def test_it_works_without_a_store(github):
    app = fill(at_home("Estancia", token=""), "Estancia", 66000)
    assert "You pay about" in text(app) and "saved" not in text(app)


def test_it_says_when_saving_failed(github):
    app = at_home("Estancia")
    github.private = False
    app = fill(app, "Estancia", 66000)
    assert "couldn't save" in text(app) and "You pay about" in text(app) and not github.issues


def test_another_flat_and_a_hostel_room(github):
    app = at_home("Another flat")
    app.segmented_control(key="mine-Another flat-people").set_value(3)
    assert "or more a month" in text(fill(app, "Another flat", 8000, "Just my share")) and not github.issues
    room = text(at_home("Campus hostel"))
    assert "Your room costs" in room
    assert "A month" not in room.split("<section class='mine'>")[1].split("</section>")[0]  # one fee, never a monthly price


@pytest.mark.parametrize("page", ["compare", "calculator"])
def test_electricity_carries_its_footnote(page):
    app = AppTest.from_file(str(APP / "app.py"), default_timeout=60).run().switch_page(f"views/{page}.py").run()
    assert not app.exception and "Electricity*" in text(app) and "divide the total bill equally" in text(app)


def test_the_two_month_bill_is_halved_once(github):
    app = at_home("Estancia")
    app.number_input(key="mine-Estancia-two_month_bill").set_value(36000)
    app = fill(app, "Estancia", 66000)
    assert json.loads(github.issues[0]["body"].strip("`json\n"))["electricity"] == 18000
    assert "<dt>Electricity*</dt><dd>₹3,000</dd>" in text(app) and "Electricity here is an example" not in text(app)


def test_electricity_has_no_usual_figure(github):
    app = at_home("Estancia")
    assert "usually" not in app.number_input(key="mine-Estancia-two_month_bill").placeholder
    assert "Electricity here is an example" in text(fill(app, "Estancia", 66000))


@pytest.mark.parametrize("home", ["Estancia", "Another flat", "Campus hostel"])
def test_comparing_with_one_place_or_all(github, home):
    app = at_home(home)
    if home == "Another flat":
        app.segmented_control(key="mine-Another flat-people").set_value(3)
    if home != "Campus hostel":
        app = fill(app, home, 66000 if home == "Estancia" else 25000)
    assert text(app).count("class='house ") > 4 and "What's included" in " ".join(h.value for h in app.header)
    for choice in ("A flat", "A hostel room", "Stanza"):
        app.segmented_control(key="mine-against").set_value(choice).run()
        assert not app.exception and text(app).count("class='house ") == 2
        picker = app.segmented_control(key=f"mine-flat-{home}") if choice == "A flat" else next(s for s in app.selectbox if s.label.startswith("Which"))
        for i in range(len(picker.options)):
            (picker.set_value(picker.options[i]) if choice == "A flat" else picker.select_index(i)).run()
            assert not app.exception and re.search(r"would cost|costs about the same|too early to say", text(app))
    app.segmented_control(key="mine-against").set_value("All").run()
    assert not app.exception and text(app).count("class='house ") > 4


def test_a_pick_stays_when_prices_reorder_the_lists(home="Campus hostel"):
    app = at_home(home)
    app.segmented_control(key="mine-against").set_value("A flat").run()
    for flat in app.segmented_control(key=f"mine-flat-{home}").options:
        app.segmented_control(key=f"mine-flat-{home}").set_value(flat).run()
        for way in app.segmented_control(key="mine-way").options:
            app.segmented_control(key="mine-way").set_value(way).run()
            assert app.segmented_control(key=f"mine-flat-{home}").value == flat
            pictures = text(app).split("class='house ")
            assert not app.exception and len(pictures) == 3 and f"<b>{flat}</b>" in text(app)


def test_brokerage_is_compared_but_never_saved(github):
    app = at_home("Estancia")
    app.number_input(key="mine-Estancia-brokerage").set_value(30000)
    app = fill(app, "Estancia", 66000)
    assert not app.exception and "₹5,000 of brokerage" in text(app) and "not just rent" in text(app)
    assert github.issues and all("brokerage" not in issue["body"] for issue in github.issues)
