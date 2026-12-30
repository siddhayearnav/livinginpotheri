"""Checks for the cost rules. The website has them in JavaScript, so both versions must agree. Every number here is SYNTHETIC."""

import json
import random
import shutil
import subprocess

import pytest

from flatorhostel.check_data import ROOT
from flatorhostel.costs import cost_from_inputs, private_hostel_cost, which_is_cheaper
from flatorhostel.text import rupees

INPUTS = {
    "rent": 60000, "rent_is_per_person": False, "people": 6, "deposit": 360000, "interest_rate": 5.0,
    "rent_months": 12, "months": 10, "maintenance": 0, "electricity": 6000, "maid": 3000, "wifi": 1200,
    "water and gas": 600, "groceries": 3000, "cook": 1500, "travel": "auto", "fare": 100, "campus_days": 20,
}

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


def test_pocket_money_is_each_persons_own():
    without, with_it = cost_from_inputs(INPUTS), cost_from_inputs(INPUTS | {"pocket money": 2000})
    assert without.missing == [] == with_it.missing
    for people in (1, 6):
        assert with_it.per_person(people)[0] - without.per_person(people)[0] == pytest.approx(2000 * 10)
    assert with_it.a_month(6, 10)["pocket money"] == 2000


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



def in_the_browser(calls: list) -> list:
    """What the website's own code makes of the same numbers."""
    script = """
import { rupees, flatCost, bedCost, cheaper } from %s;
import { readFileSync } from "node:fs";
const names = { rent_is_per_person: "rentIsMine", interest_rate: "interestRate", rent_months: "rentMonths", campus_days: "campusDays" };
const given = (v) => Object.fromEntries(Object.entries(v).map(([k, x]) => [names[k] ?? k, x]));
const full = (cost, people, months, hostel) => [cost.perPerson(people), cost.missing, cost.aMonth(people, months), cost.breakEven(hostel)];
const run = { rupees, cheaper, flat: (v, p, h) => full(flatCost(given(v)), p, v.months, h), bed: (v, p, h) => full(bedCost(given(v)), p, v.months, h) };
console.log(JSON.stringify(JSON.parse(readFileSync(0)).map(([name, ...values]) => run[name](...values))));
""" % json.dumps((ROOT / "site" / "js" / "money.js").as_uri())
    done = subprocess.run(["node", "--input-type=module", "-e", script], input=json.dumps(calls), capture_output=True, text=True, check=True)
    return json.loads(done.stdout)


def close(ours, theirs) -> bool:
    if isinstance(ours, dict):
        return set(ours) == set(theirs) and all(close(ours[k], theirs[k]) for k in ours)
    if isinstance(ours, float):
        return theirs == pytest.approx(ours)
    return ours == theirs


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
def test_the_website_has_the_same_rules():
    pick, calls, expected = random.Random(5), [], []

    def money(most, blank=0.15):
        return None if pick.random() < blank else pick.randint(0, most)

    def told(cost, people, months, hostel):
        needed = cost.break_even(hostel)[0]
        return [float(cost.per_person(people)[0]), list(cost.missing), {k: float(v) for k, v in cost.a_month(people, months).items()}, needed]

    for _ in range(300):
        people, months, hostel, travel = pick.randint(1, 15), pick.randint(1, 12), pick.randint(50_000, 300_000), pick.choice(["auto", "petrol", "walk"])
        flat = {
            "rent": pick.randint(1000, 100_000), "rent_is_per_person": pick.random() < 0.3, "deposit": money(500_000), "interest_rate": pick.choice([0, 5.5, 6.5]),
            "rent_months": pick.randint(1, 12), "months": months, "maintenance": money(4000, 0), "electricity": money(30_000), "maid": money(5000), "wifi": money(2000),
            "water and gas": money(2000), "groceries": money(6000), "cook": money(3000), "travel": travel, "fare": 0 if travel == "walk" else money(300), "campus_days": pick.randint(0, 31),
            "brokerage": money(50_000, 0.5), "pocket money": money(9000, 0.5),
        }
        calls.append(["flat", flat, people, hostel])
        expected.append(told(cost_from_inputs(flat | {"people": people}), people, months, hostel))
        bed = {"price": pick.randint(5000, 30_000), "months": months, "deposit": money(50_000), "interest_rate": 6.5, "electricity": money(2000), "travel": travel, "fare": flat["fare"], "campus_days": 22, "pocket money": money(9000, 0.5)}
        calls.append(["bed", bed, 1, hostel])
        expected.append(told(private_hostel_cost(bed), 1, months, hostel))
        one, two = pick.randint(1000, 1100), pick.randint(1000, 1100)
        blanks = [pick.choice([[], ["maid"]]) for _ in range(2)]
        calls.append(["cheaper", one, blanks[0], two, blanks[1]])
        expected.append(which_is_cheaper(one, blanks[0], two, blanks[1]))
        amount = pick.choice([pick.uniform(0, 1e7), pick.randint(0, 10**6) + 0.5])
        calls.append(["rupees", amount])
        expected.append(rupees(amount))
    for call, ours, theirs in zip(calls, expected, in_the_browser(calls), strict=True):
        assert all(close(a, b) for a, b in zip(ours, theirs, strict=True)) if isinstance(ours, list) else ours == theirs, (call, ours, theirs)
