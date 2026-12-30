"""Opens the built website in a real browser and uses it the way a visitor does. Every number here is SYNTHETIC.

Needs `pip install playwright` and Chrome, or `playwright install chromium`.
"""

import ast
import json
import re
import shutil
from threading import Thread
from urllib.parse import quote

import pandas as pd
import pytest

import build
import serve
from flatorhostel.check_data import ROOT
from flatorhostel.text import rupees
from server import github as store
from server import prices

from .test_prices import GitHub

playwright = pytest.importorskip("playwright.sync_api")
PRIVATE = ("listings", "listings_to_confirm", "vacancies", "known_flats", "electricity_bills", "survey_export", "society_points")
PAGES = ["", "compare", "my-place", "calculator", "areas", "method"]


@pytest.fixture(scope="session")
def built(tmp_path_factory):
    folder = tmp_path_factory.mktemp("built")
    build.build(folder)
    return folder


@pytest.fixture(scope="session")
def address(built):
    with serve.server(0, built) as running:
        Thread(target=running.serve_forever, daemon=True).start()
        yield f"http://localhost:{running.server_port}"
        running.shutdown()


@pytest.fixture(scope="session")
def browser():
    with playwright.sync_playwright() as p:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        running = p.chromium.launch(executable_path=chrome)
        yield running
        running.close()


@pytest.fixture
def github(monkeypatch):
    stand_in = GitHub()
    monkeypatch.setattr(store, "urlopen", stand_in)
    monkeypatch.setenv("feedback_token", "made-up")
    prices.shelf.update(next=0.0, read=False, entries=[])
    return stand_in


class Visitor:
    """One person with the site open."""

    def __init__(self, page, address):
        self.page, self.address = page, address

    def open(self, path=""):
        self.page.goto(f"{self.address}/{path}")
        self.page.locator("footer").wait_for()
        return self

    def says(self) -> str:
        return self.page.locator("#site").inner_text()

    def pick(self, name, within="body"):
        self.page.locator(within).get_by_role("radio", name=name, exact=True).first.click()
        return self

    def fill(self, label, value):
        box = self.page.get_by_label(label, exact=True)
        box.fill(str(value))
        box.press("Tab")
        return self

    def press(self, name):
        self.page.get_by_role("button", name=re.compile(f"^{re.escape(name)}")).first.click()
        return self.settled()

    def go(self, name):
        self.page.get_by_role("link", name=name, exact=True).click()
        return self.settled()

    def settled(self):
        """Wait until the page in the address bar is the one on show."""
        self.page.wait_for_function("document.querySelector('.nav [aria-current]')?.pathname === location.pathname")
        return self

    def rent(self, amount, whole=True):
        self.pick("The whole flat" if whole else "Just my share").fill("What's the rent a month?", amount)
        return self.press("Compare my place")

    def picked(self) -> list[str]:
        return self.page.locator("[role=radio][aria-checked=true]").all_inner_texts()

    def message(self) -> str:
        return self.page.locator(".copy pre").text_content()

    def link(self) -> str:
        return self.message().split("See the comparison: ")[1].split("/", 3)[3]


@pytest.fixture
def new_visitor(browser, address, github):
    opened, faults = [], []

    def arrive(path="", **options):
        context = browser.new_context(viewport={"width": 1366, "height": 900}, reduced_motion="reduce", **options)
        opened.append(context)
        context.route(re.compile(r"openstreetmap\.org|googletagmanager"), lambda route: route.abort())
        page = context.new_page()
        page.set_default_timeout(5000)
        page.on("pageerror", lambda fault: faults.append(str(fault)))
        return Visitor(page, address).open(path)

    yield arrive
    for context in opened:
        context.close()
    assert not faults


def saved(github) -> dict:
    return json.loads(github.issues[0]["body"].strip("`json\n"))


# ---- what is published

