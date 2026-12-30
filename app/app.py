"""The site's old address. It sends visitors to the new one, on the same page and with the same link."""

import json
from urllib.parse import urlencode

import streamlit as st

NEW = "https://flatorhostel.vercel.app"
PAGES = ["compare", "my-place", "calculator", "areas", "method"]


def moved(path: str = "") -> None:
    query = urlencode(st.query_params.to_dict())
    address = f"{NEW}/{path}{'?' + query if query else ''}"
    st.title("flatorhostel has moved")
    st.write("It's now at flatorhostel.vercel.app, with the same pages and prices.")
    st.link_button("Open the new site", address, type="primary")
    st.html(f"<script>try {{ window.top.location.replace({json.dumps(address)}) }} catch {{}}</script>", unsafe_allow_javascript=True)


def page(path: str) -> st.Page:
    return st.Page(lambda: moved(path), title="flatorhostel has moved", url_path=path or None, default=not path)


st.set_page_config(page_title="flatorhostel has moved", page_icon="🏙️")
st.navigation([page(path) for path in ["", *PAGES]], position="hidden").run()
