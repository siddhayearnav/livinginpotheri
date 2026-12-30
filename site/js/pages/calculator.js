// Calculator: one person's year in a shared flat, beside the campus hostels' own prices.
import { bedCost, cheaper, flatCost, rupees } from "../money.js";
import { ASSUMED, BEDS, feeRows, moreThanRent, sharing, SHORT, starts } from "../options.js";
import { S } from "../state.js";
import { caption, choose, electricityNote, esc, grow, hostelGroup, more, number, priceNote, select, table, whoBox, yearBox } from "../ui.js";

const OTHER = "Another flat", LEVELS = { "Not sure": null, Semi: "semi", Partially: "partially", Fully: "fully" };
const TRAVEL = { "Auto, alone": "auto", "Own vehicle": "petrol", Walk: "walk" };
const EVERYWHERE = ["wifi", "water and gas", "petrol", "groceries"];

const pick = (key, first) => S.picks[key] ?? first;
const bedName = (r) => `${r.residence}, ${{ 1: "a single room", 2: "a double room", 3: "a triple room" }[r.beds_per_room] ?? `${r.beds_per_room} sharing`}`;
const roomName = (r) => `${r.hostel}, ${r.ac === "yes" ? "AC" : "non-AC"}, ${sharing(r)} sharing`;
const add = (values) => values.reduce((sum, value) => sum + (value ?? 0), 0);

/** A box and its number. `first` is what it opens with, or null when nobody has given one. */
function box(key, label, first, settings = {}) {
  const value = key in S.picks ? S.picks[key] : first;
  return [value, number(key, label, value, { ...settings, hint: settings.hint ?? "fill this in" })];
}

