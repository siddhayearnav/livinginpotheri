"""Page 1: how much more flats near campus ask, drawn as a skyline."""

from html import escape

import streamlit as st

from places import STOPS
from shared import plain_table, rupees, table, windows

STREET, TOWERS = 270, 220  # height in pixels of the tallest building in each picture
NEAR = ("Potheri", "Kattankulathur")
GATE = "<div class=gate><i></i><b>Campus gate</b></div>"

groups = table("rent_groups.csv")
asking = groups[groups["rent_type"] == "asking"]
checks = table("premium.csv")
main = checks.iloc[0]
flat = table("typical_flat.csv").iloc[0]
enough = not isinstance(main["reason_not_run"], str)


def middle_rent(area: str, size: str) -> tuple[float | None, int]:
    """The middle asking rent and the number of flats. The rent is None if the group is hidden."""
    by, name = ("locality", area) if size == "Any size" else ("locality and bhk", f"{area}, {size[0]}")
    row = asking[(asking["grouped_by"] == by) & (asking["group"] == name)]
    if not len(row):
        return None, 0
    row = row.iloc[0]
    return (None if isinstance(row["hidden"], str) else float(row["median"])), int(row["n"])


def lot(area: str, size: str, tallest: float) -> str:
    rent, n = middle_rent(area, size)
    count = f"{n} flat{'s' * (n != 1)}"
    if rent is None:
        picture = "<div class=empty>Too few to show</div>"
    else:
        height = STREET * rent / tallest
        picture = (
            f"<strong>{rupees(rent)}</strong><div class='house{' near' if area in NEAR else ''}' style='height:{height:.0f}px' "
            f"title='{area}: {rupees(rent)}, {count}'>{windows(n, height)}</div>"
        )
    return f"<div class='lot{' near' if area == 'Potheri' else ''}'>{picture}<b>{area}</b><span lang=ta>{STOPS[area][0]}</span><span>{count}</span></div>"


with st.container(key="sky"):
    with st.container(key="sunny"):
        if enough:
            title = f"Flats near the campus ask about {main['percent']:.0f}% more"
            text = (
                f"That compares flats of the same size, bedrooms and furnishing: {main['n_near']:.0f} near campus and "
                f"{main['n_comparison']:.0f} further away. The sample is small, so the true gap could be anywhere from "
                f"{main['percent_low']:.0f}% to {main['percent_high']:.0f}%."
            )
        else:
            title = "Not enough flats yet to say what renting near the campus costs"
            text = f"The comparison {main['reason_not_run']}. Until then, here are the middle rents."
        st.html(f"<h1>{title}</h1><p class=lead style='max-width:46ch'>{text}</p>")
        sizes = ["2 BHK", "3 BHK", "Any size"]
        size = st.segmented_control("Middle rents for", sizes, default="2 BHK", required=True)
        tallest = max(rent for s in sizes for area in STOPS if (rent := middle_rent(area, s)[0]))
        lots = [lot(area, size, tallest) for area in STOPS]
        lots.insert(list(STOPS).index("Potheri"), GATE)
        st.html(f"<div class=town tabindex=0 role=group aria-label='Middle rent at each stop'><div class=street>{''.join(lots)}</div></div>")

with st.container(key="ground"):
    st.html(
        "<p class=small>Taller means a higher middle asking rent for a whole flat. Each lit window is one flat we counted. "
        "The areas follow the railway line from Urapakkam, and the darker buildings count as near campus.<span class=swipe> Swipe the street to see the areas further away.</span></p>"
    )
    if enough:
        near_rent = main["comparison_rent"] + main["rupees"]
        st.header(f"About {rupees(main['rupees'])} more a month")
        st.markdown(
            f"Take a {flat['furnishing']} {flat['bhk_rooms']:g} BHK of {flat['area_sqft']:,.0f} sq ft. Further away it asks about "
            f"{rupees(main['comparison_rent'])}, and near campus about {rupees(near_rent)}. Being near campus is associated with "
            f"**{rupees(main['rupees'])} more, and the true gap could be {rupees(main['rupees_low'])} to {rupees(main['rupees_high'])}** (n = {main['n_near'] + main['n_comparison']:.0f})."
        )
        st.markdown(
            "This is a link, not proof that the campus is the cause. Offices nearby, newer towers, lifts and pools may "
            "also raise these rents. Potheri drives most of the gap: across all sizes, Kattankulathur's middle rent is lower than Guduvanchery's."
        )

    st.header("The complexes, nearest the gate first")
    towers = table("distance_groups.csv").sort_values("dist_campus_km").to_dict("records")
    top = max(t["median"] for t in towers)
    st.html("<div class=towers>" + "".join(
        f"<div><div class=tw style='height:{TOWERS * t['median'] / top:.0f}px'>{windows(t['n'], TOWERS * t['median'] / top, 12)}</div>"
        f"<strong>{rupees(t['median'])}</strong><b>{escape(t['society'])}</b><span>{t['group']}, {t['dist_campus_km']:.1f} km from the gate<br>"
        f"{t['n']} flats, {rupees(t['lowest'])} to {rupees(t['highest'])}</span></div>"
        for t in towers
    ) + "</div>")
    st.markdown(
        "Distances are straight lines, so the real trip is longer. There is no distance trend yet, because too few flats "
        "further away have a known distance."
    )

    if enough:
        st.header("Does the answer hold up?")
        st.markdown("Each line repeats the comparison with one choice changed. The dot is the premium and the bar is its 95% range.")
        ran = checks[checks["reason_not_run"].isna()]
        edge = max(80, float(ran["percent_high"].max())) * 1.02
        rows = ""
        for i, c in enumerate(ran.to_dict("records")):
            low = max(0, c["percent_low"])
            rows += (
                f"<div class='line{' main' if i == 0 else ''}'><div class=what>{escape(c['name'])}"
                f"<span>{c['percent']:.0f}% ({c['percent_low']:.0f}% to {c['percent_high']:.0f}%), {c['n_near']} near, {c['n_comparison']} further</span></div>"
                f"<div class=ci><u style='left:{low / edge:.1%};width:{(c['percent_high'] - low) / edge:.1%}'></u>"
                f"<s style='left:{c['percent'] / edge:.1%}'></s></div></div>"
            )
        st.html(rows + "<p class=small>The thin line on the left is 0%, meaning no gap.</p>")
        skipped = checks[checks["reason_not_run"].notna()]
        if len(skipped):
            st.markdown(
                "Not run, because a zone has fewer than 30 usable flats: "
                + ", ".join(f"{r['name'][0].lower()}{r['name'][1:]} ({r['n_near']} near, {r['n_comparison']} further)" for r in skipped.to_dict("records")) + "."
            )

    st.header("Middle rents by size")
    by_size = asking[(asking["grouped_by"] == "zone and bhk") & asking["hidden"].isna()]
    names = {"near": "Near campus", "comparison": "Further away"}
    rows = []
    for r in by_size.to_dict("records"):
        zone, bhk = r["group"].split(", ")
        rows.append((bhk, [f"{bhk} BHK", names[zone], r["n"], rupees(r["median"]), f"{rupees(r['lowest'])} to {rupees(r['highest'])}"]))
    st.html(plain_table(["Flat", "Where", "Flats", "Middle rent", "Range"], [r for _, r in sorted(rows, key=lambda x: x[0])], {2, 3, 4}))
    st.markdown("Groups with fewer than 5 flats are hidden.")