def test_nothing_reads_row_level_files():
    for path in [ROOT / "build.py", ROOT / "serve.py", *(f for folder in ("server", "api", "art") for f in (ROOT / folder).glob("*.py"))]:
        texts = {n.value for n in ast.walk(ast.parse(path.read_text(encoding="utf-8"))) if isinstance(n, ast.Constant) and isinstance(n.value, str)}
        for name in PRIVATE:
            assert f"{name}.csv" not in texts, f"{path.name} reads {name}.csv"


CREDIT = "Made by Arnav Siddhaye, SRM KTR"  # the one place that names it


def test_the_built_site_names_no_university_and_no_counts(built):
    for file in built.rglob("*"):
        if file.suffix in (".html", ".js", ".css", ".xml", ".txt", ".svg") and "vendor" not in file.parts:
            text = file.read_text(encoding="utf-8")
            assert "srm" not in re.sub(r"base64,[\w+/=]+", "", text).replace(CREDIT, "").lower(), file.name
            assert "feedback_token" not in text, file.name


def test_pages_stay_light(built):
    """Small enough for a phone on mobile data: everything but the map, which only the Areas page loads."""
    files = [f for f in (built / "files").rglob("*") if f.is_file() and "vendor" not in f.parts and f.name != "preview.png"]
    assert sum(f.stat().st_size for f in files if f.suffix == ".woff2") < 60_000
    assert sum(f.stat().st_size for f in files) < 450_000


def test_analytics_needs_an_id_that_looks_right(tmp_path, monkeypatch):
    monkeypatch.setenv("google_analytics_id", '"><script>')
    with pytest.raises(SystemExit):
        build.build(tmp_path / "bad")
    monkeypatch.setenv("google_analytics_id", "G-TEST12345")
    build.build(tmp_path / "good")
    assert 'data-analytics="G-TEST12345"' in (tmp_path / "good" / "compare.html").read_text(encoding="utf-8")


def test_google_never_gets_the_rent_in_a_shared_link(new_visitor, tmp_path, monkeypatch, browser):
    monkeypatch.setenv("google_analytics_id", "G-TEST12345")
    build.build(tmp_path / "counted")
    with serve.server(0, tmp_path / "counted") as running:
        Thread(target=running.serve_forever, daemon=True).start()
        visitor = new_visitor()
        visitor.address = f"http://localhost:{running.server_port}"
        visitor.open("my-place?home=estancia&rent=66000&for=flat&people=6")
        assert "This place costs about" in visitor.says() and "Google Analytics" in visitor.says()
        visitor.go("Compare")
        sent = visitor.page.evaluate("JSON.stringify(dataLayer.map((call) => [...call]))")
        running.shutdown()
    assert "66000" not in sent and "/my-place" in sent and "/compare" in sent and "?" not in sent


# ---- the pages

@pytest.mark.parametrize("name", PAGES)
def test_every_page_opens(new_visitor, name):
    text = new_visitor(name).says()
    assert "independent student project" in text and text.count(CREDIT) == 1 and "srm" not in text.replace(CREDIT, "").lower()
    assert "Prices aren't fixed." in text or name in ("my-place", "method")
    for word in ("asking", "listing", "broker", "available", "n = "):  # it compares costs and offers nothing
        assert word not in text.lower().replace("brokerage", ""), word  # a cost that students pay, so it may be named
    assert not re.search(r"\d+ (flats|rents|listings)", text)


def test_every_page_fits_every_screen(new_visitor):
    visitor = new_visitor()
    for name in PAGES:
        visitor.open(name)
        for width in (320, 390, 645, 768, 1366):
            visitor.page.set_viewport_size({"width": width, "height": 800})
            assert visitor.page.evaluate("document.documentElement.scrollWidth") <= width, (name, width)


def test_every_year_has_its_own_hostels(new_visitor):
    fees = pd.read_csv(ROOT / "data" / "raw" / "hostel_fees.csv")
    assert fees["student_group"].nunique() == 8
    visitor = new_visitor("compare")
    for year in ("1st", "2nd", "3rd", "4th or 5th"):
        for who in ("Boys", "Girls"):
            text = visitor.pick(year).pick(who).says()
            group = fees[fees["student_group"].str.startswith(f"{year.replace('or', 'and')} year {who.lower()}")]
            for hostel in fees["hostel"].unique():
                assert (f"{hostel}, " in text or f"{hostel} (M Block), " in text) == (hostel in set(group["hostel"])), (year, who, hostel)
    assert {"4th or 5th", "Girls"} <= set(visitor.go("Calculator").picked())


