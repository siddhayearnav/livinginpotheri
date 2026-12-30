"""Tests for the site: every page opens, the calculator's sums are right, and nothing private is read."""

import ast
import io
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from flatorhostel.costs import cost_from_inputs, private_hostel_cost, which_is_cheaper
from flatorhostel.text import rupees

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app"
PRIVATE = (
    "listings", "listings_to_confirm", "vacancies", "known_flats", "electricity_bills", "survey_export", "society_points",
)
INPUTS = {
    "rent": 60000, "rent_is_per_person": False, "people": 6, "deposit": 360000, "interest_rate": 5.0,
    "rent_months": 12, "months": 10, "maintenance": 0, "electricity": 6000, "maid": 3000, "wifi": 1200,
    "water and gas": 600, "groceries": 3000, "cook": 1500, "travel": "auto", "fare": 100, "campus_days": 20,
}
needs_results = pytest.mark.skipif(
    not (ROOT / "data" / "results" / "calculator_start.csv").exists(), reason="run flatorhostel.analyse first"
)


def open_page(name: str) -> AppTest:
    app = AppTest.from_file(str(APP / "app.py"), default_timeout=60).run()
    if name != "home":
        app = app.switch_page(f"views/{name}.py").run()
    assert not app.exception
    return app


def words(app: AppTest) -> str:
    """Everything a page says, without the fonts, whose code can spell any word by chance."""
    return re.sub(r"base64,[\w+/=]+", "", " ".join(str(item.value) for kind in ("markdown", "header", "subheader", "info") for item in app.get(kind)) + " ".join(
        str(item.proto.body) for item in app.get("html")
    ))


@pytest.mark.parametrize(("amount", "text"), [(0, "₹0"), (999, "₹999"), (15778, "₹15,778"), (217500, "₹2,17,500")])
def test_rupees_use_indian_commas(amount, text):
    assert rupees(amount) == text


def test_flat_cost_by_hand():
    cost = cost_from_inputs(INPUTS)
    shared = 60000 * 12 + 360000 * 0.05 + (6000 + 3000 + 1200 + 600) * 10
    own = (3000 + 1500 + 100 * 2 * 20) * 10
    assert cost.per_person(6)[0] == pytest.approx(shared / 6 + own)
    assert cost.missing == []


def test_a_month_by_hand():
    month = cost_from_inputs(INPUTS).a_month(6, 10)
    assert month["rent"] == pytest.approx(60000 / 6)  # not the year's 12 rents over 10 months
    assert sum(month.values()) == pytest.approx((60000 + 6000 + 3000 + 1200 + 600) / 6 + 3000 + 1500 + 100 * 2 * 20)
    assert "interest lost on deposit" not in month


def test_my_own_rent_is_not_split():
    cost = cost_from_inputs(INPUTS | {"rent": 10000, "deposit": 0, "rent_is_per_person": True})
    assert cost.per_person(5)[0] - cost.per_person(6)[0] == pytest.approx(108000 / 5 - 108000 / 6)


def test_petrol_is_a_monthly_amount():
    assert cost_from_inputs(INPUTS | {"travel": "petrol", "fare": 1600}).personal["travel"][0] == 16000


def test_a_blank_cost_is_named_not_zero():
    assert cost_from_inputs(INPUTS | {"maid": None, "deposit": None}).missing == ["interest lost on deposit", "maid"]


def test_private_hostel_cost_by_hand():
    given = {"price": 10000, "months": 10, "deposit": None, "interest_rate": 5.0, "electricity": None, "travel": "auto", "fare": 50, "campus_days": 20}
    cost = private_hostel_cost(given)
    assert cost.per_person(1)[0] == 10000 * 10 + 50 * 2 * 20 * 10
    assert set(cost.missing) == {"electricity", "interest lost on deposit"}
    full = private_hostel_cost(given | {"deposit": 12000, "electricity": 500})
    assert full.per_person(1)[0] == pytest.approx(120000 + 12000 * 0.05 * 10 / 12 + 5000)
    assert full.missing == []


@pytest.mark.parametrize(
    ("flat", "blank", "other", "other_blank", "answer"),
    [
        (100, [], 200, [], "flat"),
        (200, [], 100, [], "other"),
        (200, [], 201, [], "same"),
        (100, ["maid"], 200, [], "unclear"),
        (200, ["maid"], 100, [], "other"),
        (200, [], 100, ["electricity"], "unclear"),
        (100, [], 200, ["electricity"], "flat"),
        (100, ["maid"], 200, ["electricity"], "unclear"),
    ],
)
def test_a_minimum_can_lose_but_not_win(flat, blank, other, other_blank, answer):
    assert which_is_cheaper(flat, blank, other, other_blank) == answer


