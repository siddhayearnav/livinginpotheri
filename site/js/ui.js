// The pieces that pages are made of. Each returns HTML, and main.js puts it on the page and listens to the controls.
import { FIGURES } from "./made/figures.js";
import { S } from "./state.js";

export const FILES = new URL("../", import.meta.url).pathname;
const CODES = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
export const esc = (text) => String(text).replace(/[&<>"']/g, (sign) => CODES[sign]);
const attrs = (values) => Object.entries(values).map(([name, value]) => (value === null || value === undefined || value === false ? "" : ` ${name}="${esc(value)}"`)).join("");

// ---- controls. `key` is the name that main.js files the choice under.

/** A row of choices, one picked. `need` means one must stay picked. */
export function choose(key, label, options, value, { name = (o) => o, need = true, hidden = false } = {}) {
  const at = options.indexOf(value);
  const buttons = options.map((option, i) =>
    `<button type=button role=radio${attrs({ "aria-checked": i === at, tabindex: i === Math.max(at, 0) ? 0 : -1, "data-pick": key, "data-value": JSON.stringify(option), "data-need": need })}>${esc(name(option))}</button>`);
  return `<div class=choose>${hidden ? "" : `<div class=label>${esc(label)}</div>`}<div role=radiogroup aria-label="${esc(label)}">${buttons.join("")}</div></div>`;
}

const tip = (help) => (help ? `<button type=button class=tip aria-label="${esc(help)}" data-tip="${esc(help)}">?</button>` : "");

/** A box for a number. An empty box is null. */
export function number(key, label, value, { step = 1, least = 0, most = null, hint = "", help = "", steps = true } = {}) {
  const id = `n-${key.replace(/[^\w-]+/g, "-")}`;
  const ways = steps ? `<button type=button tabindex=-1 data-step=-1 aria-label="Less">−</button><button type=button tabindex=-1 data-step=1 aria-label="More">+</button>` : "";
  return `<div class=number><div class=label><label for="${id}">${esc(label)}</label>${tip(help)}</div>
    <div class=box><input${attrs({ id, "data-number": key, value: value ?? "", step, min: least, max: most, placeholder: hint, inputmode: step % 1 ? "decimal" : "numeric", autocomplete: "off" })}>${ways}</div></div>`;
}

export function select(key, label, options, value) {
  const id = `s-${key.replace(/[^\w-]+/g, "-")}`;
  return `<div class=select><div class=label><label for="${id}">${esc(label)}</label></div><select id="${id}" data-select="${esc(key)}">${
    options.map((option, i) => `<option value=${i}${i === value ? " selected" : ""}>${esc(option)}</option>`).join("")}</select></div>`;
}

export const more = (key, label, inside, open = false) => `<details class=more data-key="${esc(key)}"${open ? " open" : ""}><summary>${esc(label)}</summary><div>${inside}</div></details>`;
export const caption = (text) => `<p class=caption>${text}</p>`;

/** The hostel list to use. The choice carries over to every page. */
export const yearBox = () => choose("year", "Your year", ["1st", "2nd", "3rd", "4th or 5th"], S.picks.year);
export const whoBox = () => choose("who", "Hostels for", ["Boys", "Girls"], S.picks.who);
export function hostelGroup() {
  const start = `${S.picks.year.replace("or", "and")} year ${S.picks.who.toLowerCase()}`;
  return FIGURES.fees.find((fee) => fee.student_group.startsWith(start)).student_group;
}

// ---- buildings

/** Rows of windows spread evenly over a building. With no number given, a fifth are lit, just for looks. */
export function windows(lit, height, columns = 10) {
  const rows = Math.max(1, Math.ceil((lit ?? 0) / columns), Math.round((height - 17) / 21));
  const count = rows * columns, order = (i) => (i * 7919 + 31) % 1009;
  const spots = new Set(Array.from({ length: count }, (_, i) => i).sort((a, b) => order(a) - order(b)).slice(0, lit ?? Math.floor(count / 5)));
  return `<div class=win>${Array.from({ length: count }, (_, i) => (spots.has(i) ? "<i class=lit></i>" : "<i></i>")).join("")}</div>`;
}

/** Where a building's height starts from: its last height, or the ground when the page has just opened. */
export function grow(name, height) {
  const start = S.heights[name] ?? 0;
  S.heights[name] = height;
  return `--from:${start.toFixed(0)}px`;
}

export const GATE = `<div class="lot gate"><div class=stand><div class=arch><img src="${FILES}art/gate-day.svg" alt=""><img class=night src="${FILES}art/gate-night.svg" alt=""></div></div><div class=sign><b>Campus gate</b></div></div>`;

/** One plot on the street: a building above the ground line and its name below. */
export const lot = (picture, name, detail) => `<div class=lot><div class=stand>${picture}</div><div class=sign><b>${esc(name)}</b>${detail}</div></div>`;
export const street = (lots, label, kind = "") => `<div class="town ${kind}" role=group aria-label="${esc(label)}" data-whole><div class=street>${lots.join("")}</div></div>`;

// ---- text that several pages share

/** `numbers` holds the columns to line up on the right. */
export function table(heads, rows, numbers = [], kind = "") {
  const cell = (tag, i, value) => `<${tag}${numbers.includes(i) ? " class=n" : ""}>${esc(value)}</${tag}>`;
  return `<div class=scroll><table class="plain ${kind}"><thead><tr>${heads.map((h, i) => cell("th", i, h)).join("")}</tr></thead><tbody>${
    rows.map((row) => `<tr>${row.map((v, i) => cell("td", i, v)).join("")}</tr>`).join("")}</tbody></table></div>`;
}

export const electricityNote = () =>
  `<p class="small foot">*Electricity is billed every two months and depends entirely on how much the flat uses, so treat the amount here as an example. Some flats use individual meters. The amounts shown here divide the total bill equally among the students living in the flat.</p>`;

/** Says that prices move, and where each kind comes from. */
export const priceNote = () =>
  `<p class=note><b>Prices aren't fixed.</b> Living costs come from students, flat rents from ${S.prices.changed ? "advertised prices and from students who entered their own" : "advertised prices"}, and hostel fees from the university's 2026-27 lists. Stanza Living's are the starting prices on its own site. <b>Flat rents usually go up as the year goes on,</b> so check the current price before you decide.</p>`;
