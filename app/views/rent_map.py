"""Page 2: middle rents by locality. Markers sit at stations, never at a listing."""

import folium
import streamlit as st

from places import GATE, STOPS
from shared import plain_table, rupees, table

sky = st.container(key="sky")
ground = st.container(key="ground")
sky.html("<h1>Rents along the line</h1>")
sky.markdown("Each sign shows the middle asking rent for one area. It points to the area's railway station, or the town centre for Maraimalai Nagar, and never to anyone's address.")
size = sky.segmented_control("Flat size", ["Any size", "2 BHK", "3 BHK"], default="Any size", required=True)

groups = table("rent_groups.csv")
asking = groups[groups["rent_type"] == "asking"]


def find(area: str) -> dict:
    by, name = ("locality", area) if size == "Any size" else ("locality and bhk", f"{area}, {size[0]}")
    row = asking[(asking["grouped_by"] == by) & (asking["group"] == name)]
    return row.iloc[0].to_dict() if len(row) else {"n": 0, "hidden": "none yet"}


found = {area: find(area) for area in STOPS}
rent_map = folium.Map(location=[12.832, 80.049], zoom_start=13, zoom_snap=0.5, tiles="OpenStreetMap", control_scale=True, scrollWheelZoom=False)
folium.PolyLine([stop[1:] for stop in STOPS.values()], color="#33091f", weight=4, opacity=0.75).add_to(rent_map)
for area, row in found.items():
    tamil, lat, lon = STOPS[area]
    shown = not isinstance(row["hidden"], str)
    detail = f"{rupees(row['median'])}" if shown else "too few flats"
    paint = "#4a1236" if area in ("Potheri", "Kattankulathur") else "#b2435a"
    shift = "16px" if area == "Maraimalai Nagar" else "calc(-100% - 16px)"  # the last two stops are too close to share a side
    folium.CircleMarker([lat, lon], radius=6, color="#33091f", weight=3, fill=True, fill_color="#ffe7a0", fill_opacity=1).add_to(rent_map)
    sign = (
        f"<div style=\"transform:translate({shift},-50%);width:max-content;background:{paint};border-radius:3px;"
        "padding:5px 10px 6px;font:600 13px/1.2 system-ui,sans-serif;color:#fff;text-align:center;box-shadow:0 0 0 2px #fff\">"
        f"{area}<br><b style='font-size:{17 if shown else 13}px;font-weight:{800 if shown else 400};color:#ffe7a0'>{detail}</b></div>"
    )
    text = f"<b>{area}</b> {tamil}<br>{row['n']} flats"
    if shown:
        text += f"<br>Middle rent {rupees(row['median'])}<br>Range {rupees(row['lowest'])} to {rupees(row['highest'])}"
    folium.Marker([lat, lon], icon=folium.DivIcon(html=sign, icon_size=(0, 0), icon_anchor=(0, 0)), popup=folium.Popup(text, max_width=240)).add_to(rent_map)
folium.CircleMarker(GATE, radius=8, color="#ffffff", weight=2, fill=True, fill_color="#1f4fa3", fill_opacity=1, tooltip="campus main gate").add_to(rent_map)
rent_map.fit_bounds([[12.793, 80.0], [12.870, 80.076]])
sky.iframe(rent_map.get_root().render(), height=520)
sky.caption("The blue dot is the campus main gate. Darker signs are near campus. Tap a sign for the range.")
sky.html("<div style='height:14px'></div>")

rows = [
    [area, row["n"], rupees(row["median"]), f"{rupees(row['lowest'])} to {rupees(row['highest'])}"]
    if not isinstance(row["hidden"], str) else [area, row["n"], "hidden", "needs 5 flats"]
    for area, row in found.items()
]
ground.html(plain_table(["Area", "Flats", "Middle rent", "Range"], rows, {1, 2, 3}))
ground.markdown(
    "Areas have different mixes of flats. Potheri has many large furnished ones, so compare the same size, or use the premium page, "
    "which allows for size and furnishing."
)