@pytest.mark.parametrize("who", ["Boys", "Girls"])
def test_each_hostels_rooms_are_together_from_a_to_z(new_visitor, who):
    home, calculator = new_visitor().press("Campus hostel"), new_visitor("calculator")
    for year in ("1st", "2nd", "3rd", "4th or 5th"):
        for visitor in (home, calculator):
            names = [room.split(", ")[0] for room in visitor.pick(year).pick(who).page.locator("select").first.locator("option").all_inner_texts()]
            assert len(names) > 4 and names == sorted(names), (year, who)
        assert ("Kopperundevi (M Block)" in names) == (who == "Girls" and year in ("2nd", "3rd"))


def test_pocket_money_in_the_calculator(new_visitor):
    def totals():
        return [int(re.sub(r"\D", "", text)) for text in visitor.page.locator(".b > strong").all_inner_texts()]

    visitor = new_visitor("calculator")
    for against in ("A campus hostel", "Stanza Living"):
        visitor.pick(against)
        flat, room = totals()
        visitor.page.locator("summary", has_text="Pocket money").click()
        visitor.fill("A month, in the flat", 2000)
        assert totals() == [flat + 20000, room + 20000] and "pocket money" in visitor.page.locator(".answer").inner_text()
        visitor.fill("A month, in the hostel" if against == "A campus hostel" else "A month, in Stanza", 500)
        assert totals() == [flat + 20000, room + 5000]
        visitor.fill("A month, in the hostel" if against == "A campus hostel" else "A month, in Stanza", "").fill("A month, in the flat", "")
        assert totals() == [flat, room]
        visitor.page.locator("summary", has_text="Pocket money").click()


def test_compare_agrees_with_the_calculator(new_visitor):
    text = new_visitor("compare").says()
    visitor = new_visitor("calculator")
    for society in ("Abode", "Estancia", "Aishwarya"):
        visitor.pick(society)
        assert visitor.page.locator(".b.mine > strong").inner_text() in text
        assert visitor.page.locator(".b.mine > em").inner_text().split(" a month")[0] in text
    assert "one fee for the year" in visitor.says()  # a campus hostel is never split into months
    visitor.pick("Stanza Living")
    assert visitor.page.locator(".b.hostel > em").inner_text().split("+ a month")[0] in text
    for said in (text, visitor.says()):
        assert "not just rent" in said and "Flat rents usually go up as the year goes on" in said and "divide the total bill equally" in said


def test_areas_match_the_results(new_visitor):
    main = pd.read_csv(ROOT / "data" / "results" / "premium.csv").iloc[0]
    visitor = new_visitor("areas")
    assert f"{main['percent']:.0f}% higher" in visitor.says() and rupees(main["rupees"]) in visitor.says()
    assert "too few to show" in visitor.pick("3 BHK").says()
    assert visitor.page.locator(".mapsign").count() == 4


@pytest.mark.parametrize(("name", "society"), [("Abode", "Abode Valley"), ("Estancia", "Estancia")])
def test_the_rent_follows_the_furnishing(new_visitor, name, society):
    rents = pd.read_csv(ROOT / "data" / "results" / "furnishing_rents.csv").set_index(["society", "furnishing"])["rent_flat"]
    visitor = new_visitor("calculator").pick(name)
    for level in ("Semi", "Partially", "Fully"):
        visitor.pick(level)
        known, box = rents[society, level.lower()], visitor.page.get_by_label("Rent a month", exact=True)
        assert box.input_value() == ("" if pd.isna(known) else str(round(known)))
        if pd.isna(known):  # never a guess: the student fills it in
            assert "Fill in the rent" in visitor.says()
            assert "a month" in visitor.fill("Rent a month", 40000).page.locator(".answer").inner_text()


