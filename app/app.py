"""The flatorhostel site. Its text says "the campus", never the university's name. Run from the project folder:

    streamlit run app/app.py
"""

import sys
from importlib import import_module
from pathlib import Path
from threading import Lock

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
CODE = (ROOT / "app", ROOT / "flatorhostel")


@st.cache_resource
def loaded() -> dict:
    """The version of our own files that Python has in memory, shared by every visitor."""
    return {"version": None, "lock": Lock()}


def reload_after_update() -> None:
    """Forget our own modules when their files change.

    The host pulls each GitHub push into the running app. It reads the page files again but keeps
    old imported modules, so a page can call a function that the old module doesn't have.
    """
    version = sorted((str(path), path.stat().st_mtime_ns) for folder in CODE for path in [*folder.rglob("*.py"), *folder.rglob("*.css")])
    if loaded()["version"] == version:
        return
    for name, module in list(sys.modules.items()):
        file = getattr(module, "__file__", None)
        if name != "__main__" and file and any(folder in Path(file).parents for folder in CODE):
            sys.modules.pop(name, None)
    loaded()["version"] = version


with loaded()["lock"]:  # one visitor at a time, so nobody imports a module while another visitor's run is dropping it
    reload_after_update()
    feedback, shared = import_module("feedback"), import_module("shared")
    for name in ("gate", "options", "share", "train", "visitors"):
        import_module(name)

st.set_page_config(page_title=shared.TITLE, page_icon="🏙️", layout="wide", initial_sidebar_state="collapsed")
st.html(f"<style>{shared.STYLE}</style>")

pages = [
    st.Page("views/home.py", title=shared.NAME, default=True),
    st.Page("views/compare.py", title="Compare", url_path="compare"),
    st.Page("views/mine.py", title="My place", url_path="my-place"),
    st.Page("views/calculator.py", title="Calculator", url_path="calculator"),
    st.Page("views/areas.py", title="Areas", url_path="areas"),
    st.Page("views/method.py", title="Method", url_path="method"),
]
page = st.navigation(pages, position="hidden")
here = [item.title for item in pages].index(page.title) + 1
if st.session_state.get("open_page") != here:  # a new page: its buildings rise from the ground
    st.session_state.update(open_page=here, heights={}, train="arrive")
tab = f".st-key-nav>:nth-child({here}) a::after{{transform:none!important}}" if here > 1 else ""  # the opening has no tab of its own
colours = ";".join(f"--{name}:{colour}" for name, colour in shared.look().items())
# A name of its own for each page's entrance, so that the browser plays it again on every page.
st.html(f"<style>{tab}@keyframes enter{here}{{from{{opacity:0;transform:translateY(18px)}}}}:root{{--enter:enter{here};--train:{st.session_state['train']};{colours}}}</style>")
with st.container(key="nav", horizontal=True, gap="small"):
    for item in pages:
        st.page_link(item)
    feedback.button("opening" if here == 1 else page.title, "top", "Give feedback")
page.run()
with st.container(key="end"):
    feedback.button("opening" if here == 1 else page.title, "end", "Seen a wrong price? Tell us")
    shared.footer()
