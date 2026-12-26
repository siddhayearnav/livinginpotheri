"""The livinginpotheri site. Its text says "the campus", never the university's name. Run from the project folder:

    streamlit run app/app.py
"""

import streamlit as st

import shared

st.set_page_config(page_title="livinginpotheri", page_icon="🏙️", layout="wide", initial_sidebar_state="collapsed")
st.html(f"<style>{shared.STYLE}</style>")

pages = [
    st.Page("views/compare.py", title="Compare", default=True),
    st.Page("views/calculator.py", title="Calculator", url_path="calculator"),
    st.Page("views/areas.py", title="Areas", url_path="areas"),
    st.Page("views/method.py", title="Method", url_path="method"),
]
page = st.navigation(pages, position="hidden")
here = [item.title for item in pages].index(page.title) + 1
st.html(f"<style>.st-key-nav>:nth-child({here}) a{{box-shadow:inset 0 -3px 0 #33091f!important}}</style>")
with st.container(key="nav", horizontal=True, gap="small"):
    for item in pages:
        st.page_link(item)
page.run()
with st.container(key="end"):
    shared.footer()
