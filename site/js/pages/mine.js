// My place: what a student pays where they live now, beside every other option.
import { FIGURES } from "../made/figures.js";
import { cheaper, rupees } from "../money.js";
import * as options from "../options.js";
import { ABOUT, HOMES, HOSTEL, OTHER, SHORT } from "../options.js";
import { S } from "../state.js";
import * as share from "../share.js";
import { choose, esc, hostelGroup, more, number, priceNote, select, whoBox, yearBox } from "../ui.js";

const SIZES = { Estancia: { 2: 2, 3: 3 }, "DCC Aishwarya": { 2: 2, 3: 3 } }; // an Abode flat is always 2.75
const FURNISHED = { "Just an AC": "semi", "AC, fridge and beds": "partially", Everything: "fully" }; // the levels, said plainly
const NAMES = {
  deposit_flat: "deposit", electricity: "electricity", maid: "maid", wifi: "Wi-Fi", "water and gas": "water and gas", groceries: "groceries", cook: "cook", fare: "auto fare", petrol: "petrol",
};
const EACH = ["groceries", "cook", "fare", "petrol"]; // these don't depend on the flat's size
const BASES = { mine: "Just my share", flat: "The whole flat's" };
const AGAINST = { all: "All", flat: "A flat", room: "A hostel room", stanza: "Stanza" };
const LINK_NUMBERS = { // what a shared link calls each number, and the most it can be
  groceries: ["groceries", 1e5], cook: ["cook", 1e5], fare: ["fare", 1e4], two_month_bill: ["bill", 5e5], maid: ["maid", 1e5], wifi: ["wifi", 1e5], "water and gas": ["water", 1e5],
  deposit_flat: ["deposit", 1e7], brokerage: ["brokerage", 1e6], "pocket money": ["pocket", 1e5],
};
const POCKET = "What you spend on yourself: eating out, trips, shopping. It's added to every place you compare with, and never saved.";
const PER_VISIT = 6; // entries that one visit can add to the prices
// The street to pick from: each building's height in pixels, its kind, its rows and columns of windows, and the line under its name.
const STREET = {
  "Abode Valley": [152, "flat", 7, 4, "0.8 km away"], Estancia: [196, "flat", 9, 4, "1.1 km away"], "DCC Aishwarya": [168, "flat", 8, 4, "1.7 km away"],
  [OTHER]: [124, "stanza", 5, 4, "anywhere else"], [HOSTEL]: [104, "hostel", 4, 5, "on campus"],
};

const usualFor = options.startFor; // the figures on show today, or nothing for a home we have none for
const ownFor = (home) => FIGURES.prices.starts.find((s) => s.society === home); // our own figures, which entries are checked against
const usualSize = (home) => String(Math.round(usualFor(home).bhk));
const capital = (text) => text[0].toUpperCase() + text.slice(1);
const small = (text) => `<p class="small gap">${text}</p>`;

/** Show a comparison that someone sent. Its numbers are only compared, never saved to the site's prices. */
export function open(link) {
  const home = link.choice("home", Object.fromEntries(HOMES.map((h) => [share.slug(h), h])));
  if (!home) return;
  link.open("mine");
  S.home = home;
  S.picks["mine-against"] = link.choice("with", AGAINST) ?? "All";
  S.link = { room: link.asked.get("room"), pick: link.asked.get("pick") };
  if (home === HOSTEL) {
    S.picks["mine-pocket"] = link.number(...LINK_NUMBERS["pocket money"]);
    S.kept[home] = { sent: true, notes: ["Someone sent you this comparison. To see your own, pick where you live above."] };
    return;
  }
  const rent = link.number("rent", 1e6), people = link.number("people", 15), sizes = SIZES[home];
  if (!rent || !people) return;
  const came = link.choice("came", { semi: "semi", partially: "partially", fully: "fully" });
  S.kept[home] = {
    rent, people, basis: link.choice("for", BASES) ?? "Just my share", share: false, stage: "done", sent: true,
    furnishing: share.short(FURNISHED, came) ?? null, size: sizes ? link.choice("bhk", { 2: "2", 3: "3" }) ?? usualSize(home) : null,
    ...Object.fromEntries(Object.entries(LINK_NUMBERS).map(([name, [word, most]]) => [name, link.number(word, most)])),
    notes: ['Someone sent you this comparison. To use your own numbers, press "Change my numbers".'],
  };
}