def test_every_choice_in_the_calculator_works(new_visitor):
    visitor = new_visitor("calculator")
    for society in ("Abode", "Estancia", "Aishwarya", "Other"):
        for against in ("Stanza Living", "A campus hostel"):
            for basis in ("just my place", "the whole flat"):
                for travel in ("Own vehicle", "Walk", "Auto, alone"):
                    visitor.pick(society).pick(against).pick(basis).pick(travel)
                    text = visitor.page.locator("h1").inner_text()
                    assert text and "NaN" not in visitor.says() and "undefined" not in visitor.says(), (society, against, basis, travel)


def test_number_boxes(new_visitor):
    visitor = new_visitor("calculator")
    box = visitor.page.get_by_label("Rent a month", exact=True)
    visitor.fill("Rent a month", "60,000")
    assert box.input_value() == "60000"
    box.locator("xpath=..").get_by_role("button", name="More").click()
    assert box.input_value() == "60500"
    box.press("ArrowDown")
    assert box.input_value() == "60000"
    visitor.fill("People, counting you", 99)
    assert visitor.page.get_by_label("People, counting you").input_value() == "15"
    assert visitor.fill("Rent a month", "").page.get_by_label("Rent a month", exact=True).input_value() == "50000"  # back to what it opened with
    for people in (1, 5, 15):
        visitor.fill("People, counting you", people)
        assert visitor.page.locator(".sharing i.you").count() == 1 and visitor.page.locator(".sharing i.you").get_attribute("data-say").startswith(f"{people} ")


def test_the_flatmates_line_runs_through_every_dot(new_visitor):
    visitor = new_visitor("calculator")
    for width in (390, 1366):
        visitor.page.set_viewport_size({"width": width, "height": 800})
        for society in ("Abode", "Estancia", "Aishwarya"):
            for people in (1, 6, 14):
                visitor.pick(society).fill("People, counting you", people)
                off = visitor.page.evaluate("""() => {
                    const line = document.querySelector(".sharing polyline"), at = line.getScreenCTM();
                    const middle = (box) => [box.x + box.width / 2, box.y + box.height / 2];
                    const dots = [...document.querySelectorAll(".sharing .plot i")].map((dot) => middle(dot.getBoundingClientRect()));
                    if (dots.length !== line.points.length) return [999];
                    return dots.map(([x, y], i) => { const p = line.points[i].matrixTransform(at); return Math.hypot(p.x - x, p.y - y); });
                }""")
                assert max(off) < 1.5, (width, society, people, off)


def test_choices_stay_while_visiting_another_page(new_visitor):
    visitor = new_visitor("calculator").pick("Estancia").pick("just my place").pick("Own vehicle").pick("Stanza Living")
    before = visitor.picked()
    assert visitor.go("Method").go("Calculator").picked() == before
    visitor.page.go_back()
    assert "How we worked it out" in visitor.says()


def test_the_train_changes_the_look_everywhere(new_visitor):
    visitor, sky = new_visitor(), "getComputedStyle(document.documentElement).getPropertyValue('--sky')"
    day = visitor.page.evaluate(sky)
    visitor.press("Switch to night")
    night = visitor.page.evaluate(sky)
    assert night != day
    for name in ("Compare", "Calculator", "flatorhostel"):
        visitor.go(name)
        assert visitor.page.evaluate(sky) == night
    visitor.press("Switch to day")
    assert visitor.page.evaluate(sky) == day


# ---- my place

@pytest.mark.parametrize(("home", "rent"), [("Estancia", 66000), ("Abode", 52000), ("Aishwarya", 30000)])
def test_a_resident_sees_their_flat_and_it_is_stored(new_visitor, github, home, rent):
    visitor = new_visitor().press(home).rent(rent)
    visitor.page.get_by_text("Thanks, your numbers are saved").wait_for()
    assert "You pay about" in visitor.says() and "Your flat" in visitor.says()
    assert saved(github)["rent_flat"] == rent and set(saved(github)) == {"society", "bhk", "people", "furnishing", "rent_flat", "visit"}  # nothing they didn't type


