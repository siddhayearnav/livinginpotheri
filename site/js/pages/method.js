// Method: every formula in plain English, the limitations, and what is still missing.
import { METHOD } from "../made/method.js";
import { more, table } from "../ui.js";

export const view = () => `<main><div class=sky><h1>How we worked it out</h1><p class=tall>Hostel prices come from the university's own 2026-27 circulars. Flat rents are advertised prices from December 2026, which may be higher than what people end up paying. The sample is small, so treat every flat figure as approximate.</p></div>
  <div class=ground><h2>What this can't tell you</h2><div class=words>${METHOD.limits}</div>
  <h2>Rent and the government's land value</h2>${table(["Area", "Middle rent per sq ft", "A year's rent as % of land value"], METHOD.land.map((r) => [r.locality, `₹${r.rent_per_sqft_inr.toFixed(1)}`, r.n_streets >= 5 ? `${r.year_rent_percent_of_value.toFixed(0)}%` : "waiting for street values"]), [1, 2])}
  <h2>The formulas</h2>${Object.entries(METHOD.formulas).map(([name, body]) => more(`method-${name}`, name, `<div class=words>${body}</div>`)).join("")}
  <h2>The numbers we chose</h2>${table(["What", "Value", "Where it comes from"], METHOD.assumed.map((r) => [r.meaning, `${r.value} ${r.unit}`, r.source]))}</div></main>`;