/** They picked a home or a room themselves, so the hostel room and its pocket money are no longer the ones that someone sent. */
function ownRoom() {
  if (!S.kept[HOSTEL]?.sent) return;
  delete S.kept[HOSTEL];
  delete S.picks["mine-pocket"];
}

/** Called before a choice is stored. Returns true when it's dealt with here. */
export function changed(key, value) {
  if (key === "mine-home" || key.startsWith("mine-room-")) ownRoom();
  if (key.startsWith("form-")) S.drafts[S.home].error = false;
  if (key !== "mine-home") return false;
  S.home = value;
  return true;
}

// ---- asking

/** What is in the boxes: what they typed before, or what a flat there usually has. */
function draft(home) {
  const usual = usualFor(home);
  return (S.drafts[home] ??= { basis: "Just my share", people: usual?.people ?? null, size: SIZES[home] ? usualSize(home) : null, furnishing: null, share: true, ...S.kept[home] });
}

/** The street of homes. Tapping a building picks it. */
function pickHome(home) {
  const building = (place) => {
    const [height, kind, rows, columns, line] = STREET[place], here = place === home, spots = { lit: "", dark: "" };
    for (let j = 0; j < rows; j++) for (let i = 0; i < columns; i++) spots[((j * columns + i) * 7 + 3) % 11 < (here ? 4 : 1) ? "lit" : "dark"] += `M${8 + 26 * i} ${8 + 20 * j}h16v12h-16z`;
    const drawn = `<svg class=panes viewBox="0 0 ${columns * 26 + 6} ${rows * 20 + 8}" preserveAspectRatio=none aria-hidden=true><path fill="#ffe7a0" d="${spots.lit}"></path><path fill="#ffffff24" d="${spots.dark}"></path></svg>`;
    return `<button type=button data-do=live-in data-value="${place}"${here ? ' class=here aria-current="true"' : ""} style="--tall:${height}px;--paint:var(--${kind})">${drawn}<span><strong>${SHORT[place] ?? place}</strong> ${line}</span></button>`;
  };
  return `<div class=live>${HOMES.map(building).join("")}</div>`;
}