export function view() {
  const society = pick("calc-society", "Abode Valley"), against = pick("calc-against", "A campus hostel"), stanza = against === "Stanza Living";
  const group = hostelGroup(), rooms = feeRows(group), usual = starts().find((s) => s.society === society);
  const basis = pick("calc-basis", "the whole flat"), mine = basis === "just my place", end = mine ? "place" : "flat";
  const furnished = S.prices.furnishing.some((r) => r.society === society);
  const level = !mine && furnished ? LEVELS[pick(`calc-${society}-furnishing`, "Not sure")] : null;

  /** The number a box opens with, or null. */
  const start = (name) => {
    if (society === OTHER) return EVERYWHERE.includes(name) ? starts()[0][name] : null;
    if (level && (name === "rent_flat" || name === "deposit_flat")) return S.prices.furnishing.find((r) => r.society === society && r.furnishing === level)[name];
    if ((name.endsWith("_flat") && usual.n_flats < 5) || (name.endsWith("_place") && usual.n_places < 5)) return null; // the project hides any figure that rests on fewer than 5 rents
    return usual[name] ?? null;
  };
  const amount = (label, name, step = 100, help = "", first = start(name)) => box(`calc-${society}-${basis}-${level ? `${level}-` : ""}${name}`, label, first === null ? null : Math.round(first), { step, help });
  const pair = (left, right) => `<div class=pair><div>${left}</div><div>${right}</div></div>`;

  // the boxes
  let bed, room, bedPick = "";
  if (stanza) {
    const at = pick("calc-bed", Math.max(0, BEDS.findIndex((r) => r.society === "Abode Valley")));
    bed = BEDS[at];
    bedPick = select("calc-bed", "Stanza Living room", BEDS.map(bedName), at);
  } else {
    const comfortable = rooms.filter((r) => r.ac === "yes" && r.washroom === "attached").sort((a, b) => a.total_inr - b.total_inr); // the cheapest of these opens first
    const at = pick(`calc-room-${group}`, Math.max(0, rooms.indexOf(comfortable[0])));
    room = rooms[at];
    bedPick = select(`calc-room-${group}`, "Hostel room", rooms.map(roomName), at);
  }
  const [rent, rentBox] = amount(mine ? "My rent a month" : "Rent a month", `rent_${end}`, 500);
  const [people, peopleBox] = box(`calc-${society}-people`, "People, counting you", start("people"), { least: 1, most: 15 });
  let rentNote = "";
  if (society !== OTHER && start(`rent_${end}`) !== null) rentNote = caption(`${rupees(start(`rent_${end}`))} is the middle rent we found for ${mine ? "one place" : level ? `a whole flat, ${level} furnished` : "a whole flat"}. Change it to yours.`);
  else if (level) rentNote = caption(`We don't have enough rents for an ${SHORT[society]} flat that's ${level} furnished yet. Put in the rent you were told.`);
  const way = pick("calc-way", "Auto, alone"), travel = TRAVEL[way];
  let fare = 0, fareBox = "", days = 0, daysBox = "";
  if (travel === "auto") {
    [fare, fareBox] = amount("Auto fare, one way", "fare", 10);
    [days, daysBox] = box("calc-days", "Days on campus a month", ASSUMED.campus_days_per_month, { most: 31 });
  } else if (travel === "petrol") [fare, fareBox] = amount("Petrol a month", "petrol", 100, "About ₹350 to ₹400 a week. Buying, insuring and servicing the vehicle are left out.");
  const [groceries, groceriesBox] = amount("Groceries, my share", "groceries"), [cook, cookBox] = amount("Cook, my share", "cook"), [maid, maidBox] = amount("Maid, whole flat", "maid");
  const [wifi, wifiBox] = amount("Wi-Fi, whole flat", "wifi"), [water, waterBox] = amount("Water and gas, whole flat", "water and gas", 50), oneMonth = start("electricity");
  const [bill, billBox] = amount("Electricity bill for 2 months, whole flat", "electricity", 500, "The bill comes every two months and depends on how much you use.", oneMonth && oneMonth * 2);
  const electricity = bill === null ? null : bill / 2;
  const [deposit, depositBox] = amount(mine ? "My deposit" : "Deposit", `deposit_${end}`, 5000), [maintenance, maintenanceBox] = amount("Maintenance a month, whole flat", "maintenance", 100, "", 0);
  const [rate, rateBox] = box("calc-rate", "Bank interest rate, %", ASSUMED.deposit_interest_rate, { step: 0.25, most: 15 });
  const [brokerage, brokerageBox] = box(`calc-${society}-${basis}-brokerage`, mine ? "My brokerage, paid once" : "Brokerage, whole flat, paid once", null, { step: 500, hint: "optional", help: "Leave it empty if you didn't pay any." });
  const [rentMonths, rentMonthsBox] = box("calc-rent-months", "Months of rent you pay", ASSUMED.rent_months_per_year, { least: 1, most: 12 });
  const [months, monthsBox] = box("calc-months", "Months you live there", ASSUMED.months_compared, { least: 1, most: 12, help: "An estimate of the university's academic year." });
  const ownMoney = (key, label, first) => box(key, label, first, { step: 500, most: 1e5, hint: "optional" });
  const [pocket, pocketBox] = ownMoney("calc-pocket", "A month, in the flat", null), [roomPocket, roomPocketBox] = ownMoney("calc-room-pocket", `A month, in ${stanza ? "Stanza" : "the hostel"}`, pocket);
  let bedPower = null, bedDeposit = null, bedFare = 0, extras = "";
  if (stanza) {
    let powerBox, stanzaDepositBox, bedFareBox = "";
    [bedPower, powerBox] = box("calc-bed-power", "Electricity a month, my share", null, { step: 100 });
    [bedDeposit, stanzaDepositBox] = box("calc-bed-deposit", "Stanza deposit", null, { step: 1000 });
    if (travel === "auto") [bedFare, bedFareBox] = box(`calc-bed-fare-${bed.residence}`, "Auto from Stanza, one way", bed.society === "Abode Valley" ? Math.trunc(starts().find((s) => s.society === "Abode Valley").fare) : null, { step: 10 });
    else if (travel === "petrol") bedFare = fare;
    extras = more("calc-extras", "Stanza Living's extras", pair(powerBox + stanzaDepositBox, bedFareBox) + caption("Stanza's page gives no deposit and no typical electricity bill, so these start blank."), true);
  }
  const boxes = `<div class=boxes>${choose("calc-society", "Where is the flat?", ["Abode Valley", "Estancia", "DCC Aishwarya", OTHER], society, { name: (s) => SHORT[s] ?? "Other" })}
    ${choose("calc-against", "Compare it with", ["A campus hostel", "Stanza Living"], against)}${yearBox()}${whoBox()}${bedPick}
    ${choose("calc-basis", "The rent I know is for", ["the whole flat", "just my place"], basis)}
    ${!mine && furnished ? choose(`calc-${society}-furnishing`, "How furnished is it?", Object.keys(LEVELS), pick(`calc-${society}-furnishing`, "Not sure")) + caption("Semi is just an AC. Partially adds a fridge, bed frames and some other furniture. Fully has everything.") : ""}
    ${pair(rentBox, peopleBox)}${rentNote}${choose("calc-way", "Getting to campus", Object.keys(TRAVEL), way)}${fareBox && pair(fareBox, daysBox)}
    ${more("calc-bills", "Food, help and bills", `${pair(groceriesBox + maidBox + wifiBox, cookBox + billBox + waterBox)}${society === "DCC Aishwarya" ? caption("Aishwarya's electricity is approximate: about ₹4,000 for two months in one flat of 4.") : ""}${caption("All are for one month, except the electricity bill, which comes every two months. The one here is an example, so put in yours. Eating out and deliveries are left out.")}`)}
    ${more("calc-deposit", "Deposit, brokerage, maintenance and months", pair(depositBox + maintenanceBox + rateBox, brokerageBox + rentMonthsBox + monthsBox) + caption("You get the deposit back, so only the interest it would have earned counts. Brokerage varies, so it's left out unless you add it."))}
    ${more("calc-own", "Pocket money, if you want to count it", pair(pocketBox, roomPocketBox) + caption("What you spend on yourself, like eating out, trips and shopping. It's just yours, so it isn't split. The second box copies the first until you change it."))}${extras}</div>`;
  const page = (answer, buildings, ground) => `<main><div class=sky><div class=calc><div class=answer>${answer}</div><div class=two>${boxes}<div class=buildings>${buildings}</div></div></div></div>${ground && `<div class=ground>${ground}</div>`}</main>`;
  if (rent === null || people === null) {
    const blanks = [rent === null && "the rent", people === null && "how many people share"].filter(Boolean);
    return page(`<h1>Fill in ${blanks.join(" and ")}</h1><p class=lead>We don't have that for this flat yet, so the answer starts with you.</p>`, "", "");
  }

  // the answer
  const cost = flatCost({
    rent, rentIsMine: mine, deposit, interestRate: rate, rentMonths, months, maintenance, electricity, maid, wifi, "water and gas": water, groceries, cook, travel, fare, campusDays: days, brokerage, "pocket money": pocket,
  });
  const roomYear = (roomPocket ?? 0) * months;
  let hostel, hostelMissing = [], hostelMonth = null, hostelName, hostelWhat, hostelFloors; // the campus charges one fee for the year, so it isn't split into months
  if (stanza) {
    const paid = bedCost({ price: bed.price_per_bed_month_inr, deposit: bedDeposit, interestRate: rate, months, electricity: bedPower, travel, fare: bedFare, campusDays: days, "pocket money": roomPocket });
    const items = { ...paid.shared, ...paid.personal };
    [hostel, hostelMissing, hostelMonth] = [paid.perPerson(1), paid.missing, add(Object.values(paid.aMonth(1, months)))];
    [hostelName, hostelWhat] = ["Stanza", `${bedName(bed)}, ${months} months`];
    hostelFloors = { Bed: items.rent, Extras: add([items.electricity, items["interest lost on deposit"]]), Travel: items.travel ?? 0, "Pocket money": items["pocket money"] };
  } else {
    [hostel, hostelName, hostelWhat] = [room.total_inr + roomYear, room.hostel, `${room.hostel}, room and mess`];
    hostelFloors = { Mess: room.mess_fee_inr, Room: room.hostel_fee_inr, "Pocket money": roomYear };
  }
  const total = cost.perPerson(people), month = cost.aMonth(people, months), monthTotal = add(Object.values(month)), gap = rupees(Math.abs(hostel - total));
  const orMore = cost.missing.length || hostelMissing.length ? " or more" : "", plus = cost.missing.length ? "+" : "";
  const say = {
    unclear: "Too early to say: some costs are blank", same: "The flat and the room cost about the same",
    flat: `The flat is cheaper by ${gap}${orMore}`, other: `${stanza ? "Stanza" : "The hostel"} is cheaper by ${gap}${orMore}`,
  }[cheaper(total, cost.missing, hostel, hostelMissing)];
  const needed = cost.breakEven(hostel);
  let note = mine ? "Your rent is for one place, so it stays the same however many people share."
    : needed === null ? "No number of flatmates would make this flat match the room. Your own food and travel already cost more."
      : needed > 15 ? "It would take more than 15 people to match the room."
        : hostelMissing.length ? `With <b>${needed} people</b> or more, counting you, the flat matches the Stanza costs we know.`
          : `The flat matches the room with <b>${needed} ${needed === 1 ? "person" : "people"}</b> or more, counting you.`;
  if (cost.missing.length) note += ` Still blank for the flat: ${cost.missing.join(", ")}. Its real cost is higher.`;
  if (hostelMissing.length) note += ` Still blank for Stanza: ${hostelMissing.join(", ")}. Its real cost is higher.`;
  const answer = `<h1>${say}</h1><p class=lead>Your share is about <b>${rupees(monthTotal)}${plus} a month</b>, or ${rupees(total)}${plus} for the year${brokerage ? ", with brokerage" : ""}. ${moreThanRent(cost)} ${note}</p>`;

  const share = (...items) => add(items.map((item) => cost.shared[item])) / people + add(items.map((item) => cost.personal[item]));
  const floors = {
    [brokerage ? "Rent,<br>brokerage" : "Rent"]: share("rent", "interest lost on deposit", "maintenance", "brokerage"), "Bills, maid": share("electricity", "wifi", "water and gas", "maid"),
    "Food, cook": share("groceries", "cook"), Travel: share("travel"), "Pocket money": share("pocket money"),
  };
  const tallest = Math.max(total, hostel);
  const buildings = `<div class=pairs data-whole>${building("Your share of the flat", total, monthTotal, floors, cost.missing, "mine", tallest)}${building(hostelWhat, hostel, hostelMonth, hostelFloors, hostelMissing, "hostel", tallest, roomYear)}</div>`;
  return page(answer, buildings, `${priceNote()}${everyRoom(rooms, room, group, total, plus, roomYear)}${mine ? "" : flatmates(cost, people, hostel, needed, `${hostelName} ${rupees(hostel)}${hostelMissing.length ? "+" : ""}`)}
    <h2>What Stanza Living charges</h2><p>Stanza charges per bed each month, so the last column is ${months} months of it. That leaves out electricity, the deposit and travel. Wi-Fi, cleaning and laundry are included, and so are meals, according to Stanza.</p>
    ${table(["Room", "Area", "A month", `${months} months`], BEDS.map((r) => [bedName(r), r.society ?? r.locality, rupees(r.price_per_bed_month_inr), `${rupees(r.price_per_bed_month_inr * months)}+`]), [2, 3])}
    <p>These are the starting prices on Stanza's own pages on 26 December 2026, so yours may be higher. The shortest stay is 3 months.</p>
    ${moneyGoes(cost, people, month, monthTotal, total, plus, months, rentMonths - months, brokerage)}`);
}

