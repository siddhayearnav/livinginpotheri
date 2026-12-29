"""Feedback from visitors. Each message becomes an issue in the owner's private GitHub repository.

The host doesn't keep files that the app writes, so messages can't be stored beside it. The button
stays hidden until the app's secrets hold a `feedback_token`; the private repository's README has the steps.
"""

import json
import re
import time
from http.client import HTTPException
from urllib.request import Request, urlopen

import streamlit as st

REPOSITORY = "siddhayearnav/flatorhostel-feedback"  # must stay private: visitors are told that only the owner reads this
KINDS = ["Wrong price", "Not working", "Idea"]
LONGEST = 1000
WAIT, PER_VISITOR, PER_HOUR = 20, 5, 100  # seconds between messages, messages in one visit, messages from everyone


def token() -> str | None:
    try:
        return st.secrets.get("feedback_token")
    except FileNotFoundError:  # no secrets at all, as on a fresh copy
        return None


def without_contacts(text: str) -> str:
    """Take out phone numbers and email addresses, which this project never keeps."""
    text = re.sub(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", "[email removed]", text)
    return re.sub(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{9}(?!\d)", "[number removed]", text)


def ask_github(path: str, key: str, data: dict | None = None) -> dict:
    request = Request(
        f"https://api.github.com/repos/{REPOSITORY}{path}", data=json.dumps(data).encode() if data else None,
        headers={"Authorization": f"Bearer {key}", "Accept": "application/vnd.github+json", "User-Agent": "flatorhostel"},
    )
    with urlopen(request, timeout=10) as reply:
        return json.load(reply)


def send(kind: str, words: str, page: str, key: str) -> bool:
    """Store one message. False means it wasn't saved."""
    words = without_contacts(words.strip()).replace("`", "'")
    body = f"````text\n{words}\n````\n\nSent from the {page} page."  # as plain text, so a visitor can't tag people or add links
    try:
        if not ask_github("", key)["private"]:
            return False
        ask_github("/issues", key, {"title": f"{kind} ({page})", "body": body})
    except (OSError, HTTPException, ValueError, KeyError):
        return False
    return True


@st.cache_resource
def recent() -> list[float]:
    """When messages from all visitors were sent, to stop a flood."""
    return []


def too_many(now: float) -> str | None:
    mine, everyone = st.session_state.setdefault("feedback_sent", []), recent()
    everyone[:] = [sent for sent in everyone if now - sent < 3600]
    if mine and now - mine[-1] < WAIT:
        return "You just sent one. Wait a few seconds, then send the next."
    if len(mine) >= PER_VISITOR or len(everyone) >= PER_HOUR:
        return "That's all we can take for now. Please try again later."
    return None


@st.dialog("Tell us what to fix")
def form(page: str) -> None:
    with st.form("feedback", border=False):
        kind = st.segmented_control("What is it about?", KINDS, default=KINDS[0], required=True)
        words = st.text_area("Your feedback", max_chars=LONGEST, height=140, placeholder="For example: what you pay, and where")
        st.caption("Please leave out names, phone numbers and flat numbers. Only the student who runs this site reads it.")
        pressed = st.form_submit_button("Send feedback", type="primary")
    if not pressed:
        return
    now = time.time()
    if not words.strip():
        st.error("Write something first, then send it.")
    elif problem := too_many(now):
        st.error(problem)
    elif send(kind, words, page, token() or ""):
        st.session_state["feedback_sent"].append(now)
        recent().append(now)
        st.success("Sent. Thank you!")
    else:
        st.error("That didn't send. Your words are still in the box, so please try again in a minute.")


def button(page: str, place: str, label: str) -> None:
    if token() and st.button(label, key=f"feedback_{place}"):
        form(page)