/** Ask for the rent and bills. */
function form(home) {
  const now = draft(home), usual = usualFor(home), sizes = SIZES[home], furnished = S.prices.furnishing.some((r) => r.society === home);
  const most = Math.max(12, now.people ?? 0); // a shared link can say more than the usual twelve
  const box = (label, name, step = 100, help = "", hint = usual?.[name] ? `usually ${rupees(usual[name])}` : "optional") => number(`form-${name}`, label, now[name], { step, help, hint, steps: false });
  const agreed = usual && S.prices.saving
    ? `<label class=check><input type=checkbox data-check=form-share${now.share ? " checked" : ""}><span>Share my numbers to help keep this site's prices right. Only the numbers are saved, never who you are.</span></label>` : "";
  return `<form class=ask novalidate><div class="questions${sizes || furnished ? " three" : ""}">
    <div class=people>${choose("form-people", "How many of you share it?", Array.from({ length: most }, (_, i) => i + 1), now.people, { need: Boolean(usual) })}<p>One lit window for each person, counting you.</p></div>
    <div class=rentbox>${number("form-rent", "What's the rent a month?", now.rent, { step: 500, hint: "type it here", steps: false })}${choose("form-basis", "That's for", Object.values(BASES), now.basis, { hidden: true, name: (b) => b.replace(/'s$/, "") })}</div>
    ${sizes || furnished ? `<div class=came>${furnished ? choose("form-furnishing", "What came with it?", Object.keys(FURNISHED), now.furnishing, { need: false }) : ""}${sizes ? choose("form-size", "Bedrooms", Object.keys(sizes), now.size, { hidden: furnished, name: (s) => `${s} bedrooms` }) : ""}</div>` : ""}</div>
    ${more("form-more", "Add food, bills, travel, brokerage and pocket money", `<p>These are for one month, except electricity, which is billed every two months. Skip any you don't know${usual ? ", and we'll use what students there usually pay" : ""}.</p>
      <div class=nine>${box("Groceries, my share", "groceries")}${box("Cook, my share", "cook")}${box("Auto to campus, one trip", "fare", 10)}
      ${box("Electricity bill for 2 months, whole flat", "two_month_bill", 500, "The bill comes every two months and depends on how much you use. Put in the full amount.", "your last bill")}${box("Maid, whole flat", "maid")}${box("Wi-Fi, whole flat", "wifi")}
      ${box("Water and gas, whole flat", "water and gas", 50)}${box("Deposit, whole flat, paid once", "deposit_flat", 5000, "You get it back, so only the bank interest it would have earned is counted.")}${box("Brokerage, whole flat, paid once", "brokerage", 500, "Leave it empty if you didn't pay any. It's only used in your own comparison.")}${box("Pocket money a month, just mine", "pocket money", 500, POCKET)}</div>`)}
    ${agreed}<button type=submit class=submit>Compare my place</button>
    ${now.error ? "<p class=alert role=alert>Fill in how many of you share it and the rent, then press the button again.</p>" : ""}</form>`;
}

/** What they typed as one flat's figures, without the boxes they left empty. */
export function wholeFlat(given) {
  const entry = Object.fromEntries(Object.keys(NAMES).filter((name) => given[name]).map((name) => [name, given[name]]));
  if (given.two_month_bill) entry.electricity = given.two_month_bill / 2;
  entry.rent_flat = given.rent * (given.basis === "Just my share" ? given.people : 1);
  return entry;
}

const flatSize = (home, given) => SIZES[home]?.[given.size] ?? usualFor(home).bhk;

/** Whether a number is near enough to our own figure to count. The server checks again. */
export function believable(item, value, home) {
  const [low, high] = item === "rent_flat" ? [0.55, 1.8] : [1 / 3, 3], own = ownFor(home)[item];
  return own !== null && own * low <= value && value <= own * high;
}

/** Whether the rent is too far from the usual one to believe without asking. */
export const doubt = (home, given) => Boolean(usualFor(home)) && flatSize(home, given) === usualFor(home).bhk && !believable("rent_flat", wholeFlat(given).rent_flat, home);

/** What they may have meant: a missing or extra zero, or the other kind of rent. */
export function likely(home, given) {
  const other = given.basis === "Just my share" ? "The whole flat's" : "Just my share", less = Math.round(given.rent / 10);
  return [
    [`I meant ${rupees(given.rent * 10)}`, { rent: given.rent * 10 }], [`I meant ${rupees(less)}`, { rent: less }],
    [other !== "Just my share" ? "That's the whole flat's rent" : "That's only my share", { basis: other }],
  ].filter(([, change]) => !doubt(home, { ...given, ...change }));
}

/** Check a rent that looks wrong before using it. */
function ask(home, given) {
  const whole = wholeFlat(given).rent_flat, usual = usualFor(home), fixes = likely(home, given), kind = (first) => (first ? " class=primary" : "");
  const question = fixes[0]?.[1].rent ? `Did you mean ${rupees(fixes[0][1].rent)}?` : `Is ${rupees(given.rent)} right?`;
  return `<div class=panel><h3>${question}</h3><p>You put ${rupees(given.rent)}${given.basis === "Just my share" ? ` as your share, which makes ${rupees(whole)} for the whole flat` : " for the whole flat"}. That's far ${whole < usual.rent_flat ? "below" : "above"} the usual ${SHORT[home]} rent, about ${rupees(usual.rent_flat)} for the whole flat.</p>
    <div class=answers>${fixes.map(([label, change]) => `<button type=button class=primary data-do=settle data-value="${esc(JSON.stringify(change))}">${label}</button>`).join("")}
    <button type=button${kind(!fixes.length)} data-do=edit>Let me fix it</button><button type=button data-do=settle data-value=null>${fixes.length ? `No, ${rupees(given.rent)} is right` : "It's right"}</button></div></div>`;
}

