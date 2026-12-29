"""Areas: how rent changes with the area, as a skyline and a map. Map signs sit at stations, never at a home."""

from html import escape

import folium
import streamlit as st

from places import GATE as GATE_POINT
from places import STOPS
from shared import FONTS, GATE, grow, lot, plain_table, price_note, rupees, street, table, windows

STREET = 270  # height in pixels of the tallest building
NEAR = ("Potheri", "Kattankulathur")

groups = table("rent_groups.csv")
rents = groups[groups["rent_type"] == "asking"]
checks = table("premium.csv")
main = checks.iloc[0]
flat = table("typical_flat.csv").iloc[0]
enough = not isinstance(main["reason_not_run"], str)


def area_row(area: str, size: str) -> dict:
    """One area's rents for a size. `hidden` holds the reason when there are too few to show."""
    by, name = ("locality", area) if size == "Any size" else ("locality and bhk", f"{area}, {size[0]}")
    row = rents[(rents["grouped_by"] == by) & (rents["group"] == name)]
    return row.iloc[0].to_dict() if len(row) else {"hidden": "none yet"}


def middle_rent(area: str, size: str) -> float | None:
    row = area_row(area, size)
    return None if isinstance(row["hidden"], str) else float(row["median"])


def building(area: str, size: str, tallest: float) -> str:
    rent = middle_rent(area, size)
    if rent is None:
        picture = "<div class=empty>Too few to show</div>"
    else:
        height = STREET * rent / tallest
        picture = (
            f"<strong>{rupees(rent)}</strong><div class='house{' near' if area in NEAR else ''}' style='height:{height:.0f}px;{grow(area, height)}' "
            f"title='{area}: {rupees(rent)}'>{windows(None, height)}</div>"
        )
    return lot(picture, area, f"<span lang=ta>{STOPS[area][0]}</span>")


@st.cache_data(show_spinner=False)
def rent_map(rows: dict[str, dict]) -> str:
    """The map as a web page, with one sign for each area. It is drawn once for each size, since it is slow to make."""
    chart = folium.Map(location=[12.832, 80.049], zoom_start=13, zoom_snap=0.5, tiles="OpenStreetMap", control_scale=True, scrollWheelZoom=False)
    chart.default_js = [item for item in chart.default_js if item[0] in ("leaflet", "jquery")]  # the rest is for marker styles we don't use
    chart.default_css = [item for item in chart.default_css if item[0] == "leaflet_css"]
    folium.PolyLine([stop[1:] for stop in STOPS.values()], color="#33091f", weight=4, opacity=0.75).add_to(chart)
    for area, row in rows.items():
        tamil, lat, lon = STOPS[area]
        shown = not isinstance(row["hidden"], str)
        detail = f"{rupees(row['median'])}" if shown else "too few flats"
        paint = "#4a1236" if area in ("Potheri", "Kattankulathur") else "#b2435a"
        folium.CircleMarker([lat, lon], radius=6, color="#33091f", weight=3, fill=True, fill_color="#ffe7a0", fill_opacity=1).add_to(chart)
        sign = (
            f"<div style=\"transform:translate(calc(-100% - 16px),-50%);width:max-content;background:{paint};border-radius:3px;"
            "padding:5px 10px 6px;font:600 13px/1.2 system-ui,sans-serif;color:#fff;text-align:center;box-shadow:0 0 0 2px #fff\">"
            f"{area}<br><b style='font-size:{17 if shown else 13}px;font-weight:{800 if shown else 400};color:#ffe7a0'>{detail}</b></div>"
        )
        text = f"<b>{area}</b> {tamil}"
        if shown:
            text += f"<br>Middle rent {rupees(row['median'])}<br>Range {rupees(row['lowest'])} to {rupees(row['highest'])}"
        folium.Marker([lat, lon], icon=folium.DivIcon(html=sign, icon_size=(0, 0), icon_anchor=(0, 0)), popup=folium.Popup(text, max_width=240)).add_to(chart)
    folium.CircleMarker(GATE_POINT, radius=8, color="#ffffff", weight=2, fill=True, fill_color="#1f4fa3", fill_opacity=1, tooltip="campus main gate").add_to(chart)
    chart.fit_bounds([[12.800, 80.0], [12.870, 80.076]])
    return chart.get_root().render()


