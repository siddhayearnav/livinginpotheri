"""What one person pays for a year in a shared flat, beside each hostel room.

The hostel price is the full fee SRM prints for the academic year, never split into months.
A flat's living costs are counted for `months_compared`, the length of that year. Its rent is
counted twice over: for the `rent_months_per_year` that flats really pay, and for the same
months as the hostel.
"""

import math
from dataclasses import dataclass, field

import pandas as pd

from .schema import MIN_GROUP_SIZE

SOCIETIES = ("Estancia", "Abode Valley", "DCC Aishwarya")
ITEMS = ("cook", "groceries", "maid", "wifi", "water and gas")
# The levels a student can pick: semi is just an AC; partially adds a fridge, bed frames and some other furniture;
# fully has everything. A listing's own "semi-furnished" could mean either of the first two, so it counts as neither.
FURNISHING = {"semi": None, "partially": None, "fully": "furnished"}
FURNISHING_ASKED = ("Estancia", "Abode Valley")
PEOPLE_PER_BEDROOM = 2  # more people than this is marked as crowded


@dataclass
class FlatCost:
    """A year's low and high costs, split by whether flatmates share them."""

    society: str
    bhk: str
    bedrooms: int
    n: int
    rent_median: float
    rent_low: float
    rent_high: float
    deposit_median: float
    people: int | None
    travel: str
    rent_months: float
    rent_is_per_person: bool = False
    shared: dict[str, tuple[float, float]] = field(default_factory=dict)
    personal: dict[str, tuple[float, float]] = field(default_factory=dict)
    missing: list[str] = field(default_factory=list)

    def per_person(self, people: int) -> tuple[float, float]:
        """Shared costs divided by the people in the flat, plus each person's own costs."""
        return tuple(
            sum(v[i] for v in self.shared.values()) / people + sum(v[i] for v in self.personal.values())
            for i in (0, 1)
        )

    def a_month(self, people: int, months: float) -> dict[str, float]:
        """One person's low costs, item by item, in a normal month of living there.

        The year holds more than `months` of these: rent for any months away, and the deposit's lost
        interest and any brokerage, which nobody pays monthly and so are left out here.
        """
        each = {k: v[0] / people for k, v in self.shared.items()} | {k: v[0] for k, v in self.personal.items()}
        return {
            item: amount / (self.rent_months if item in ("rent", "maintenance") else months)
            for item, amount in each.items() if item not in ("interest lost on deposit", "brokerage")
        }

    def break_even(self, hostel_total: float) -> tuple[int | None, int | None]:
        """Fewest people for the flat to cost no more than the hostel, at low and high costs.

        None means no number of people is enough, because one person's own costs alone
        already reach the hostel's price. It is also None when the rent was quoted for one
        place, because that rent doesn't fall as more people join.
        """
        if self.rent_is_per_person:
            return None, None
        answers = []
        for i in (0, 1):
            room = hostel_total - sum(v[i] for v in self.personal.values())
            shared = sum(v[i] for v in self.shared.values())
            answers.append(max(1, math.ceil(shared / room - 1e-9)) if room > 0 else None)
        return tuple(answers)


def assumption_values(table: pd.DataFrame) -> dict[str, float]:
    """Read the assumptions, and stop if one is blank."""
    blank = table.loc[table["value"].str.strip() == "", "name"]
    if len(blank):
        raise ValueError(f"fill in assumptions.csv first: {', '.join(blank)}")
    return dict(zip(table["name"], table["value"].astype(float)))


