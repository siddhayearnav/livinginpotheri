// Everything this visit remembers. It lasts until the page is reloaded, and none of it leaves the browser by itself.
import { FIGURES } from "./made/figures.js";

export const S = {
  page: "", look: "day", trips: 0, train: "arrive",
  prices: FIGURES.prices, read: 0, // today's figures, and when they arrived
  heights: {}, // each building's last height, so a change grows from there
  picks: { "compare-way": "Auto, alone", "mine-way": "Auto, alone", "mine-against": "All", "areas-size": "2 BHK", year: "1st", who: "Boys" },
  home: null, // where they live
  kept: {}, // what they sent in for each home
  drafts: {}, // what is in the boxes for each home, before they press the button
  link: null, // the room or flat that a shared link asked for
  sent: { costs: 0, feedback: [] },
  visit: Array.from(crypto.getRandomValues(new Uint8Array(6)), (b) => b.toString(16).padStart(2, "0")).join(""), // random, so a correction replaces the first try
};
