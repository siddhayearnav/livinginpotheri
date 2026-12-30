// What the two comparison pages share: each option's yearly cost, and the pictures and lists that compare them.
import { FIGURES } from "./made/figures.js";
import { bedCost, flatCost, rupees } from "./money.js";
import { S } from "./state.js";
import { electricityNote, esc, GATE, grow, lot, street, table, windows } from "./ui.js";

export const SHORT = { "Abode Valley": "Abode", "DCC Aishwarya": "Aishwarya", Estancia: "Estancia" };
export const OTHER = "Another flat", HOSTEL = "Campus hostel";
export const ABOUT = { // what each home is, for someone who has never heard of it, in the order they are offered
  "Abode Valley": "Private flats, 0.8 km from the gate. Usually 5 people share one.",
  Estancia: "Private flats, 1.1 km from the gate. Usually 6 people share a 3-bedroom one.",
  "DCC Aishwarya": "Private flats, 1.7 km from the gate. Usually 4 people share a 2-bedroom one.",
  [OTHER]: "Any other flat or house that you rent with friends.",
  [HOSTEL]: "A room in one of the university's own hostels, with the mess.",
};
export const HOMES = Object.keys(ABOUT);
export const WAYS = { "Auto, alone": "auto", "Own vehicle": "petrol", Walk: "walk" };
const TALLEST = 280; // height in pixels of the dearest building

const { assumed, fees, away, beds } = FIGURES;
export const BEDS = beds, ASSUMED = assumed;
export const months = assumed.months_compared;
const year = { interestRate: assumed.deposit_interest_rate, months, campusDays: assumed.campus_days_per_month };

export const starts = () => S.prices.starts;
export const startFor = (home) => starts().find((s) => s.society === home);
const total = (values) => Object.values(values).reduce((sum, value) => sum + value, 0);
export const monthly = (option) => total(option.month);

/** One auto trip or a month's petrol. Null means nobody has given the fare. */
function fareFor(start, travel) {
  if (travel === "walk") return 0;
  start ??= travel === "auto" ? {} : starts()[0]; // petrol is the same everywhere
  return start[travel === "auto" ? "fare" : "petrol"] ?? null;
}

const far = (society) => (society in away ? `${away[society].toFixed(1)} km away` : "distance not known");

/** One person's costs in a month they live there, in the groups the page shows. */
function aMonth(cost, people) {
  const each = cost.aMonth(people, months), get = (...items) => items.reduce((sum, item) => sum + (each[item] ?? 0), 0);
  return {
    Rent: get("rent", "maintenance"), "Food and cook": get("groceries", "cook"), Electricity: get("electricity"), Travel: get("travel"),
    "Maid, Wi-Fi, water, gas": get("maid", "wifi", "water and gas"), "Pocket money": get("pocket money"),
  };
}

/** A sentence naming everything else in a flat's price, so nobody takes it for the rent alone. */
export function moreThanRent(cost) {
  const words = { groceries: ["groceries"], cook: ["a cook"], maid: ["a maid"], electricity: ["electricity"], wifi: ["Wi-Fi"], "water and gas": ["water", "gas"], travel: ["travel"], "pocket money": ["pocket money"] };
  const counted = Object.entries(words).flatMap(([item, names]) => (cost.shared[item] || cost.personal[item] ? names : []));
  if (!counted.length) return "That's the rent alone.";
  return `That's not just rent. It also includes ${counted.slice(0, -1).join(", ")}${counted.length > 1 ? " and " : ""}${counted.at(-1)}.`;
}

/** One flat's costs for one person. `s` holds the whole flat's rent and bills, and each person's own food. */
export function flatOption(s, travel, name, kind = "flat") {
  const cost = flatCost({ ...s, rent: s.rent_flat, rentIsMine: false, deposit: s.deposit_flat ?? null, rentMonths: assumed.rent_months_per_year, maintenance: 0, travel, fare: fareFor(s, travel), ...year });
  return {
    kind, name, detail: `Flat, ${s.people} sharing`, far: far(s.society), society: s.society, total: cost.perPerson(s.people), missing: cost.missing, people: s.people, cost,
    month: aMonth(cost, s.people), once: (s.brokerage || 0) / s.people,
  };
}