def flat_cost(
    society: str,
    bhk: str,
    listings: pd.DataFrame,
    living: pd.DataFrame,
    fares: pd.DataFrame,
    bills: pd.DataFrame,
    values: dict[str, float],
    travel: str = "auto",
    rent_months: float | None = None,
) -> FlatCost | None:
    """Build one society's yearly cost, or return None if it has too few listings.

    `travel` is "auto" (taken alone, there and back) or "petrol" (your own vehicle).
    `rent_months` is `rent_months_per_year` unless you give another number.
    A cost nobody has given is listed in `missing` and never treated as zero.
    """
    # Students can't rent a family-only or company-only flat.
    table = listings[
        (listings["society"] == society) & (listings["bhk"] == bhk) & (listings["students_can_rent"] != "no")
    ]
    if len(table) < MIN_GROUP_SIZE:
        return None
    rent_months = rent_months or values["rent_months_per_year"]
    rent = table["rent_monthly_inr"]
    deposit = table["deposit_inr"].fillna(rent * values["deposit_months_of_rent"]).median()
    cost = FlatCost(
        society, bhk, round(float(bhk)),  # the small room in a 2.75 BHK counts, the half in a 2.5 doesn't
        len(table), rent.median(), rent.min(), rent.max(),
        deposit, usual_people(society, values), travel, rent_months,
    )
    cost.shared["rent"] = (rent.median() * rent_months,) * 2
    cost.shared["interest lost on deposit"] = (interest(deposit, values, rent_months),) * 2
    maintenance = (table["rent_plus_maintenance_inr"] - rent).median()
    if pd.isna(maintenance):
        cost.missing.append("maintenance")
    else:
        cost.shared["maintenance"] = (maintenance * rent_months,) * 2
    add_living_costs(cost, living, fares, bills, values)
    return cost


def interest(deposit: float, values: dict[str, float], months: float) -> float:
    """What the deposit would have earned in a bank while the landlord held it."""
    return deposit * values["deposit_interest_rate"] / 100 * months / 12


def usual_people(society: str, values: dict[str, float]) -> int | None:
    people = values.get(f"people_{society.lower().replace(' ', '_')}")
    return int(people) if people else None


def place_cost(
    society: str,
    vacancies: pd.DataFrame,
    living: pd.DataFrame,
    fares: pd.DataFrame,
    bills: pd.DataFrame,
    values: dict[str, float],
    travel: str = "auto",
    rent_months: float | None = None,
) -> FlatCost | None:
    """The same yearly cost, starting from rents quoted for one place in a shared flat."""
    table = vacancies[vacancies["society"] == society]
    if len(table) < MIN_GROUP_SIZE:
        return None
    rent_months = rent_months or values["rent_months_per_year"]
    rent = pd.to_numeric(table["rent_per_person_inr"])
    deposit = pd.to_numeric(table["deposit_per_person_inr"])
    deposit = deposit.fillna(rent * values["deposit_months_of_rent"]).median()
    cost = FlatCost(
        society, "one place", 0, len(table), rent.median(), rent.min(), rent.max(),
        deposit, usual_people(society, values), travel, rent_months, True,
    )
    cost.personal["rent"] = (rent.median() * rent_months,) * 2
    cost.personal["interest lost on deposit"] = (interest(deposit, values, rent_months),) * 2
    add_living_costs(cost, living, fares, bills, values)
    return cost


def add_living_costs(
    cost: FlatCost,
    living: pd.DataFrame,
    fares: pd.DataFrame,
    bills: pd.DataFrame,
    values: dict[str, float],
) -> None:
    """Add food, help, bills and travel, or list each one that nobody has given."""
    society, months = cost.society, values["months_compared"]

    def monthly(item):
        rows = living[living["society"].isin([society, "all societies"]) & (living["item"] == item)]
        if rows.empty or rows.iloc[0]["cost_covers"] == "not stated":
            return None, None
        row = rows.iloc[0]
        amounts = (float(row["cost_low_inr"]) * months, float(row["cost_high_inr"]) * months)
        return amounts, cost.shared if row["cost_covers"] == "whole flat" else cost.personal

    for item in ITEMS:
        amounts, group = monthly(item)
        if amounts is None:
            cost.missing.append(item)
        else:
            group[item] = amounts

    bill = bills[bills["society"] == society]
    if bill.empty:
        cost.missing.append("electricity")
    else:
        row = bill.iloc[0]
        cost.shared["electricity"] = tuple(
            float(row[c]) / float(row["months_per_bill"]) * months
            for c in ("lowest_bill_inr", "highest_bill_inr")
        )

    if cost.travel == "petrol":
        amounts, _ = monthly("petrol")
        if amounts is None:
            cost.missing.append("petrol")
        else:
            cost.personal["petrol"] = amounts
    else:
        fare = fares[(fares["society"] == society) & (fares["fare_covers"] != "not stated")]
        if fare.empty:
            cost.missing.append("autos")
        else:
            row = fare.iloc[0]
            trips = (2 if row["trip"] == "one way" else 1) * values["campus_days_per_month"] * months
            cost.personal["autos"] = (float(row["fare_low_inr"]) * trips, float(row["fare_high_inr"]) * trips)


