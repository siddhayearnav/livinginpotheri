"""Method: every formula in plain English, the limitations, and what is still missing."""

import streamlit as st

from shared import ROOT, plain_table, table

guideline = table("guideline_comparison.csv")

with st.container(key="sky"):
    st.html("<h1>How we worked it out</h1>")
    st.markdown(
        "Hostel prices come from the university's own 2026-27 circulars. Flat rents are advertised prices from December 2026, which may be higher "
        "than what people end up paying. The sample is small, so treat every flat figure as approximate."
    )
    st.html("<div style='height:22px'></div>")

with st.container(key="ground"):
    text = (ROOT / "docs" / "method.md").read_text(encoding="utf-8")
    sections = {part.split("\n", 1)[0]: part.split("\n", 1)[1] for part in text.split("\n## ")[1:]}
    st.header("What this can't tell you")
    st.markdown(sections.pop("Limitations"))

    st.header("Rent and the government's land value")
    rows = [
        [r["locality"], f"₹{r['rent_per_sqft_inr']:.1f}",
         f"{r['year_rent_percent_of_value']:.0f}%" if r["n_streets"] >= 5 else "waiting for street values"]
        for r in guideline.dropna(subset=["rent_per_sqft_inr"]).to_dict("records")
    ]
    st.html(plain_table(["Area", "Middle rent per sq ft", "A year's rent as % of land value"], rows, {1, 2}))

    st.header("The formulas")
    for name, body in sections.items():
        with st.expander(name):
            st.markdown(body)

    st.header("The numbers we chose")
    assumptions = table("assumptions.csv")
    st.html(plain_table(["What", "Value", "Where it comes from"], [[r["meaning"], f"{r['value']:g} {r['unit']}", r["source"]] for r in assumptions.to_dict("records")], set()))