def test_new_students_go_straight_to_the_prices(new_visitor):
    text = new_visitor().press("No, I'm still choosing").says()
    assert "is the cheapest of the shared flats" in text and "New here?" in text


def test_a_missing_zero_is_asked_about(new_visitor, github):
    visitor = new_visitor().press("Estancia").rent(6000)
    assert "Did you mean ₹60,000?" in visitor.says() and not github.issues
    visitor.press("I meant ₹60,000").page.get_by_text("Thanks").wait_for()
    assert saved(github)["rent_flat"] == 60000


def test_half_the_rent_is_compared_but_never_stored(new_visitor, github):
    visitor = new_visitor().press("Estancia").rent(30000)
    assert "Is ₹30,000 right?" in visitor.says()
    assert "too far from the usual" in visitor.press("It's right").says() and "You pay about" in visitor.says() and not github.issues


def test_a_share_typed_as_the_whole_flat(new_visitor, github):
    new_visitor().press("Estancia").rent(11000).press("That's only my share").page.get_by_text("Thanks").wait_for()
    assert saved(github)["rent_flat"] == 66000


def test_no_tick_means_nothing_is_stored(new_visitor, github):
    visitor = new_visitor().press("Estancia")
    visitor.page.get_by_role("checkbox").uncheck()
    assert "You pay about" in visitor.rent(66000).says() and "saved" not in visitor.says() and not github.issues


def test_an_empty_form_says_what_is_missing(new_visitor):
    visitor = new_visitor().press("Another flat").press("Compare my place")
    assert "Fill in how many of you share it and the rent" in visitor.says()


def test_numbers_can_be_changed_and_enter_sends_them(new_visitor):
    visitor = new_visitor().press("Estancia").rent(66000).press("Change my numbers")
    box = visitor.page.get_by_label("What's the rent a month?")
    assert box.input_value() == "66000"
    box.fill("60000")
    box.press("Enter")
    assert "₹60,000 a month" in visitor.says()


def test_it_works_without_a_store(new_visitor, monkeypatch):
    monkeypatch.setenv("feedback_token", "")
    visitor = new_visitor()
    visitor.page.wait_for_function("!document.querySelector('.feedback')")  # hidden until it can be kept
    assert "You pay about" in visitor.press("Estancia").rent(66000).says() and "saved" not in visitor.says()


def test_it_works_when_the_server_is_down(new_visitor, github):
    github.works = False
    visitor = new_visitor("compare")
    assert "is the cheapest of the shared flats" in visitor.says()
    visitor.go("My place").press("Estancia").rent(66000).page.get_by_text("couldn't save").wait_for()
    assert "You pay about" in visitor.says()


def test_one_visit_adds_at_most_six(new_visitor, github):
    visitor = new_visitor().press("Estancia")
    for i in range(7):
        visitor.rent(66000 + i)
        visitor.page.get_by_text("Thanks" if i < 6 else "couldn't save").wait_for()
        visitor.press("Change my numbers")
    assert len(github.issues) == 6 and len({json.loads(i["body"].strip("`json\n"))["visit"] for i in github.issues}) == 1


def test_another_flat_and_a_hostel_room(new_visitor, github):
    visitor = new_visitor().press("Another flat").pick("3").rent(8000, whole=False)
    assert "or more a month" in visitor.says() and not github.issues
    visitor.pick("Campus hostel")
    assert "Your room costs" in visitor.says() and "A month" not in visitor.page.locator(".places .mine").inner_text()  # one fee, never a monthly price


def test_the_two_month_bill_is_halved_once(new_visitor, github):
    visitor = new_visitor().press("Estancia")
    visitor.page.locator("summary").click()
    assert "usually" not in visitor.page.get_by_label("Electricity bill for 2 months, whole flat").get_attribute("placeholder")
    visitor.fill("Electricity bill for 2 months, whole flat", 36000).fill("Brokerage, whole flat, paid once", 30000).rent(66000).page.get_by_text("Thanks").wait_for()
    assert saved(github)["electricity"] == 18000 and "brokerage" not in saved(github)
    assert "₹3,000" in visitor.page.locator(".places .mine").inner_text() and "Electricity here is an example" not in visitor.says()
    assert "₹5,000 of brokerage" in visitor.says() and "not just rent" in visitor.says()