/** The share of the picture this floor took before the last change, so it can move from there. */
function was(name, part) {
  const old = S.heights[name] ?? part;
  S.heights[name] = part;
  return `--was:${old.toFixed(4)}`;
}

/** A building whose floors are costs. A dashed top floor holds whatever nobody knows yet. */
function building(name, total, month, floors, missing, kind, tallest, pocket = 0) {
  const first = `${kind} total` in S.heights ? "" : " first", plus = missing.length ? "+" : "";
  grow(`${kind} total`, total);
  let rows = Object.entries(floors).filter(([, value]) => value).map(([floor, value]) => {
    const part = value / tallest;
    return `<div style="height:calc(var(--full)*${part.toFixed(4)});--part:${part.toFixed(4)};${was(`${kind} ${floor}`, part)}"><span>${floor}</span><b>${rupees(value)}</b></div>`;
  }).join("");
  if (plus) rows += `<div class=gap>Not known yet: ${esc(missing.join(", "))}</div>`;
  return `<div class="b ${kind}"><strong>${rupees(total)}${plus}</strong><em>${month === null ? `one fee for the year${pocket ? ", and pocket money" : ""}` : `${rupees(month)}${plus} a month`}</em><div class="floors${first}">${rows}</div><b>${esc(name)}</b></div>`;
}