st.html(f"<style>{FONTS['tamil']}</style>")
with st.container(key="sky"):
    if enough:
        title = f"Rents near the campus are about {main['percent']:.0f}% higher"
        text = (
            "That compares flats of the same size, bedrooms and furnishing, near the campus and further away. The true gap could be anywhere from "
            f"{main['percent_low']:.0f}% to {main['percent_high']:.0f}%."
        )
    else:
        title = "Not enough flats yet to say what renting near the campus costs"
        text = "Until then, here are the middle rents."
    headline, controls = st.columns([1.7, 1], gap="large", vertical_alignment="bottom")
    headline.html(f"<h1>{title}</h1><p class=lead>{text}</p>")
    sizes = ["2 BHK", "3 BHK", "Any size"]
    size = controls.segmented_control("Middle rents for", sizes, default="2 BHK", required=True, key="areas-size")
    tallest = max(rent for s in sizes for area in STOPS if (rent := middle_rent(area, s)))
    lots = [building(area, size, tallest) for area in STOPS]
    lots.insert(list(STOPS).index("Potheri"), GATE)
    st.html(street(lots, "Middle rent in each area"))

with st.container(key="ground"):
    st.html(
        "<p class=small>Taller means a higher middle rent for a whole flat. "
        "The areas follow the railway line from Urapakkam, and the darker buildings count as near campus.</p>"
    )
    price_note()
    if enough:
        near_rent = main["comparison_rent"] + main["rupees"]
        st.header(f"About {rupees(main['rupees'])} more a month near the campus")
        st.markdown(
            f"Take a {flat['furnishing']} {flat['bhk_rooms']:g} BHK of {flat['area_sqft']:,.0f} sq ft. Further away it rents for about "
            f"{rupees(main['comparison_rent'])}, and near the campus for about {rupees(near_rent)}. Being near campus is associated with "
            f"**{rupees(main['rupees'])} more, and the true gap could be {rupees(main['rupees_low'])} to {rupees(main['rupees_high'])}**."
        )
        st.markdown(
            "This is a link, not proof that the campus is the cause. Offices nearby, newer towers, lifts and pools may "
            "also raise these rents. Potheri drives most of the gap: across all sizes, Kattankulathur's middle rent is lower than Guduvanchery's."
        )

    st.header("Rents along the railway line")
    st.markdown(f"The middle rent in each area for {'every size of flat' if size == 'Any size' else f'a {size}'}. Each sign points to the area's railway station.")
    st.iframe(rent_map({area: area_row(area, size) for area in STOPS}), height=480)
    st.caption("The blue dot is the campus main gate. Darker signs are near the campus.")
    rows = []
    for area in STOPS:
        row = area_row(area, size)
        shown = not isinstance(row["hidden"], str)
        rows.append([area, rupees(row["median"]) if shown else "hidden", f"{rupees(row['lowest'])} to {rupees(row['highest'])}" if shown else "too few to show"])
    st.html(plain_table(["Area", "Middle rent", "Range"], rows, {1, 2}))
    st.markdown("Areas have different mixes of flats. Potheri has many large furnished ones, so compare the same size.")

    if enough:
        st.header(f"How sure is that {main['percent']:.0f}%?")
        st.markdown("Each line repeats the comparison with one choice changed. The dot is the premium and the bar is its 95% range.")
        ran = checks[checks["reason_not_run"].isna()]
        edge = max(80, float(ran["percent_high"].max())) * 1.02
        rows = ""
        for i, c in enumerate(ran.to_dict("records")):
            low = max(0, c["percent_low"])
            rows += (
                f"<div class='line{' main' if i == 0 else ''}'><div class=what>{escape(c['name'])}"
                f"<span>{c['percent']:.0f}% ({c['percent_low']:.0f}% to {c['percent_high']:.0f}%)</span></div>"
                f"<div class=ci><u style='left:{low / edge:.1%};width:{(c['percent_high'] - low) / edge:.1%}'></u>"
                f"<s style='left:{c['percent'] / edge:.1%}'></s></div></div>"
            )
        st.html(rows + "<p class=small>The thin line on the left is 0%, meaning no gap.</p>")
        if checks["reason_not_run"].notna().any():
            st.markdown("Some other checks couldn't run yet, because too few flats fit them.")
