// Areas: how rent changes with the area, as a skyline and a map. Map signs sit at stations, never at a home.
import { AREAS } from "../made/areas.js";
import { rupees } from "../money.js";
import { S } from "../state.js";
import { caption, choose, esc, FILES, GATE, grow, lot, priceNote, street, table, windows } from "../ui.js";

// The four areas, in the order the suburban train reaches them from Tambaram: (Tamil name, latitude, longitude) of the railway station,
// from OpenStreetMap. No point here comes from a listing. The Tamil names for Urapakkam and Kattankulathur still need checking by a Tamil reader.
const STOPS = {
  Urapakkam: ["ஊரப்பாக்கம்", 12.8673657, 80.0720222], Guduvanchery: ["கூடுவாஞ்சேரி", 12.8452303, 80.0576503],
  Potheri: ["பொத்தேரி", 12.8207567, 80.0368745], Kattankulathur: ["காட்டாங்குளத்தூர்", 12.8055581, 80.0266339],
};
const GATE_POINT = [12.8231091, 80.0413256];
const TALLEST = 270; // height in pixels of the tallest building
const NEAR = ["Potheri", "Kattankulathur"], SIZES = ["2 BHK", "3 BHK", "Any size"], names = Object.keys(STOPS);
const { checks, flat } = AREAS, main = checks[0], enough = main.reason_not_run === null;

/** One area's rents for a size, or null when there are too few to show. */
function rentsIn(area, size) {
  const row = AREAS.rents[size === "Any size" ? area : `${area}, ${size[0]}`];
  return row && row.hidden === null ? row : null;
}

function building(area, size, tallest) {
  const row = rentsIn(area, size), height = row && (TALLEST * row.median) / tallest;
  const picture = row
    ? `<strong>${rupees(row.median)}</strong><div class="house${NEAR.includes(area) ? " near" : ""}" style="height:${height.toFixed(0)}px;${grow(area, height)}" title="${area}: ${rupees(row.median)}">${windows(null, height)}</div>`
    : "<div class=empty>Too few to show</div>";
  return lot(picture, area, `<span lang=ta>${STOPS[area][0]}</span>`);
}

const whole = (value) => value.toFixed(0);

export function view() {
  const size = S.picks["areas-size"], tallest = Math.max(...SIZES.flatMap((s) => names.map((area) => rentsIn(area, s)?.median ?? 0)));
  const lots = names.map((area) => building(area, size, tallest));
  lots.splice(names.indexOf("Potheri"), 0, GATE);
  const title = enough ? `Rents near the campus are about ${whole(main.percent)}% higher` : "Not enough flats yet to say what renting near the campus costs";
  const text = enough
    ? `That compares flats of the same size, bedrooms and furnishing, near the campus and further away. The true gap could be anywhere from ${whole(main.percent_low)}% to ${whole(main.percent_high)}%.`
    : "Until then, here are the middle rents.";
  return `<main><div class=sky><div class="two wide"><div><h1>${title}</h1><p class=lead>${text}</p></div><div class=controls>${choose("areas-size", "Middle rents for", SIZES, size)}</div></div>${street(lots, "Middle rent in each area")}</div>
  <div class=ground><p class=small>Taller means a higher middle rent for a whole flat. The areas follow the railway line from Urapakkam, and the darker buildings count as near campus.</p>${priceNote()}
  ${enough ? premium() : ""}
  <h2>Rents along the railway line</h2><p>The middle rent in each area for ${size === "Any size" ? "every size of flat" : `a ${size}`}. Each sign points to the area's railway station.</p>
  <div id=map data-keep></div>${caption("The blue dot is the campus main gate. Darker signs are near the campus.")}
  ${table(["Area", "Middle rent", "Range"], names.map((area) => {
    const row = rentsIn(area, size);
    return row ? [area, rupees(row.median), `${rupees(row.lowest)} to ${rupees(row.highest)}`] : [area, "hidden", "too few to show"];
  }), [1, 2])}<p>Areas have different mixes of flats. Potheri has many large furnished ones, so compare the same size.</p>
  ${enough ? howSure() : ""}</div></main>`;
}

