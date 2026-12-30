"""Checks for links that carry a comparison. Every number here is SYNTHETIC."""

import re
from urllib.parse import parse_qsl, unquote, urlsplit

import pytest
from streamlit.testing.v1 import AppTest

from tests.test_visitors import APP, at_home, fill, github, press, text  # noqa: F401


def message(app) -> str:
    link = app.get("link_button")[0].proto.url
    assert link.startswith("https://wa.me/?text=")
    return unquote(link.split("text=", 1)[1])


def opened(link: str) -> AppTest:
    """Someone else opening the link."""
    parts = urlsplit(link)
    app = AppTest.from_file(str(APP / "app.py"), default_timeout=60)
    app.secrets["feedback_token"] = "made-up"
    app.run()
    for name, value in parse_qsl(parts.query, keep_blank_values=True):
        app.query_params[name] = value
    app.switch_page({"my-place": "views/mine.py", "compare": "views/compare.py"}[parts.path.strip("/")]).run()
    assert not app.exception
    return app


def link_in(words: str) -> str:
    return re.search(r"https://flatorhostel\.streamlit\.app/\S+", words)[0]


def total(app) -> str:
    return re.search(r"The year comes to (₹[\d,]+\+?)", text(app))[1]


def test_a_flat_arrives_as_it_was_sent_and_is_never_stored(github):  # noqa: F811
    app = at_home("Estancia")
    app.number_input(key="mine-Estancia-maid").set_value(4000)
    app.number_input(key="mine-Estancia-brokerage").set_value(30000)
    app.number_input(key="mine-Estancia-two_month_bill").set_value(36000)
    app = fill(app, "Estancia", 11000, "Just my share")
    app.segmented_control(key="mine-way").set_value("Walk").run()
    app.segmented_control(key="mine_who").set_value("Girls").run()
    stored = len(github.issues)
    said = message(app)
    assert said.startswith("My flat in Estancia costs about ₹") and "not just rent" in said and "groceries" in said and "brokerage=30000" in said
    other = opened(link_in(said))
    assert total(other) == total(app) and "This place costs about" in text(other) and "You pay about" not in text(other)
    assert other.segmented_control(key="mine-way").value == "Walk" and other.segmented_control(key="mine_who").value == "Girls"
    assert link_in(message(other)) == link_in(said)
    other = press(other, "Change my numbers")
    assert other.checkbox(key="mine-Estancia-share").value is False
    press(other, "Compare my place")
    assert len(github.issues) == stored


def test_the_picked_room_arrives(github):  # noqa: F811
    app = at_home("Campus hostel")
    app.selectbox[0].select_index(3).run()
    app.segmented_control(key="mine-against").set_value("Stanza").run()
    app.selectbox(key="mine-stanza").select_index(0).run()
    other = opened(link_in(message(app)))
    assert "This room costs" in text(other) and other.selectbox[0].index == 3 and other.selectbox(key="mine-stanza").index == 0


def test_compare_arrives(github):  # noqa: F811
    app = opened("https://flatorhostel.streamlit.app/compare?year=3&who=girls&way=own")
    assert app.segmented_control(key="compare_year").value == "3rd" and app.segmented_control(key="compare-way").value == "Own vehicle"
    assert "year=3&who=girls&way=own" in link_in(message(app))


@pytest.mark.parametrize("query", [
    "home=estancia", "home=nowhere&rent=5000&people=4", "home=estancia&rent=-5&people=6", "home=estancia&rent=99999999999999&people=6", "home=estancia&rent=1e5&people=6",
    "home=estancia&rent=١٢٣٤٥&people=6", "home=estancia&rent=11000&people=0", "home=<script>alert(1)</script>&rent=<b>1</b>", "year=9&who=x&way=y&with=z",
])
def test_a_bad_link_opens_the_plain_page(github, query):  # noqa: F811
    app = opened(f"https://flatorhostel.streamlit.app/my-place?{query}")
    assert "What do you pay in Estancia?" in text(app) or "Where do you live?" in text(app)
    assert "alert(" not in text(app) and "<b>1</b>" not in text(app)


def test_bad_extras_are_dropped(github):  # noqa: F811
    evil = "<img src=x onerror=alert(1)>"
    app = opened(f"https://flatorhostel.streamlit.app/my-place?home=abode-valley&rent=10000&people=5&for={evil}&came={evil}&maid={evil}&pick={evil}&with=flat&note={evil}")
    assert "This place costs about" in text(app) and "onerror" not in text(app) + message(app)


def test_a_sent_hostel_room_gives_way_to_their_own(github):  # noqa: F811
    app = opened("https://flatorhostel.streamlit.app/my-place?home=campus-hostel&year=1&who=boys&room=1")
    assert "This room costs" in text(app)
    app.segmented_control(key="mine_home").set_value("Estancia").run()
    assert "What do you pay in Estancia?" in text(app)
    app.button(key="live-campus-hostel").click().run()
    assert "Your room costs" in text(app) and not app.info


def test_nothing_is_picked_until_they_tap_a_building(github):  # noqa: F811
    app = opened("https://flatorhostel.streamlit.app/my-place")
    assert "Where do you live?" in text(app) and not app.number_input
    app.button(key="live-abode-valley").click().run()
    assert app.segmented_control(key="mine-Abode Valley-people").value == 5