@pytest.mark.parametrize("home", ["Estancia", "Another flat", "Campus hostel"])
def test_comparing_with_one_place_or_all(new_visitor, home):
    visitor = new_visitor().press(home)
    if home != "Campus hostel":
        visitor.pick("4").rent(66000 if home == "Estancia" else 25000)
    houses = visitor.page.locator(".house")
    assert houses.count() > 4 and "What's included" in visitor.says()
    for choice in ("A hostel room", "Stanza"):
        visitor.pick(choice)
        lists = visitor.page.locator("select").last
        for i in range(lists.locator("option").count()):
            lists.select_option(index=i)
            assert houses.count() == 2 and re.search(r"would cost|costs about the same|too early to say", visitor.says())
    visitor.pick("A flat")
    for flat in visitor.page.get_by_role("radiogroup", name="Which flat?").get_by_role("radio").all_inner_texts():
        for way in ("Own vehicle", "Walk", "Auto, alone"):  # the pick stays when prices reorder the lists
            visitor.page.get_by_role("radiogroup", name="Which flat?").get_by_role("radio", name=flat).click()
            visitor.pick(way)
            assert flat in visitor.picked() and houses.count() == 2 and flat in visitor.page.locator(".street").inner_text()


# ---- shared links

def test_a_flat_arrives_as_it_was_sent_and_is_never_stored(new_visitor, github):
    visitor = new_visitor().press("Estancia")
    visitor.page.locator("summary").click()
    visitor.fill("Maid, whole flat", 4000).fill("Brokerage, whole flat, paid once", 30000).fill("Electricity bill for 2 months, whole flat", 36000).rent(11000, whole=False)
    visitor.page.get_by_text("Thanks").wait_for()
    visitor.pick("Walk").pick("Girls")
    said, stored = visitor.message(), len(github.issues)
    assert said.startswith("My flat in Estancia costs about ₹") and "not just rent" in said and "groceries" in said and "brokerage=30000" in said
    other = new_visitor(visitor.link())
    total = re.compile(r"The year comes to (₹[\d,]+\+?)")
    assert total.search(other.says())[1] == total.search(visitor.says())[1]
    assert "This place costs about" in other.says() and "You pay about" not in other.says() and {"Walk", "Girls"} <= set(other.picked())
    assert other.link() == visitor.link()
    other.press("Change my numbers")
    assert not other.page.get_by_role("checkbox").is_checked()
    other.press("Compare my place")
    assert "You pay about" in other.says() and len(github.issues) == stored


def test_the_picked_room_arrives(new_visitor):
    visitor = new_visitor().press("Campus hostel")
    visitor.page.locator("select").select_option(index=3)
    visitor.pick("Stanza").page.locator("select").last.select_option(index=0)
    other = new_visitor(visitor.link())
    assert "This room costs" in other.says() and [box.input_value() for box in other.page.locator("select").all()] == ["3", "0"]
    other.pick("Estancia")
    assert "What do you pay in Estancia?" in other.says()
    assert "Your room costs" in other.press("Campus hostel").says() and "Someone sent" not in other.says()


def test_pocket_money_is_in_every_place_and_never_stored(new_visitor, github):
    def totals(visitor):
        return [int(re.sub(r"\D", "", text)) for text in visitor.page.locator(".house").locator("xpath=..").locator("strong").all_inner_texts()]

    plain = new_visitor().press("Estancia").rent(66000)
    visitor = new_visitor().press("Estancia")
    visitor.page.locator("summary").click()
    visitor.fill("Pocket money a month, just mine", 3000).rent(66000).page.get_by_text("Thanks").wait_for()
    assert all("pocket" not in issue["body"].lower() for issue in github.issues)
    assert totals(visitor) == [total + 30000 for total in totals(plain)] and "Pocket money of ₹3,000 a month" in visitor.says()
    assert totals(new_visitor(visitor.link())) == totals(visitor)

    room = new_visitor().press("Campus hostel")
    before = totals(room)
    assert totals(room.fill("Pocket money a month", 3000)) == [total + 30000 for total in before]
    other = new_visitor(room.link())
    assert totals(other) == totals(room) and "₹3,000 a month of pocket money" in other.says()
    other.pick("Estancia").press("Campus hostel")
    assert totals(other) == before  # someone else's pocket money doesn't become theirs