def test_the_app_never_reads_row_level_files():
    for path in APP.rglob("*.py"):
        texts = {n.value for n in ast.walk(ast.parse(path.read_text(encoding="utf-8"))) if isinstance(n, ast.Constant) and isinstance(n.value, str)}
        for name in PRIVATE:
            assert f"{name}.csv" not in texts, f"{path.name} reads {name}.csv"


@needs_results
def test_an_update_does_not_break_a_running_app(tmp_path):
    """The host swaps the files under a running app, so a page may need a function its old module lacks."""
    for folder in ("app", "flatorhostel", "data", "docs"):
        shutil.copytree(ROOT / folder, tmp_path / folder)
    script = """
from pathlib import Path
from streamlit.testing.v1 import AppTest
app = AppTest.from_file("app/app.py", default_timeout=60).run().switch_page("views/method.py").run()
assert not app.exception
module, page = Path("flatorhostel/text.py"), Path("app/views/method.py")
module.write_text(module.read_text(encoding="utf-8") + "\\ndef added():\\n    return 'new code'\\n", encoding="utf-8")
page.write_text(page.read_text(encoding="utf-8") + "\\nfrom flatorhostel import text\\nst.markdown(text.added())\\n", encoding="utf-8")
app.run()
assert not app.exception, app.exception
assert any(item.value == "new code" for item in app.markdown)
"""
    done = subprocess.run([sys.executable, "-c", script], cwd=tmp_path, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr[-2000:]


def test_fonts_are_inside_the_page():
    """The host serves the app from a sub-path, where a link to a font file comes back as "not found"."""
    style = (APP / "shared.py").read_text(encoding="utf-8")
    assert "/app/static/" not in style and "data:font/woff2;base64," in style
    assert len(list((APP / "static").glob("*.woff2"))) == 3


@needs_results
@pytest.mark.parametrize("name", ["home", "compare", "calculator", "areas"])
def test_pages_with_prices_say_they_change(name):
    assert "Prices aren't fixed." in words(open_page(name))


@needs_results
@pytest.mark.parametrize("name", ["home", "compare", "calculator", "areas", "method"])
def test_every_page_opens(name):
    text = words(open_page(name))
    assert "independent student project" in text
    assert "srm" not in text.lower()  # the site only says "the campus" or "the university"
    for word in ("asking", "listing", "broker", "available", "n = "):  # it compares costs and offers nothing
        assert word not in text.lower().replace("brokerage", ""), word  # a cost that students pay, so it may be named
    assert not re.search(r"\d+ (flats|rents|listings)", text)


@needs_results
def test_every_year_has_its_own_hostels():
    fees = pd.read_csv(ROOT / "data" / "raw" / "hostel_fees.csv")
    assert fees["student_group"].nunique() == 8
    app = open_page("compare")
    for year in ("1st", "2nd", "3rd", "4th or 5th"):
        for who in ("Boys", "Girls"):
            app.segmented_control(key="compare_year").set_value(year)
            app.segmented_control(key="compare_who").set_value(who).run()
            assert not app.exception
            text = words(app)
            group = fees[fees["student_group"].str.startswith(f"{year.replace('or', 'and')} year {who.lower()}")]
            for hostel in fees["hostel"].unique():
                assert (f"{hostel}, " in text) == (hostel in set(group["hostel"])), (year, who, hostel)
    app = app.switch_page("views/calculator.py").run()
    assert app.segmented_control(key="calculator_year").value == "4th or 5th"
    assert app.segmented_control(key="calculator_who").value == "Girls"


@needs_results
def test_first_page_agrees_with_the_calculator():
    text = words(open_page("compare"))
    app = open_page("calculator")
    for society in ("Abode Valley", "Estancia", "DCC Aishwarya"):
        app.segmented_control[0].set_value(society).run()
        total = re.search(r"mine'><strong>(₹[\d,]+)", words(app)).group(1)
        assert total in text, (society, total)
        month = re.search(r"<em>(₹[\d,]+) a month", words(app)).group(1)
        assert month in text, (society, month)
    assert "one fee for the year" in words(app)  # a campus hostel is never split into months
    app.segmented_control[1].set_value("Stanza Living").run()
    stanza = re.findall(r"<em>(₹[\d,]+)\+ a month", words(app))
    assert len(stanza) == 1 and stanza[0] in text


@needs_results
def test_areas_page_matches_the_results():
    main = pd.read_csv(ROOT / "data" / "results" / "premium.csv").iloc[0]
    text = words(open_page("areas"))
    if pd.isna(main["reason_not_run"]):
        assert f"{main['percent']:.0f}% higher" in text
        assert rupees(main["rupees"]) in text


@needs_results
@pytest.mark.parametrize("society", ["Abode Valley", "Estancia"])
def test_calculator_opens_on_the_published_numbers(society):
    app = open_page("calculator")
    app.segmented_control[0].set_value(society).run()
    assert not app.exception
    row = pd.read_csv(ROOT / "data" / "results" / "calculator_start.csv").set_index("society").loc[society]
    assert app.number_input(key=f"calc-{society}-the whole flat-rent_flat").value == round(row["rent_flat"])
    assert "Your share of the flat" in words(app)


@needs_results
@pytest.mark.parametrize("society", ["Abode Valley", "Estancia"])
def test_the_rent_follows_the_furnishing(society):
    rents = pd.read_csv(ROOT / "data" / "results" / "furnishing_rents.csv").set_index(["society", "furnishing"])["rent_flat"]
    app = open_page("calculator")
    app.segmented_control[0].set_value(society).run()
    for name in ("Semi", "Partially", "Fully"):
        app.segmented_control(key=f"calc-{society}-furnishing").set_value(name).run()
        assert not app.exception
        box = app.number_input(key=f"calc-{society}-the whole flat-{name.lower()}-rent_flat")
        known = rents[society, name.lower()]
        assert box.value == (None if pd.isna(known) else round(known))
        if pd.isna(known):  # never a guess: the student fills it in
            assert "Fill in the rent" in words(app)
            box.set_value(40000).run()
            assert not app.exception and "a month</b>" in words(app)


@needs_results
def test_every_choice_in_the_calculator_works():
    for society in ("Abode Valley", "Estancia", "DCC Aishwarya", "Another flat"):
        app = open_page("calculator")
        app.segmented_control[0].set_value(society).run()
        for against in ("Stanza Living", "A campus hostel"):
            app.segmented_control[1].set_value(against).run()
            for basis in ("just my place", "the whole flat"):
                app.segmented_control[4].set_value(basis).run()
                for travel in ("Own vehicle", "Walk", "Auto, alone"):
                    next(c for c in app.segmented_control if c.label == "Getting to campus").set_value(travel).run()
                    assert not app.exception, (society, against, basis, travel)


@needs_results
def test_small_groups_stay_hidden_on_the_map():
    groups = pd.read_csv(ROOT / "data" / "results" / "rent_groups.csv")
    assert groups.loc[groups["n"] < 5, ["median", "lowest", "highest"]].isna().all().all()
    page = open_page("areas")
    page.segmented_control[0].set_value("3 BHK").run()
    assert "too few to show" in words(page)


def feedback_app(monkeypatch, private=True, works=True):
    """The first page with a made-up key, and a stand-in for GitHub that keeps what it is sent."""
    import urllib.request

    import streamlit as st
    from urllib.error import URLError

    st.cache_resource.clear()
    kept = []

    def github(request, timeout):
        if not works:
            raise URLError("offline")
        if request.data:
            kept.append(json.loads(request.data))
        return io.BytesIO(json.dumps({"private": private}).encode())

    monkeypatch.setattr(urllib.request, "urlopen", github)
    app = AppTest.from_file(str(APP / "app.py"), default_timeout=60)
    app.secrets["feedback_token"] = "made-up"
    return app.run(), kept


def write(app, words):
    app.button(key="feedback_top").click().run()
    app.text_area[0].set_value(words)
    next(b for b in app.button if b.label == "Send feedback").click().run()
    assert not app.exception
    return app


def test_feedback_is_hidden_until_it_can_be_kept():
    app = AppTest.from_file(str(APP / "app.py"), default_timeout=60)
    app.secrets["feedback_token"] = ""
    assert not app.run().exception and not any("feedback" in (b.key or "") for b in app.button)


def test_feedback_is_sent_without_contacts_or_tags(monkeypatch):
    app, kept = feedback_app(monkeypatch)
    app = write(app, "I pay 9000, call +91 9876543210 or me@example.com ```` @someone")
    assert app.success and len(kept) == 1
    assert "I pay 9000" in kept[0]["body"] and "opening page" in kept[0]["body"]
    assert "9876543210" not in kept[0]["body"] and "example.com" not in kept[0]["body"]
    assert kept[0]["body"].count("````") == 2  # the visitor can't close the plain-text block
    app = write(app, "again at once")
    assert app.error and len(kept) == 1


def test_empty_feedback_is_not_sent(monkeypatch):
    app, kept = feedback_app(monkeypatch)
    assert write(app, "  ").error and not kept


@pytest.mark.parametrize("fault", [{"private": False}, {"works": False}])
def test_feedback_says_when_it_was_not_kept(monkeypatch, fault):
    app, kept = feedback_app(monkeypatch, **fault)
    app = write(app, "hello")
    assert app.error and not app.success and not kept


def test_the_train_changes_the_look_everywhere():
    app = open_page("home")
    app.button(key="next-look").click().run()
    assert not app.exception and "--sky:#1f1a4d" in words(app) and "--train:trip1" in words(app)
    for name in ("compare", "calculator", "areas"):
        app.switch_page(f"views/{name}.py").run()
        assert not app.exception and "--sky:#1f1a4d" in words(app)
    app.switch_page("views/home.py").run()
    assert "--train:arrive" in words(app)  # coming back doesn't replay the trip
    app.button(key="next-look").click().run()
    assert "--sky:#ff8f6b" in words(app)


def test_the_page_keeps_its_styles():
    """Streamlit drops a whole style block that has a less-than sign anywhere in it."""
    assert "<" not in (ROOT / "app" / "style.css").read_text(encoding="utf-8")


def test_choices_are_still_there_after_visiting_another_page():
    app = AppTest.from_file(str(APP / "app.py"), default_timeout=60).run()
    picks = {
        "views/compare.py": {"compare-way": "Walk"},
        "views/calculator.py": {"calc-society": "Estancia", "calc-basis": "just my place", "calc-way": "Own vehicle", "calc-against": "Stanza Living"},
        "views/areas.py": {"areas-size": "Any size"},
    }
    for page, wanted in picks.items():
        app.switch_page(page).run()
        for key, value in wanted.items():
            app.segmented_control(key=key).set_value(value).run()
        app.switch_page("views/method.py").run().switch_page(page).run()
        assert not app.exception
        assert {key: app.segmented_control(key=key).value for key in wanted} == wanted


def test_pages_stay_light():
    """Fonts and drawings travel with the page, so keep them small enough for a phone on mobile data."""
    sizes = {file.name: file.stat().st_size for file in (APP / "static").glob("*.woff2")}
    assert sum(sizes.values()) < 60_000, sizes
    home = sum(len(part.proto.body) for part in open_page("home").get("html"))
    assert home < 200_000


@needs_results
def test_the_sharing_chart_marks_your_flat():
    app = open_page("calculator")
    for people in (1, 5, 15):
        app.number_input(key="calc-Abode Valley-people").set_value(people).run()
        chart = next(part.proto.body for part in app.get("html") if "class=sharing" in part.proto.body)
        assert not app.exception and chart.count("class='you") == 1 and f"data-say='{people} " in chart


def test_brokerage_counts_once_and_only_when_given():
    flat = {
        "rent": 60000, "rent_is_per_person": False, "people": 6, "deposit": 0, "interest_rate": 6, "rent_months": 12, "months": 10, "maintenance": 0, "electricity": 0,
        "maid": 0, "wifi": 0, "water and gas": 0, "groceries": 0, "cook": 0, "travel": "walk", "fare": 0, "campus_days": 20,
    }
    without, with_it = cost_from_inputs({**flat, "brokerage": None}), cost_from_inputs({**flat, "brokerage": 30000})
    assert without.missing == [] == with_it.missing
    assert with_it.per_person(6)[0] - without.per_person(6)[0] == 5000
    assert with_it.a_month(6, 10) == without.a_month(6, 10)
    alone = cost_from_inputs({**flat, "rent_is_per_person": True, "brokerage": 5000})
    assert alone.personal["brokerage"] == (5000, 5000)


@needs_results
def test_prices_say_they_are_more_than_rent():
    for name in ("compare", "calculator"):
        text = words(open_page(name))
        assert "not just rent" in text and "groceries" in text and "Wi-Fi" in text, name
        assert "Flat rents usually go up as the year goes on" in text