def starting_values(
    society: str,
    listings: pd.DataFrame,
    vacancies: pd.DataFrame,
    living: pd.DataFrame,
    fares: pd.DataFrame,
    bills: pd.DataFrame,
    values: dict[str, float],
) -> dict:
    """What the calculator shows before anyone edits it: a number halfway between low and high.

    A figure nobody has given stays blank, so the reader has to fill it in.
    """
    def halfway(low, high):
        return (float(low) + float(high)) / 2

    sizes = listings.loc[listings["society"] == society, "bhk"].value_counts()
    bhk = sizes.index[0] if len(sizes) else "2"
    flat = flat_cost(society, bhk, listings, living, fares, bills, values)
    place = place_cost(society, vacancies, living, fares, bills, values)
    row = {
        "society": society, "bhk": bhk, "people": usual_people(society, values),
        "n_flats": flat.n if flat else 0, "rent_flat": flat.rent_median if flat else None,
        "deposit_flat": flat.deposit_median if flat else None,
        "n_places": place.n if place else 0, "rent_place": place.rent_median if place else None,
        "deposit_place": place.deposit_median if place else None,
    }
    for item in (*ITEMS, "petrol"):
        rows = living[living["society"].isin([society, "all societies"]) & (living["item"] == item)]
        row[item] = halfway(*rows.iloc[0][["cost_low_inr", "cost_high_inr"]]) if len(rows) else None
    bill, fare = bills[bills["society"] == society], fares[fares["society"] == society]
    row["electricity"] = row["fare"] = None
    if len(bill):
        # One month for the whole flat, although the real bill comes every two.
        row["electricity"] = halfway(*bill.iloc[0][["lowest_bill_inr", "highest_bill_inr"]]) / float(
            bill.iloc[0]["months_per_bill"]
        )
    if len(fare):
        row["fare"] = halfway(*fare.iloc[0][["fare_low_inr", "fare_high_inr"]])
    return row


def rents_by_furnishing(listings: pd.DataFrame, living, fares, bills, values: dict[str, float]) -> pd.DataFrame:
    """The middle rent and deposit at each furnishing level, blank where there are too few rents to show."""
    rows = []
    for society in FURNISHING_ASKED:
        here = listings[listings["society"] == society]
        if here.empty:
            continue
        bhk = here["bhk"].value_counts().index[0]
        for level, word in FURNISHING.items():
            flat = flat_cost(society, bhk, here[here["furnishing"] == word], living, fares, bills, values) if word else None
            rows.append({
                "society": society, "furnishing": level,
                "rent_flat": flat.rent_median if flat else None, "deposit_flat": flat.deposit_median if flat else None,
            })
    return pd.DataFrame(rows, columns=["society", "furnishing", "rent_flat", "deposit_flat"])


