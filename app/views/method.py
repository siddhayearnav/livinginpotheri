"""Page 4: every formula in plain English, the limitations, and what is still missing."""

import streamlit as st

from shared import ROOT, plain_table, table

guideline = table("guideline_comparison.csv")
groups = table("rent_groups.csv")
zones = groups[groups["grouped_by"] == "zone"]
asking = int(zones.loc[zones["rent_type"] == "asking", "n"].sum())
actual = int(zones.loc[zones["rent_type"] == "actual", "n"].sum())
rooms = int((table("hostel_fees.csv")["checked_against_pdf"] == "yes").sum())

with st.container(key="sky"):
    st.html("<h1>How this was worked out</h1>")
    st.markdown(
        f"The numbers rest on **{asking} asking rents** logged by hand and **{rooms} hostel prices** checked against the university's own 2026-27 "
        f"circulars. There {'is' if actual == 1 else 'are'} **{actual} rent{'s' * (actual != 1)} that a flat really pays** so far, and it takes 5 to show any."
    )
    st.html("<div style='height:26px'></div>")

with st.container(key="ground"):
    text = (ROOT / "docs" / "method.md").read_text(encoding="utf-8")
    sections = {part.split("\n", 1)[0]: part.split("\n", 1)[1] for part in text.split("\n## ")[1:]}
    st.header("Limitations")
    st.markdown(sections.pop("Limitations"))

    st.header("Rent and the government's land value")
    rows = [
        [r["locality"], r["n_listings"], f"₹{r['rent_per_sqft_inr']:.1f}", r["n_streets"],
         f"{r['year_rent_percent_of_value']:.0f}%" if r["n_streets"] >= 5 else "waiting for street values"]
        for r in guideline.dropna(subset=["rent_per_sqft_inr"]).to_dict("records")
    ]
    st.html(plain_table(["Area", "Flats", "Middle rent per sq ft", "Streets", "A year's rent as % of land value"], rows, {1, 2, 3, 4}))

    st.header("The formulas")
    for name, body in sections.items():
        with st.expander(name):
            st.markdown(body)

    st.header("The numbers we chose")
    assumptions = table("assumptions.csv")
    st.html(plain_table(["What", "Value", "Where it comes from"], [[r["meaning"], f"{r['value']:g} {r['unit']}", r["source"]] for r in assumptions.to_dict("records")], set()))