/** Each complex with its usual number of flatmates, nearest to campus first, so nothing swaps places when a cost changes. The project hides any figure that rests on fewer than 5 rents. */
export const flatOptions = (travel, pocket = null) =>
  starts().filter((s) => s.n_flats >= 5).map((s) => flatOption({ ...s, "pocket money": pocket }, travel, SHORT[s.society])).sort((a, b) => HOMES.indexOf(a.society) - HOMES.indexOf(b.society));

export const stanzaOptions = (travel, pocket = null) => beds.map((r) => {
  const near = startFor(r.society);
  const cost = bedCost({ price: r.price_per_bed_month_inr, deposit: null, electricity: null, travel, fare: fareFor(near, travel), "pocket money": pocket, ...year });
  return {
    kind: "stanza", name: `Stanza ${{ 1: "single", 2: "double", 3: "triple" }[r.beds_per_room]}`, detail: `${r.residence}, ${r.locality}`, near: Boolean(near), far: near ? far(r.society) : "",
    month: { "Bed, meals, Wi-Fi": r.price_per_bed_month_inr, Travel: (cost.personal.travel ?? 0) / months, "Pocket money": pocket }, total: cost.perPerson(1), missing: cost.missing, people: r.beds_per_room,
  };
});

const ALSO = { Kopperundevi: "Kopperundevi (M Block)" }; // the university's hostel page gives both names, its fee list only the first
/** The fee list for a year and boys or girls, from A to Z with each hostel's rooms together, cheapest first. */
export const feeRows = (group) => fees.filter((r) => r.student_group === group).map((r) => ({ ...r, hostel: ALSO[r.hostel] ?? r.hostel }))
  .sort((a, b) => a.hostel.localeCompare(b.hostel) || a.total_inr - b.total_inr);
export const sharing = (r) => (r.sharing_min === r.sharing_max ? `${r.sharing_min}` : `${r.sharing_min} or ${r.sharing_max}`);

export const hostelOptions = (group, pocket = null) => feeRows(group).map((r) => {
  const onCampus = r.on_campus === "yes";
  return {
    kind: "hostel", name: `${r.hostel}, ${r.ac === "yes" ? "AC" : "non-AC"}`, detail: `${sharing(r)} sharing, ${r.washroom} washroom${onCampus ? "" : ", off campus"}`, total: r.total_inr + (pocket ?? 0) * months,
    far: onCampus ? "On campus" : "Off campus", month: { "Room, full fee": r.hostel_fee_inr, "Mess, full fee": r.mess_fee_inr, [`Pocket money, ${months} months`]: (pocket ?? 0) * months }, missing: [], people: r.sharing_max,
    beds: sharing(r), ac: r.ac === "yes", washroom: r.washroom, onCampus,
  };
});

export const money = (option) => rupees(option.total) + (option.missing.length ? "+" : "");
export const least = (options) => options.reduce((best, o) => (o.total < best.total ? o : best));

/** The rooms that stand for each kind: the cheapest non-AC, the cheapest AC with its own washroom, and Stanza near campus. */
export function usualPicks(rooms, stanza) {
  const inside = rooms.filter((r) => r.onCampus);
  return [least(inside.filter((r) => !r.ac)), least(inside.filter((r) => r.ac && r.washroom === "attached")), stanza.find((r) => r.near)]; // that one's travel cost is known
}

/** Each option with the name and detail to show, outside the gate first. */
export const places = (flats, bed, basic, ac) => [
  ...flats.map((f) => [f, f.name, f.detail]), [bed, "Stanza Living", `Private hostel, ${bed.people} sharing`],
  [basic, "Non-AC hostel", `${basic.name.split(",")[0]}, ${basic.beds} sharing`], [ac, "AC hostel", `${ac.name.split(",")[0]}, ${ac.beds} sharing`],
];

function building(option, name, tallest) {
  const height = (TALLEST * option.total) / tallest;
  const picture = `<strong>${money(option)}</strong>${option.missing.length ? "<div class=open></div>" : ""}<div class="house ${option.kind}" style="height:${height.toFixed(0)}px;${grow(name, height)}">${windows(option.people, height, 6)}</div>`;
  return lot(picture, name, `<span>${option.kind === "flat" ? "Shared flat<br>" : ""}${esc(option.far)}</span>`);
}

export function skyline(shown) {
  const outside = shown.filter(([o]) => o.far !== "On campus").length, tallest = Math.max(...shown.map(([o]) => o.total));
  const lots = shown.map(([o, name]) => building(o, name, tallest));
  lots.splice(outside, 0, GATE);
  return street(lots, "One person's cost for a year in each option", `options lots${shown.length} outside${outside}${outside === 4 ? " inside" : ""}`);
}