/** Save the believable numbers and say what happened. */
async function addToSite(home, given, draw) {
  const usual = usualFor(home);
  given.notes = [];
  if (!usual || !given.share || !S.prices.saving) return;
  const entry = wholeFlat(given), size = flatSize(home, given), sameSize = size === usual.bhk;
  const odd = Object.keys(NAMES).filter((n) => n in entry && (sameSize || EACH.includes(n)) && !believable(n, entry[n], home));
  const good = Object.fromEntries(Object.entries(entry).filter(([n]) => !odd.includes(n)));
  given.notes = ["Saving your numbers&hellip;"];
  let saved = false;
  if (S.sent.costs < PER_VISIT) {
    S.sent.costs += 1; // counted before sending, so quick presses can't pass the limit together
    saved = await fetch("/api/costs", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ society: home, bhk: size, people: given.people, furnishing: FURNISHED[given.furnishing] ?? null, ...good, visit: S.visit }),
    }).then((reply) => reply.ok, () => false);
    if (!saved) S.sent.costs -= 1;
  }
  given.notes = [saved ? "Thanks, your numbers are saved. They help keep the prices here up to date." : "We couldn't save your numbers just now. Your comparison still works."];
  if (odd.length) given.notes.push(`Please check these, as they're far from what others pay: ${odd.map((n) => NAMES[n]).join(", ")}. We left them out of the site's prices.`);
  draw();
}

export const actions = {
  "live-in": (place) => {
    ownRoom();
    S.home = place;
  },
  submit: (_, go, draw) => {
    const home = S.home, now = draft(home);
    if (!now.rent || !now.people) {
      now.error = true;
      return;
    }
    const given = { ...now, stage: "done", sent: false, notes: [] };
    delete S.drafts[home];
    S.kept[home] = given;
    if (doubt(home, given)) given.stage = "ask";
    else addToSite(home, given, draw);
    scrollTo(0, 0); // the form was longer than the answer, so a phone would be left halfway down the page
  },
  /** Take their answer: a corrected number is saved like any other, an unlikely one is only compared. */
  settle: (value, go, draw) => {
    const change = JSON.parse(value), given = Object.assign(S.kept[S.home], change ?? {}, { stage: "done" });
    if (change) addToSite(S.home, given, draw);
    else given.notes = ["We've compared your rent below, but it's too far from the usual one to change this site's prices."];
  },
  edit: () => {
    S.kept[S.home].stage = "form";
    delete S.drafts[S.home];
  },
};

// ---- comparing

/** Their flat as an option, and the names of the figures we filled in for them. */
function myFlat(home, given, travel, name) {
  const typed = wholeFlat(given), other = usualFor("Estancia");
  const start = usualFor(home) ?? {
    society: home, ...Object.fromEntries(Object.keys(NAMES).map((n) => [n, null])), groceries: other.groceries, wifi: other.wifi, "water and gas": other["water and gas"], petrol: other.petrol,
  };
  const counted = Object.keys(NAMES).filter((n) => (n !== "fare" && n !== "petrol") || n === { auto: "fare", petrol: "petrol" }[travel]);
  const place = options.flatOption({ ...start, ...typed, people: given.people, brokerage: given.brokerage, "pocket money": given["pocket money"] }, travel, name, "mine");
  return [{ ...place, detail: `${SHORT[home] ?? "Flat"}, ${given.people} sharing` }, counted.filter((n) => !(n in typed) && start[n]).map((n) => NAMES[n])];
}