def cost_from_inputs(given: dict) -> FlatCost:
    """Turn the calculator's inputs into the same yearly cost the results use.

    Monthly amounts are for the whole flat, except groceries, the cook and travel. A blank
    (None) is named as missing and never treated as zero. Brokerage and pocket money are the
    exceptions: they only count when they are given. Brokerage is paid once, and pocket money is each
    person's own, every month.
    """
    rent_months, months = given["rent_months"], given["months"]
    cost = FlatCost(
        given.get("society", ""), given.get("bhk", ""), 0, 0, given["rent"], given["rent"], given["rent"],
        given["deposit"] or 0, given["people"], given["travel"], rent_months, given["rent_is_per_person"],
    )
    own_rent = given["rent_is_per_person"]
    rent_side = cost.personal if own_rent else cost.shared
    lost = None if given["deposit"] is None else interest(
        given["deposit"], {"deposit_interest_rate": given["interest_rate"]}, rent_months
    )
    fares = given["fare"]
    travel = fares if given["travel"] != "auto" or fares is None else fares * 2 * given["campus_days"]
    for group, item, amount, count in (
        (rent_side, "rent", given["rent"], rent_months),
        (rent_side, "interest lost on deposit", lost, 1),
        (cost.shared, "maintenance", given["maintenance"], rent_months),
        (cost.shared, "electricity", given["electricity"], months),
        (cost.shared, "maid", given["maid"], months),
        (cost.shared, "wifi", given["wifi"], months),
        (cost.shared, "water and gas", given["water and gas"], months),
        (cost.personal, "groceries", given["groceries"], months),
        (cost.personal, "cook", given["cook"], months),
        (cost.personal, "travel", travel, months),
    ):
        if amount is None:
            cost.missing.append(item)
        else:
            group[item] = (amount * count,) * 2
    if given.get("brokerage"):
        rent_side["brokerage"] = (given["brokerage"],) * 2
    if given.get("pocket money"):
        cost.personal["pocket money"] = (given["pocket money"] * months,) * 2
    return cost


def private_hostel_cost(given: dict) -> FlatCost:
    """One person's year at a private hostel that charges per bed, using the same rules."""
    return cost_from_inputs({
        "rent": given["price"], "rent_is_per_person": True, "people": 1, "rent_months": given["months"],
        "maintenance": 0, "maid": 0, "wifi": 0, "water and gas": 0, "groceries": 0, "cook": 0,
        "pocket money": given.get("pocket money"),
        **{k: given[k] for k in ("deposit", "interest_rate", "months", "electricity", "travel", "fare", "campus_days")},
    })


def which_is_cheaper(flat: float, flat_missing: list, other: float, other_missing: list) -> str:
    """Return flat, other, same or unclear.

    A total with a blank cost is a minimum. It can lose the comparison, but it can't win.
    """
    if flat <= other and flat_missing or other <= flat and other_missing:
        return "unclear"
    if abs(flat - other) < 0.02 * other and not flat_missing and not other_missing:
        return "same"
    return "flat" if flat < other else "other"


def verdict(cost: tuple[float, float], hostel_total: float, missing: list[str]) -> str:
    """Compare a flat's low and high cost with a hostel's price, without overclaiming."""
    low, high = cost
    if low > hostel_total:
        return "flat costs more"  # still true when a cost is missing, since it only adds
    if missing:
        return "depends on the missing costs"
    return "flat costs less" if high < hostel_total else "depends on your bills"


def compare(cost: FlatCost, hostels: pd.DataFrame, months: float) -> pd.DataFrame:
    """One row per hostel room type, beside this flat with its usual number of people."""
    rows = []
    for room in hostels.to_dict("records"):
        total = float(room["total_inr"])
        fewest_low, fewest_high = cost.break_even(total)
        row = {
            "society": cost.society, "bhk": cost.bhk, "n_listings": cost.n, "travel": cost.travel,
            "rent_months": cost.rent_months,
            "student_group": room["student_group"], "hostel": room["hostel"], "ac": room["ac"],
            "washroom": room["washroom"], "sharing_min": room["sharing_min"],
            "sharing_max": room["sharing_max"], "on_campus": room["on_campus"], "hostel_total_inr": total,
            "people_needed_low_cost": fewest_low,
            # With a cost missing there is no upper figure, only "at least this many".
            "people_needed_high_cost": None if cost.missing else fewest_high,
            "crowded_above": cost.bedrooms * PEOPLE_PER_BEDROOM or None,
            "missing_costs": ", ".join(cost.missing),
        }
        if cost.people:
            low, high = cost.per_person(cost.people)
            row |= {
                "people": cost.people, "flat_low_inr": low, "flat_high_inr": high,
                "verdict": verdict((low, high), total, cost.missing),
                "left_for_missing_per_month_inr": (total - low) / months if cost.missing and low <= total else None,
            }
        rows.append(row)
    return pd.DataFrame(rows)
