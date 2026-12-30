// The price rules: what one person pays for a year in a flat or a private hostel. The same rules as flatorhostel/costs.py.

const half = (value) => (Math.abs(value % 1) === 0.5 ? 2 * Math.round(value / 2) : Math.round(value)); // halves go to the even number, as in the data files

/** An amount the Indian way: 217500 becomes ₹2,17,500. */
export function rupees(value) {
  if (value === null || value === undefined || Number.isNaN(value)) return "";
  const digits = String(half(Math.abs(value)));
  const head = digits.slice(0, -3).replace(/\B(?=(\d\d)+$)/g, ",");
  return (value <= -0.5 ? "-" : "") + "₹" + (head ? `${head},` : "") + digits.slice(-3);
}

const sum = (group) => Object.values(group).reduce((total, amount) => total + amount, 0);

class Cost {
  constructor(rentMonths, rentIsMine) {
    this.rentMonths = rentMonths;
    this.rentIsMine = rentIsMine;
    this.shared = {}; // a year of what the flatmates split
    this.personal = {}; // a year of what each person pays alone
    this.missing = [];
  }

  perPerson(people) {
    return sum(this.shared) / people + sum(this.personal);
  }

  /** One person's costs in a normal month of living there. Nobody pays the lost interest or the brokerage monthly. */
  aMonth(people, months) {
    const each = Object.fromEntries(Object.entries(this.shared).map(([item, amount]) => [item, amount / people]));
    Object.assign(each, this.personal);
    delete each["interest lost on deposit"];
    delete each.brokerage;
    for (const item in each) each[item] /= item === "rent" || item === "maintenance" ? this.rentMonths : months;
    return each;
  }

  /** Fewest people for the flat to cost no more than the hostel. Null means no number is enough. */
  breakEven(hostel) {
    if (this.rentIsMine) return null;
    const room = hostel - sum(this.personal);
    return room > 0 ? Math.max(1, Math.ceil(sum(this.shared) / room - 1e-9)) : null;
  }
}

/** A year's cost. Monthly amounts are for the whole flat, except groceries, the cook and travel. A blank (null) is named as missing, never counted as zero. */
export function flatCost(given) {
  const cost = new Cost(given.rentMonths, given.rentIsMine);
  const rentSide = given.rentIsMine ? cost.personal : cost.shared;
  const { months, rentMonths, fare } = given;
  const lost = given.deposit === null ? null : (((given.deposit * given.interestRate) / 100) * rentMonths) / 12;
  const travel = given.travel !== "auto" || fare === null ? fare : fare * 2 * given.campusDays;
  for (const [group, item, amount, count] of [
    [rentSide, "rent", given.rent, rentMonths], [rentSide, "interest lost on deposit", lost, 1], [cost.shared, "maintenance", given.maintenance, rentMonths],
    [cost.shared, "electricity", given.electricity, months], [cost.shared, "maid", given.maid, months], [cost.shared, "wifi", given.wifi, months],
    [cost.shared, "water and gas", given["water and gas"], months], [cost.personal, "groceries", given.groceries, months],
    [cost.personal, "cook", given.cook, months], [cost.personal, "travel", travel, months],
  ]) {
    if (amount === null || amount === undefined) cost.missing.push(item);
    else group[item] = amount * count;
  }
  if (given.brokerage) rentSide.brokerage = given.brokerage; // paid once, and left out when it isn't given
  if (given["pocket money"]) cost.personal["pocket money"] = given["pocket money"] * months; // each person's own, and left out in the same way
  return cost;
}

/** One person's year at a private hostel that charges per bed. */
export function bedCost(given) {
  return flatCost({ ...given, rent: given.price, rentIsMine: true, rentMonths: given.months, maintenance: 0, maid: 0, wifi: 0, "water and gas": 0, groceries: 0, cook: 0 });
}

/** Returns flat, other, same or unclear. A total with a blank cost is a minimum: it can lose, but it can't win. */
export function cheaper(flat, flatMissing, other, otherMissing) {
  if ((flat <= other && flatMissing.length) || (other <= flat && otherMissing.length)) return "unclear";
  if (Math.abs(flat - other) < 0.02 * other && !flatMissing.length && !otherMissing.length) return "same";
  return flat < other ? "flat" : "other";
}