/** How the place they live in ranks, in one sentence. */
function beside(mine, others) {
  const less = others.filter((o) => cheaper(mine.total, mine.missing, o.total, o.missing) === "other");
  if (!less.length) return mine.missing.length ? "With what we know so far, nothing else here is clearly cheaper." : "Nothing else here is clearly cheaper.";
  const best = options.least(less);
  return `The cheapest other choice is ${best.said}, which would cost ${rupees(mine.total - best.total)} less for the year.`;
}

/** How the place they live in compares with the one they picked, in one sentence. */
function versus(mine, other) {
  const gap = rupees(Math.abs(mine.total - other.total)), name = capital(other.said), at = options.money(other), least = mine.missing.length || other.missing.length ? "at least " : "";
  return {
    same: `${name} costs about the same, at ${at}.`, flat: `${name} would cost ${least}${gap} more, at ${at}.`, other: `${name} would cost ${least}${gap} less, at ${at}.`,
    unclear: `${name} comes to ${at}, but some costs aren't known yet, so it's too early to say which is cheaper.`,
  }[cheaper(mine.total, mine.missing, other.total, other.missing)];
}

const inLink = (name) => share.slug(name.replace(" (M Block)", "")); // links sent before the second name was added still open

/** A list to pick from. It opens on what the link asked for, if that's on the list. The choice is kept by its name, so it stays put when prices or the list change. */
function pickFrom(key, label, names, asked, first, picked, buttons = false) {
  if (!(key in S.picks) && S.link?.[asked]) {
    S.picks[key] = names.find((name) => inLink(name) === S.link[asked]);
    S.link[asked] = null;
  }
  const said = names.includes(S.picks[key]) ? S.picks[key] : names[first];
  picked[asked] = inLink(said);
  return [names.indexOf(said), buttons ? choose(key, label, names, said) : select(key, label, names, names.indexOf(said))];
}

/** Which flat, hostel room or Stanza room to compare with, and the list to pick it from. */
function pickOne(against, home, group, flats, rooms, stanza, picked) {
  if (against === "A flat") {
    const [at, list] = pickFrom(`mine-flat-${home}`, "Which flat?", flats.map((f) => f.name), "pick", 0, picked, true);
    return [{ ...flats[at], said: `the usual flat in ${SHORT[flats[at].society]}` }, list];
  }
  if (against === "A hostel room") {
    const [at, list] = pickFrom(`mine-other-room-${group}`, "Which room?", rooms.map((r) => `${r.name}, ${r.detail}`), "pick", rooms.indexOf(options.least(rooms)), picked), room = rooms[at];
    return [{ ...room, said: `${room.name.split(",")[0]}, ${room.ac ? "AC" : "non-AC"} with ${room.beds} sharing,` }, list];
  }
  const kind = (s) => s.name.replace("Stanza ", "");
  const [at, list] = pickFrom("mine-stanza", "Which Stanza Living room?", stanza.map((s) => `${capital(kind(s))} room, ${s.detail}`), "pick", stanza.findIndex((s) => s.near), picked);
  return [{ ...stanza[at], said: `a ${kind(stanza[at])} room at Stanza Living` }, list];
}