/** One place's distance and costs, as a short list. */
function costs(option, name, detail) {
  const line = (label, amount, kind = "") => `<div${kind}><dt>${label}</dt><dd>${amount}</dd></div>`, plus = option.missing.length ? "+" : "";
  let rows = Object.entries(option.month).filter(([, v]) => v).map(([k, v]) => line(k + (k === "Electricity" ? "*" : ""), rupees(v))).join("");
  if (plus) {
    const blank = option.missing.map((item) => ({ "interest lost on deposit": "deposit", wifi: "Wi-Fi" })[item] ?? item).join(", ");
    rows += line(esc(blank[0].toUpperCase() + blank.slice(1)), "not known");
  }
  if (option.kind !== "hostel" && !option.fee) rows += line("A month", rupees(monthly(option)) + plus, " class=sum"); // the campus charges one fee, so it has no monthly price
  if (option.once) rows += line("Brokerage, paid once", rupees(option.once));
  return `<section class="${option.kind}"><h3>${esc(name)}</h3><p>${esc(detail)}<br>${option.far}</p><dl>${rows}${line("A year", money(option), " class=sum")}</dl></section>`;
}

/** What each place in the picture costs, item by item. */
export const placeCosts = (shown, firstLine) => `<h2>What each place costs</h2><p>${firstLine}</p><div class=places>${shown.map((item) => costs(...item)).join("")}</div>${electricityNote()}
  <p>A year in a flat is 12 months of rent and ${months} months of everything else, plus the interest your deposit would have earned. Brokerage varies too much to guess, so it counts only when you add your own. Hostels charge one fee for the academic year. Distances are straight lines to the main gate, so the real trip is longer.</p>
  <a class=next href="/calculator">Change any number in the calculator</a>`;

/** Everything under the picture. `mine` is where the visitor lives, when they have said. */
export function details(shown, rooms, flats, stanza, basic, ac, group, way, firstLine, mine = null, whose = "Where you live") {
  const everything = [...rooms, ...flats, ...stanza, ...(mine ? [mine] : [])].sort((a, b) => a.total - b.total), most = everything.at(-1).total;
  const needed = (flat, room) => {
    const people = flat.cost.breakEven(room.total);
    return people === null ? "Never" : people > 15 ? "Over 15" : people;
  };
  return `${placeCosts(shown, firstLine)}
  <h2>Every option, from cheapest to dearest</h2><p>What one person pays for a year. The campus rooms are for ${esc(group)}.</p>
  <div><div class=key>${mine ? `<span class=mine>${whose}</span>` : ""}<span class=hostel>Campus hostel</span><span class=stanza>Stanza Living</span><span class=flat>Shared flat</span></div>${everything.map((o) =>
    `<div class="bar ${o.kind}"><div class=what>${esc(o.name)}<span>${esc(o.detail)}</span></div><div class=track><u style="width:${((o.total / most) * 100).toFixed(1)}%"></u></div><b>${money(o)}</b></div>`).join("")}</div>
  <p>Stanza totals leave out electricity and the deposit. Fernley House also leaves out autos, because we have no fare from there. A total with a plus sign could move further down this list.</p>
  <h2>What's included in the price</h2>${table(["", "Campus hostel", "Stanza Living", "Shared flat"], [
    ["Food", "Mess included", "Meals included, according to Stanza", "You pay for groceries and a cook"],
    ["Electricity", "Normal use included", "Extra", "Billed every 2 months for what you use, split between flatmates"],
    ["You pay for", "One academic year", "Each month, 3 at least", "12 months of rent"],
    ["Travel", "None from rooms on campus", "Auto, own vehicle or walk", "Auto, own vehicle or walk"],
  ], [], "four")}
  <h2>How many flatmates make it worth it</h2><p>This is how many people must share, counting you, before a flat costs no more than each hostel room. It assumes the travel choice above: ${way.toLowerCase()}.</p>
  ${table(["Flat", "Usual number", `To match non-AC, ${rupees(basic.total)}`, `To match AC, ${rupees(ac.total)}`], [...(mine?.cost ? [mine] : []), ...flats].map((f) => [f.name, f.people, needed(f, basic), needed(f, ac)]), [1, 2, 3])}
  <p>"Never" means your own food and travel already cost more than that room.</p>`;
}
