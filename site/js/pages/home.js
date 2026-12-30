// The opening: what the site is for and where to start.
import { TRAINS, TRIPS } from "../made/trains.js";
import { ABOUT, HOMES, SHORT } from "../options.js";
import { S } from "../state.js";
import { esc, FILES, priceNote } from "../ui.js";

/** The street by day, the same street by night to fade in over it, and the trains on top. The other look's train only shows while it leaves. */
function drawing() {
  const other = S.look === "night" ? "day" : "night";
  const train = (name, role) => `<div class="train ${name} ${role}">${TRAINS[name]}</div>`;
  return `<div class=view data-whole><img src="${FILES}art/street-day.svg" alt="Flats and hostels on either side of the campus gate, with a train passing"><img class=night src="${FILES}art/street-night.svg" alt="">${train(other, "going")}${train(S.look, "coming")}</div>`;
}

export const view = () => `<main class=home><div class=intro><h1>Flat or hostel?</h1><p class=lead>See what a year near the campus costs one student in a shared flat, a campus hostel or Stanza Living, with groceries, bills and travel counted, not just rent, and how far each place is from the gate.</p></div>
  <div class=start><h2>Do you live near the campus already?</h2><button type=button class=still data-do=choosing><strong>No, I'm still choosing</strong> See what every flat and hostel costs, side by side.</button>
  <p class=or>Yes, I live in&hellip;</p><div class=homes>${HOMES.map((place) => `<button type=button data-do=live-in data-value="${place}"><strong>${SHORT[place] ?? place}</strong> ${esc(ABOUT[place])}</button>`).join("")}</div></div>
  <div class=scene>${S.train === "arrive" ? "" : `<style>${TRIPS[S.look].replaceAll("#", S.trips)}</style>`}${drawing()}<button type=button class=board data-do=train aria-label="${S.look === "night" ? "Switch to day" : "Switch to night"}"></button></div></main>
  <div class=homenote>${priceNote()}</div>`;

export const actions = {
  choosing: (_, go) => go("/compare"),
  "live-in": (place, go) => {
    S.home = place;
    return go("/my-place");
  },
  /** Send the train off, and bring in the other look with its own train. */
  train: () => {
    S.look = S.look === "night" ? "day" : "night";
    S.trips += 1;
    S.train = `trip${S.trips}`;
  },
};