function everyRoom(rooms, room, group, total, plus, pocket) {
  const listed = [[total, null], ...rooms.map((r) => [r.total_inr + pocket, r])], tallest = Math.max(...listed.map(([price]) => price));
  let row = "", list = "";
  for (const [price, r] of listed) {
    const kind = !r ? "flat" : r === room ? "picked" : "", name = r ? roomName(r) : "Your share of the flat", sign = r ? "" : plus;
    const extra = r ? `${r.washroom} washroom${r.on_campus === "yes" ? "" : ", off campus"}` : "";
    row += `<div class="${kind}" title="${esc(name)}${extra && ", "}${extra}: ${rupees(price)}${sign}"><div class=up><strong>${(price / 100000).toFixed(2)}${sign}</strong><u style="height:${((196 * price) / tallest).toFixed(0)}px"></u></div><span>${esc(name)}</span></div>`;
    list += `<div class="room ${kind}"><div><em>${esc(name)}</em> <span>${extra}</span></div><b>${rupees(price)}${sign}</b></div>`;
  }
  return `<h2>Your flat beside every hostel room</h2><p>Full fees for the 2026-27 year in lakh rupees, room and mess together${pocket ? " with your pocket money" : ""}, for ${esc(group[0].toLowerCase() + group.slice(1))}. The bright building is your flat.</p><div><div class=row13>${row}</div><div class=rooms>${list}</div></div>`;
}

