// Compare: which place is cheapest, how far it is from campus, and what living there costs.
import { cheaper, rupees } from "../money.js";
import * as options from "../options.js";
import { S } from "../state.js";
import * as share from "../share.js";
import { choose, hostelGroup, priceNote, whoBox, yearBox } from "../ui.js";

export const open = (link) => link.open("compare");

/** The headline and the sentence under it, worked out from the totals on show. */
function answer(basic, ac, flat) {
  const gap = rupees(Math.abs(ac.total - flat.total));
  const beside = { same: "about the same as", flat: `${gap} less than`, other: `${gap} more than`, unclear: "not yet clear beside" }[cheaper(flat.total, flat.missing, ac.total, [])];
  return [`${flat.name} is the cheapest of the shared flats`,
    `With ${flat.people} sharing, it comes to about ${rupees(options.monthly(flat))} a month each, or ${options.money(flat)} a year. ${options.moreThanRent(flat.cost)} It's ${flat.far.replace("away", "from the campus gate")}. ` +
    `The year costs ${beside} an AC hostel room with its own washroom. A non-AC hostel room ${basic.total < flat.total ? "still costs less" : "costs more"}, at ${rupees(basic.total)}.`];
}

export function view() {
  const group = hostelGroup(), way = S.picks["compare-way"], travel = options.WAYS[way];
  const rooms = options.hostelOptions(group), flats = options.flatOptions(travel), stanza = options.stanzaOptions(travel);
  const [basic, ac, bed] = options.usualPicks(rooms, stanza), [title, text] = answer(basic, ac, options.least(flats)), shown = options.places(flats, bed, basic, ac);
  return `<main><div class=sky><div class="two head"><div><h1>${title}</h1><p class=lead>${text}</p></div>
    <div class=controls>${yearBox()}${whoBox()}${choose("compare-way", "Getting to campus from outside", Object.keys(options.WAYS), way)}</div></div>${options.skyline(shown)}</div>
  <div class=ground>${share.buttons(`${title}. ${text}`, "compare", share.common(way))}
    <p class=small>Height is what one person pays for a year: rent, groceries, bills and travel. Each lit window is one person sharing the room or flat. A dashed top and a plus sign mean some costs aren't known yet, so the real total is higher.</p>
    <div class=new><h3>New here?</h3><p><b>Abode, Aishwarya and Estancia</b> are private apartment complexes. Students rent a flat together and split the rent and bills. <b>Stanza Living</b> is a private hostel where you pay for one bed, with meals. <b>Campus hostels</b> belong to the university, and the fee includes the mess.</p></div>
    ${priceNote()}${options.details(shown, rooms, flats, stanza, basic, ac, group, way, "One student's share. The flats come first, nearest to campus at the front.")}</div></main>`;
}