const premium = () => `<h2>About ${rupees(main.rupees)} more a month near the campus</h2>
  <p>Take a ${flat.furnishing} ${flat.bhk_rooms} BHK of ${flat.area_sqft.toLocaleString("en-US", { maximumFractionDigits: 0 })} sq ft. Further away it rents for about ${rupees(main.comparison_rent)}, and near the campus for about ${rupees(main.comparison_rent + main.rupees)}. Being near campus is associated with <strong>${rupees(main.rupees)} more, and the true gap could be ${rupees(main.rupees_low)} to ${rupees(main.rupees_high)}</strong>.</p>
  <p>This is a link, not proof that the campus is the cause. Offices nearby, newer towers, lifts and pools may also raise these rents. Potheri drives most of the gap: across all sizes, Kattankulathur's middle rent is lower than Guduvanchery's.</p>`;

function howSure() {
  const ran = checks.filter((c) => c.reason_not_run === null), edge = Math.max(80, ...ran.map((c) => c.percent_high)) * 1.02, at = (value) => `${((value / edge) * 100).toFixed(1)}%`;
  return `<h2>How sure is that ${whole(main.percent)}%?</h2><p>Each line repeats the comparison with one choice changed. The dot is the premium and the bar is its 95% range.</p><div>${ran.map((c, i) => {
    const low = Math.max(0, c.percent_low);
    return `<div class="line${i ? "" : " main"}"><div class=what>${esc(c.name)}<span>${whole(c.percent)}% (${whole(c.percent_low)}% to ${whole(c.percent_high)}%)</span></div><div class=ci><u style="left:${at(low)};width:${at(c.percent_high - low)}"></u><s style="left:${at(c.percent)}"></s></div></div>`;
  }).join("")}<p class=small>The thin line on the left is 0%, meaning no gap.</p></div>${ran.length < checks.length ? "<p>Some other checks couldn't run yet, because too few flats fit them.</p>" : ""}`;
}

// ---- the map

let map, signs, leaflet;

const load = () => (leaflet ??= new Promise((done, failed) => {
  const style = Object.assign(document.createElement("link"), { rel: "stylesheet", href: `${FILES}vendor/leaflet/leaflet.css` });
  const script = Object.assign(document.createElement("script"), { src: `${FILES}vendor/leaflet/leaflet.js`, onload: () => done(window.L), onerror: failed });
  document.head.append(style, script);
}));

/** Draws the map once the page is up, and its signs again after each change. */
export async function after() {
  const L = await load().catch(() => null), box = document.getElementById("map");
  if (!L || !box) return;
  if (map?.getContainer() !== box) {
    map?.remove();
    map = L.map(box, { zoomSnap: 0.5, scrollWheelZoom: false });
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' }).addTo(map);
    L.control.scale().addTo(map);
    L.polyline(names.map((area) => STOPS[area].slice(1)), { color: "#33091f", weight: 4, opacity: 0.75 }).addTo(map);
    signs = L.layerGroup().addTo(map);
    L.circleMarker(GATE_POINT, { radius: 8, color: "#ffffff", weight: 2, fill: true, fillColor: "#1f4fa3", fillOpacity: 1 }).bindTooltip("campus main gate").addTo(map);
    map.fitBounds([[12.8, 80.0], [12.87, 80.076]]);
  }
  signs.clearLayers();
  for (const area of names) {
    const [tamil, ...point] = STOPS[area], row = rentsIn(area, S.picks["areas-size"]);
    L.circleMarker(point, { radius: 6, color: "#33091f", weight: 3, fill: true, fillColor: "#ffe7a0", fillOpacity: 1 }).addTo(signs);
    const sign = `<div class="mapsign${NEAR.includes(area) ? " near" : ""}${row ? "" : " few"}">${area}<br><b>${row ? rupees(row.median) : "too few flats"}</b></div>`;
    L.marker(point, { icon: L.divIcon({ html: sign, className: "", iconSize: [0, 0], iconAnchor: [0, 0] }), alt: area })
      .bindPopup(`<b>${area}</b> ${tamil}${row ? `<br>Middle rent ${rupees(row.median)}<br>Range ${rupees(row.lowest)} to ${rupees(row.highest)}` : ""}`, { maxWidth: 240 }).addTo(signs);
  }
}