/** One person's cost for each number of people, as a line with a dot for each, and the hostel as a dashed line across. */
function flatmates(cost, people, hostel, needed, rule) {
  const last = Math.min(15, Math.max(8, people + 1, (needed ?? 0) + 1)), all = Array.from({ length: last }, (_, i) => [i + 1, cost.perPerson(i + 1)]);
  const shares = all.filter(([p, value]) => value <= Math.max(all[1][1] * 1.05, hostel * 1.1) || p === people), first = shares[0][0], most = shares.at(-1)[0];
  const top = Math.max(...shares.map(([, value]) => value), hostel) * 1.04, step = [25e3, 5e4, 1e5, 2e5, 5e5, 1e6, 2e6, 5e6].find((s) => top / s <= 6) ?? top;
  const across = (p) => ((p - first + 0.5) / (most - first + 1)) * 100, up = (value) => (value / top) * 100;
  const grid = Array.from({ length: Math.floor(top / step) + 1 }, (_, i) => `<s style="bottom:${up(i * step).toFixed(2)}%"><em>₹${i ? `${(i * step) / 100000} lakh` : 0}</em></s>`).join("");
  const dots = shares.map(([p, value]) => `<i class="${p === people ? "you " : ""}${across(p) > 70 ? "left" : ""}" tabindex=0 style="left:${across(p).toFixed(2)}%;bottom:${up(value).toFixed(2)}%" data-say="${p} ${p === 1 ? "person" : "people"}: ${rupees(value)} each">${p === people ? `<b>${rupees(value)}</b>` : ""}</i>`).join("");
  const said = `Cost for each person, from ${rupees(shares[0][1])} with ${first} to ${rupees(shares.at(-1)[1])} with ${most}. ${rule}.`;
  return `<h2>What each extra flatmate saves</h2><p class=rule>${esc(rule)}</p><div class=sharing role=group aria-label="${esc(said)}"><div class=plot>${grid}<svg viewBox="0 0 100 100" preserveAspectRatio=none aria-hidden=true><polyline points="${shares.map(([p, value]) => `${across(p).toFixed(2)},${(100 - up(value)).toFixed(2)}`).join(" ")}" fill=none stroke="#ff8f6b" stroke-width=2 vector-effect=non-scaling-stroke></polyline></svg><u style="bottom:${up(hostel).toFixed(2)}%"></u>${dots}</div>
    <div class=under>${Array.from({ length: most - first + 1 }, (_, i) => `<span>${first + i}</span>`).join("")}</div><p>People in the flat</p></div>${caption("The bright dot is your flat. Bills are kept the same as people join, though more people do use more power.")}`;
}

function moneyGoes(cost, people, month, monthTotal, total, plus, months, away, brokerage) {
  const name = (item) => ({ wifi: "Wi-Fi", electricity: "Electricity*" })[item] ?? item[0].toUpperCase() + item.slice(1);
  const lines = (group, by, tail) => Object.entries(group).filter(([, value]) => value).map(([item, value]) => [name(item) + tail, item in month ? rupees(month[item]) : "not monthly", rupees(value / by)]);
  return `<h2>Where your money goes</h2>${table(["Your share of the flat", "A month", "A year"], [
    ...lines(cost.shared, people, `, split by ${people}`), ...lines(cost.personal, 1, ""), ...cost.missing.map((item) => [name(item), "blank", "not counted"]), ["Total", `${rupees(monthTotal)}${plus}`, `${rupees(total)}${plus}`],
  ], [1, 2])}${electricityNote()}
  <p>A month is a normal month of living there. The year has ${months} of them${away > 0 ? `, rent for ${away} more ${away === 1 ? "month" : "months"} while you're away,` : ""} and the interest your deposit would have earned${brokerage ? ", plus the brokerage, paid once" : ""}. Campus hostels charge one fee for the year, so they have no monthly price.</p>
  <p>The starting numbers for bills and help come from one or two people, not a survey. Electricity varies most: one Estancia flat paid from ₹20,000 to ₹55,000 for two months, and Aishwarya's figure is approximate. The hostel fee includes normal electricity and meals, but not optional laundry.</p>`;
}
