// Feedback from visitors: a small window, open from the menu and from the end of every page. The messages go to the owner's private repository.
import { S } from "./state.js";
import { choose } from "./ui.js";

const KINDS = ["Wrong price", "Not working", "Idea"];
const WAIT = 20_000, PER_VISIT = 5; // time between messages, and messages in one visit
const SAID = {
  saved: "Sent. Thank you!", empty: "Write something first, then send it.", wait: "You just sent one. Wait a few seconds, then send the next.",
  full: "That's all we can take for now. Please try again later.", failed: "That didn't send. Your words are still in the box, so please try again in a minute.",
};

export const button = (place, label) => (S.prices.saving ? `<button type=button class="feedback ${place}" data-do=feedback>${label}</button>` : "");

async function send(kind, words, page) {
  const { feedback } = S.sent;
  if (!words.trim()) return "empty";
  if (feedback.length && Date.now() - feedback.at(-1) < WAIT) return "wait";
  if (feedback.length >= PER_VISIT) return "full";
  try {
    const reply = await fetch("/api/feedback", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ kind, words, page }) });
    if (reply.status === 429) return "full";
    if (!reply.ok) return "failed";
  } catch {
    return "failed";
  }
  feedback.push(Date.now());
  return "saved";
}

/** Open the window. `page` is the name the message is filed under. */
export function open(page) {
  const box = document.createElement("dialog");
  let kind = KINDS[0];
  box.setAttribute("aria-labelledby", "feedback-title");
  box.innerHTML = `<form method=dialog><button class=close aria-label="Close">✕</button></form><h2 id=feedback-title>Tell us what to fix</h2>
    <form class=message novalidate><div class=kinds>${choose("feedback-kind", "What is it about?", KINDS, kind)}</div>
    <div class=words><div class=label><label for=feedback-words>Your feedback</label></div><textarea id=feedback-words maxlength=1000 placeholder="For example: what you pay, and where"></textarea></div>
    <p class=caption>Please leave out names, phone numbers and flat numbers. Only the student who runs this site reads it.</p>
    <button type=submit class=submit>Send feedback</button><div role=status></div></form>`;
  const form = box.querySelector(".message"), status = box.querySelector("[role=status]"), pressed = form.querySelector(".submit");
  box.addEventListener("click", (event) => event.target === box && box.close()); // a click beside the window
  box.addEventListener("pick", (event) => {
    kind = event.detail;
    box.querySelector(".kinds").innerHTML = choose("feedback-kind", "What is it about?", KINDS, kind);
    box.querySelector("[aria-checked=true]").focus();
  });
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    event.stopPropagation();
    pressed.disabled = true;
    const result = await send(kind, form.querySelector("textarea").value, page);
    pressed.disabled = false;
    status.innerHTML = `<p class=alert>${SAID[result]}</p>`;
  });
  box.addEventListener("close", () => box.remove());
  document.body.append(box);
  box.showModal();
}