function compared(home, given) {
  const inHostel = home === HOSTEL, sent = Boolean(given.sent), my = sent ? "This" : "Your", whose = sent ? "This place" : "Where you live";
  const against = S.picks["mine-against"], everything = against === "All", withRooms = everything || against === "A hostel room", travels = !inHostel || against !== "A hostel room";
  const group = inHostel || withRooms ? hostelGroup() : FIGURES.fees[0].student_group, way = travels ? S.picks["mine-way"] : "Auto, alone", travel = options.WAYS[way], picked = {};
  const pocket = (inHostel ? S.picks["mine-pocket"] : given["pocket money"]) || null; // the same in every place, so it never decides which is cheaper
  let rooms = options.hostelOptions(group, pocket), mine, filled = [], roomBox = "";
  const flats = options.flatOptions(travel, pocket), stanza = options.stanzaOptions(travel, pocket), [basic, ac, bed] = options.usualPicks(rooms, stanza);
  if (inHostel) {
    const [at, list] = pickFrom(`mine-room-${group}`, sent ? "Room" : "My room", rooms.map((r) => `${r.name}, ${r.detail}`), "room", rooms.indexOf(options.least(rooms)), picked), room = rooms[at];
    roomBox = list;
    mine = { ...room, name: `${my} room`, detail: `${room.name}, ${room.beds} sharing`, kind: "mine", fee: true };
    rooms = rooms.filter((r) => r !== room);
  } else [mine, filled] = myFlat(home, given, travel, `${my} flat`);
  const usualFlat = flats.find((f) => f.society === home), rest = flats.filter((f) => f !== usualFlat), hall = (room) => room.name.split(",")[0];
  let shown = options.places(rest, bed, basic, ac), one = null, which = "";
  let choices = [...rest.map((f) => ({ ...f, said: `a flat in ${f.name}` })), { ...bed, said: "Stanza Living" }, { ...basic, said: `a non-AC room in ${hall(basic)}` }, { ...ac, said: `an AC room in ${hall(ac)}` }];
  const listed = usualFlat ? [...rest, { ...usualFlat, name: `Usual ${usualFlat.name} flat` }] : rest;
  if (!everything) {
    [one, which] = pickOne(against, home, group, listed, rooms, stanza, picked);
    shown = [[one, one.name, one.detail]];
  }
  let title, text, message;
  if (inHostel) {
    if (everything) shown = shown.filter(([o]) => o.total !== mine.total || o.kind !== "hostel");
    choices = choices.filter((o) => o.kind !== "hostel" || o.total !== mine.total);
    const beside_ = everything ? beside(mine, choices) : versus(mine, one);
    const withPocket = pocket ? ` and ${rupees(pocket)} a month of pocket money` : "";
    title = `${my} room costs ${rupees(mine.total)} a year`;
    text = `That's the full fee, with the mess${withPocket}. ${beside_}`;
    message = `${sent ? "This" : "My"} hostel room costs ${rupees(mine.total)} a year, with the mess${withPocket}. ${beside_}`;
  } else {
    const beside_ = everything ? beside(mine, choices) : versus(mine, one), year = `${options.moreThanRent(mine.cost)} The year comes to ${options.money(mine)}${mine.once ? ", with brokerage" : ""}. ${beside_}`;
    const monthly = `${rupees(options.monthly(mine))}${mine.missing.length ? " or more" : ""}`;
    text = year;
    if (usualFlat && everything) {
      const gap = mine.total - usualFlat.total, same = cheaper(mine.total, [], usualFlat.total, []) === "same";
      text += ` The usual ${usualFlat.name} flat comes to ${rupees(usualFlat.total)}, ${same ? "about the same." : `so ${sent ? "this one costs" : "you pay"} ${rupees(Math.abs(gap))} ${gap > 0 ? "more" : "less"}.`}`;
    }
    title = `${sent ? "This place costs" : "You pay"} about ${monthly} a month${sent ? " each" : ""}`;
    message = `${sent ? "This" : "My"} flat${home in SHORT ? ` in ${SHORT[home]}` : ""} costs about ${monthly} a month each. ${year}`;
  }
  const after = inHostel ? shown.filter(([o]) => o.kind !== "hostel").length : 0;
  shown.splice(after, 0, [mine, mine.name, mine.detail]);
  shown.sort((a, b) => (a[0].far === "On campus") - (b[0].far === "On campus")); // everything outside the gate comes first

  const wayBox = travels ? choose("mine-way", "Getting to campus from outside", Object.keys(options.WAYS), way) : "", lists = yearBox() + whoBox();
  const amount = inHostel ? "" : `<div class=summary><p><b>${rupees(given.rent)} a month</b> for ${given.basis !== "Just my share" ? "the whole flat" : sent ? "one person" : "my share"}, ${given.people} sharing</p><button type=button data-do=edit>Change my numbers</button></div>`;
  // the rooms on offer depend on the year, so ask for that first
  const row = inHostel ? wayBox : withRooms ? `<div class="cols lists">${lists}${wayBox}</div>` : wayBox;
  const sky = `<h1>${title}</h1><p class=lead>${text}</p>
    <div class=panel><h3>${whose}</h3>${choose("mine-home", "I live in", HOMES, home, { hidden: true, name: (h) => SHORT[h] ?? h })}<p>${esc(ABOUT[home])}</p>${inHostel ? `<div class="cols two-lists">${lists}</div>${roomBox}<div class="cols two-lists">${number("mine-pocket", "Pocket money a month", S.picks["mine-pocket"], { step: 500, most: 1e5, hint: "optional", help: POCKET, steps: false })}</div>` : amount}</div>
    ${given.notes?.length ? `<div class=notes role=status>${given.notes.map((note) => `<p class=alert>${note}</p>`).join("")}</div>` : ""}
    <h3 class=against>Compare it with</h3>${choose("mine-against", "Compare it with", Object.values(AGAINST), against, { hidden: true })}
    ${against === "A hostel room" ? row + which : which + row}${options.skyline(shown)}`;

  const link = { home: share.slug(home), ...share.common(way), with: share.short(AGAINST, against), ...picked };
  if (inHostel) link.pocket = pocket;
  else {
    Object.assign(link, { rent: given.rent, for: share.short(BASES, given.basis), people: given.people, bhk: given.size, came: FURNISHED[given.furnishing] });
    for (const [name, [word]] of Object.entries(LINK_NUMBERS)) link[word] = given[name];
  }
  const example = filled.includes("electricity"), others = filled.filter((name) => name !== "electricity");
  const firstLine = `One student's share, with ${sent ? "this" : "your"} place in the brighter box.`;
  const ground = `${share.buttons(message, "my-place", link, inHostel ? (pocket ? "The link holds the pocket money shown here, so anyone who has it can see it." : "") : "The link holds the rent and bills shown here, so anyone who has it can see them.")}
    <p class=small>The bright building is ${sent ? "the place you were sent" : "where you live"}. Height is what one person pays for a year: rent, groceries, bills and travel. A dashed top and a plus sign mean some costs aren't known yet, so the real total is higher.</p>
    ${example ? small(`<b>Electricity here is an example,</b> a bill of ${rupees(usualFor(home).electricity * 2)} for two months for the whole flat. Yours depends on how much you use, so add your last bill with "Change my numbers".`) : ""}
    ${others.length ? small(`<b>We filled in the usual figure for:</b> ${others.join(", ")}. Add yours with "Change my numbers" for a closer answer.`) : ""}
    ${mine.once ? small(`<b>${my} total has ${rupees(mine.once)} of brokerage in it,</b> one person's share, paid once. The other flats have none added, because it varies.`) : ""}
    ${pocket ? small(`<b>Pocket money of ${rupees(pocket)} a month is in every place's total,</b> for ${options.months} months. It's the same everywhere, so it doesn't change which one is cheaper.`) : ""}
    ${priceNote()}${everything ? options.details(shown, rooms, listed, stanza, basic, ac, group, way, firstLine, mine, whose) : options.placeCosts(shown, firstLine)}`;
  return [sky, ground];
}

export function view() {
  const home = S.home, given = S.kept[home] ?? {}, stage = home === HOSTEL ? "done" : given.stage ?? "form";
  let sky, ground;
  if (home && stage === "done") [sky, ground] = compared(home, given);
  else {
    sky = `<h1>${home ? `What do you pay${home in SHORT ? ` in ${SHORT[home]}` : ""}?` : "Where do you live?"}</h1><p class=lead>${home ? esc(ABOUT[home]) : "Tap your building."}</p>${pickHome(home)}`;
    ground = !home ? "<p class=lead>Then we'll ask your rent, and put your place beside the other flats and the hostels.</p>" : stage === "ask" ? ask(home, given) : form(home);
  }
  return `<main class=mine><div class=sky>${sky}</div><div class=ground>${ground}</div></main>`;
}
