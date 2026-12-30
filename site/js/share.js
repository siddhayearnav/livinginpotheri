// Send a comparison to someone, and open one that was sent.
// Anyone can write a link by hand, so nothing in it is trusted: a choice counts only if it's one the page offers, and a number
// only if it's whole and in range. No part of a link is ever shown as text, and its numbers are never saved to the site's prices.
import { S } from "./state.js";
import { esc } from "./ui.js";

const WAYS = { auto: "Auto, alone", own: "Own vehicle", walk: "Walk" };
const YEARS = { 1: "1st", 2: "2nd", 3: "3rd", 4: "4th or 5th" };
const WHO = { boys: "Boys", girls: "Girls" };

export const slug = (words) => words.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
export const short = (choices, chosen) => Object.keys(choices).find((word) => choices[word] === chosen);

/** Reads one link's choices. */
export class Link {
  constructor(search) {
    this.asked = new URLSearchParams(search);
  }
  number(name, most) {
    const raw = this.asked.get(name) ?? "";
    return /^[0-9]{1,8}$/.test(raw) && +raw >= 1 && +raw <= most ? +raw : null;
  }
  choice(name, choices) {
    const word = this.asked.get(name) ?? "";
    return Object.hasOwn(choices, word) ? choices[word] : null;
  }
  /** The choices that both comparison pages have: the hostel list and the way to campus. */
  open(page) {
    for (const [key, value] of [["year", this.choice("year", YEARS)], ["who", this.choice("who", WHO)], [`${page}-way`, this.choice("way", WAYS)]]) if (value) S.picks[key] = value;
  }
}

export const common = (way) => ({ year: short(YEARS, S.picks.year), who: short(WHO, S.picks.who), way: short(WAYS, way) });

/** Buttons that send the comparison on WhatsApp, or copy it for anywhere else. The first isn't a link, because Google Analytics records where links lead, and this one would hold a rent. */
export function buttons(words, page, choices, note = "") {
  const query = new URLSearchParams(Object.entries(choices).filter(([, value]) => value));
  const message = `${words}\n\nSee the comparison: ${location.origin}/${page}?${query}`;
  return `<div class=send><button type=button class=whatsapp data-do=whatsapp>Share on WhatsApp</button>
    <details class=copy data-key=copy><summary>Copy to share</summary><div><button type=button data-do=copy>Copy</button><pre>${esc(message)}</pre></div></details>
    ${note && `<p class=small>${note}</p>`}</div>`;
}