def test_compare_arrives(new_visitor):
    visitor = new_visitor("compare?year=3&who=girls&way=own")
    assert visitor.picked() == ["3rd", "Girls", "Own vehicle"] and visitor.link() == "compare?year=3&who=girls&way=own"


@pytest.mark.parametrize("query", [
    "home=estancia", "home=nowhere&rent=5000&people=4", "home=estancia&rent=-5&people=6", "home=estancia&rent=99999999999999&people=6", "home=estancia&rent=1e5&people=6",
    "home=estancia&rent=١٢٣٤٥&people=6", "home=estancia&rent=11000&people=0", "home=<script>alert(1)</script>&rent=<b>1</b>", "year=9&who=x&way=y&with=z", "home=constructor&with=__proto__",
])
def test_a_bad_link_opens_the_plain_page(new_visitor, query):
    text = new_visitor(f"my-place?{quote(query, safe='=&')}").says()
    assert ("What do you pay in Estancia?" in text or "Where do you live?" in text) and "alert(" not in text


def test_bad_extras_are_dropped(new_visitor):
    evil = quote("<img src=x onerror=alert(1)>")
    visitor = new_visitor(f"my-place?home=abode-valley&rent=10000&people=5&for={evil}&came={evil}&maid={evil}&pick={evil}&with=flat&note={evil}")
    assert "This place costs about" in visitor.says() and "onerror" not in visitor.page.locator("#site").inner_html()


# ---- feedback

def write(visitor, words):
    visitor.page.locator("dialog textarea").fill(words)
    visitor.press("Send feedback")
    said = visitor.page.locator("dialog .alert")
    said.wait_for()
    visitor.page.wait_for_function("!document.querySelector('dialog .submit').disabled")
    return said.inner_text()


def test_feedback_is_sent(new_visitor, github):
    visitor = new_visitor("compare").press("Give feedback")
    assert "Write something first" in write(visitor, "  ") and not github.issues
    visitor.pick("Idea", within="dialog")
    assert "Sent" in write(visitor, "hello")
    assert github.issues[0]["title"] == "Idea (Compare)" and "Wait a few seconds" in write(visitor, "again at once") and len(github.issues) == 1
    visitor.page.keyboard.press("Escape")
    visitor.page.locator("dialog").wait_for(state="detached")


@pytest.mark.parametrize("fault", ["private", "works"])
def test_feedback_says_when_it_was_not_kept(new_visitor, github, fault):
    visitor = new_visitor().press("Seen a wrong price?")
    setattr(github, fault, False)
    assert "didn't send" in write(visitor, "hello") and not github.issues


# ---- the addresses under /api

@pytest.mark.parametrize(("path", "status"), [("/api/prices", 200), ("/api/prices?x=1", 400)])
def test_prices_are_kept_by_the_host_but_not_for_every_query(browser, address, github, path, status):
    reply = browser.new_context().request.get(address + path)
    assert reply.status == status and ("s-maxage" in reply.headers["cache-control"]) == (status == 200)


@pytest.mark.parametrize("sent", [
    {"data": "not json"}, {"data": "[1]"}, {"data": json.dumps({"kind": "Idea", "words": "x" * 20_000, "page": "Compare"})},
    {"data": json.dumps({"kind": "Idea", "words": "x", "page": "Compare"}), "headers": {"Origin": "https://example.com"}},
])
def test_other_senders_are_turned_away(browser, address, github, sent):
    assert browser.new_context().request.post(f"{address}/api/feedback", **sent).status == 400 and not github.issues
