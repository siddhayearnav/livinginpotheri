// Runs the site: opens pages, draws them, and listens to every control. A page is a function that returns HTML, so after a change the
// page is written again and only what differs is touched.
import * as analytics from "./analytics.js";
import * as feedback from "./feedback.js";
import { FIGURES } from "./made/figures.js";
import { Link } from "./share.js";
import { S } from "./state.js";

const NAME = "flatorhostel";
const PAGES = { // address: [file, name in the menu, name that feedback is filed under]
  "/": ["home", NAME, "opening"], "/compare": ["compare", "Compare"], "/my-place": ["mine", "My place"], "/calculator": ["calculator", "Calculator"],
  "/areas": ["areas", "Areas"], "/method": ["method", "Method"],
};
const FRESH = 15 * 60_000; // how long the prices stay good for
const PATIENCE = 1500; // the longest a page waits for today's prices before it opens with our own
const site = document.getElementById("site"), root = document.documentElement;
const open = {}; // the pages opened so far
let page = null, wanted = null;
let typing = null; // the box someone is typing in, left alone if today's prices arrive meanwhile

// ---- drawing

/** The same building with only its starting height changed counts as the same, so it doesn't grow twice. */
const still = (html) => html.replace(/--(from|was):[^;"]*/g, "").replace(/floors first/g, "floors");

/** Make `now` match `next`, touching only what differs, so that focus, open lists and typed words stay. */
function morph(now, next) {
  const theirs = (name) => name === "open" && now.tagName === "DETAILS"; // the visitor opens and closes these
  for (const { name, value } of [...next.attributes]) if (now.getAttribute(name) !== value && !theirs(name)) now.setAttribute(name, value);
  for (const { name } of [...now.attributes]) if (!next.hasAttribute(name) && !theirs(name)) now.removeAttribute(name);
  if (now.tagName === "INPUT") {
    if (now.type === "checkbox") now.checked = next.checked;
    else if (now.value !== next.value && now !== typing) now.value = next.value;
  }
  const old = [...now.childNodes], fresh = [...next.childNodes];
  fresh.forEach((child, i) => {
    const before = old[i];
    if (!before) return now.append(child);
    if (before.nodeType !== child.nodeType || before.nodeName !== child.nodeName) return before.replaceWith(child);
    if (child.nodeType !== Node.ELEMENT_NODE) {
      if (before.data !== child.data) before.data = child.data;
      return;
    }
    const { dataset } = child;
    if ("keep" in dataset && "keep" in before.dataset) return;
    if (dataset.key !== before.dataset.key) return before.replaceWith(child);
    if ("whole" in dataset) {
      if (before.source !== still(child.outerHTML)) before.replaceWith(marked(child));
      return;
    }
    morph(before, child);
  });
  old.slice(fresh.length).forEach((child) => child.remove());
  if (now.tagName === "SELECT") now.value = next.value;
}

/** Remember how a picture was written, because the browser writes it back differently. */
function marked(element) {
  element.source = still(element.outerHTML);
  return element;
}

const menu = (here) => `<nav class=nav>${Object.entries(PAGES).map(([address, [, name]]) => `<a href="${address}"${address === here ? ' aria-current="page"' : ""}>${name}</a>`).join("")}${feedback.button("top", "Give feedback")}</nav>`;
const end = () => `<footer class=end>${feedback.button("last", "Seen a wrong price? Tell us")}<p class=small>${NAME} is an independent student project, not run by the university. It compares costs and has no flats to rent out. Station positions are from OpenStreetMap.${analytics.counting ? " Google Analytics counts visits, using cookies." : ""}</p><p class=by>Made by Arnav Siddhaye, SRM KTR</p></footer>`;

function draw() {
  for (const [name, colour] of Object.entries(FIGURES.looks[S.look])) root.style.setProperty(`--${name}`, colour);
  root.style.setProperty("--train", S.train);
  const box = document.createElement("template"), address = Object.keys(PAGES).find((path) => PAGES[path] === page.about);
  box.innerHTML = `<div id=site>${menu(address)}${page.view()}${end()}</div>`;
  const next = box.content.firstChild;
  next.querySelectorAll("[data-whole]").forEach(marked);
  if (site.dataset.page === page.about[0]) morph(site, next);
  else site.replaceChildren(...next.childNodes);
  site.dataset.page = page.about[0];
  page.after?.();
}

// ---- prices

let asking = null;

/** Fetch today's prices, at most every 15 minutes. Without them the site shows our own figures. */
function prices() {
  if (S.read && Date.now() - S.read < FRESH) return null;
  asking ??= fetch("/api/prices", { signal: AbortSignal.timeout(20_000) }).then((reply) => (reply.ok ? reply.json() : null)).catch(() => null).then((figures) => {
    asking = null;
    if (!figures) return;
    const same = JSON.stringify(figures) === JSON.stringify(S.prices);
    Object.assign(S, { prices: figures, read: Date.now() });
    if (page && !same) draw();
  });
  return asking;
}

// ---- opening pages

const titleOf = (about) => (about[0] === "home" ? `${NAME}: what a flat or hostel near campus costs` : `${about[1]} | ${NAME}`);
const pathOf = (url) => (url.pathname.replace(/\/+$/, "") || "/");

async function show(first = false) {
  const about = PAGES[pathOf(location)] ?? PAGES["/"];
  wanted = about;
  const fetched = prices();
  if (!open[about[0]]) {
    try {
      open[about[0]] = await import(`./pages/${about[0]}.js`);
    } catch (error) {
      if (!first) location.reload(); // the site was updated since this page was opened
      throw error;
    }
  }
  if (fetched && !S.read && about[0] !== "home") await Promise.race([fetched, new Promise((done) => setTimeout(done, PATIENCE))]);
  if (wanted !== about) return; // they went elsewhere meanwhile
  if (first) open[about[0]].open?.(new Link(location.search)); // someone's link, applied once
  page = { ...open[about[0]], about };
  Object.assign(S, { heights: {}, train: "arrive" }); // the buildings rise from the ground again
  document.title = titleOf(about);
  draw();
}

async function go(address) {
  analytics.opening(address, titleOf(PAGES[address]));
  history.pushState(null, "", address);
  await show();
  scrollTo(0, 0);
}

addEventListener("popstate", () => {
  analytics.opening(location.pathname, titleOf(PAGES[pathOf(location)] ?? PAGES["/"]));
  show();
});

// ---- listening

/** File a choice under its name, then draw the page again. */
function set(key, value) {
  if (!page.changed?.(key, value)) {
    if (key.startsWith("form-")) S.drafts[S.home][key.slice(5)] = value;
    else if (value === null) delete S.picks[key]; // an emptied box goes back to what it opened with
    else S.picks[key] = value;
  }
  draw();
}

/** The number in a box, inside its limits. Null when it's empty or not a number. */
function read(input, move = 0) {
  const typed = input.value.replace(/[,\s₹]/g, ""), step = Number(input.getAttribute("step"));
  let value = typed === "" || !Number.isFinite(Number(typed)) ? null : Number(typed);
  if (move) value = (value ?? 0) + move * step;
  if (value === null) return null;
  if (Number.isInteger(step)) value = Math.round(value);
  return Math.min(Math.max(value, Number(input.getAttribute("min"))), Number(input.getAttribute("max") ?? 1e9));
}

function commit(input, move) {
  typing = null;
  set(input.dataset.number, read(input, move));
}

function act(name, value) {
  if (name === "feedback") return feedback.open(page.about[2] ?? page.about[1]);
  if (name === "copy") return copy();
  if (name === "whatsapp") return window.open(`https://wa.me/?text=${encodeURIComponent(document.querySelector(".copy pre").textContent)}`, "_blank", "noopener");
  if (!page.actions[name](value, go, draw)) draw(); // one that opens another page draws nothing here
}

async function copy() {
  const text = document.querySelector(".copy pre"), pressed = document.querySelector("[data-do=copy]");
  try {
    await navigator.clipboard.writeText(text.textContent);
  } catch {
    getSelection().selectAllChildren(text); // the browser won't let us copy, so leave the words picked out for them
    return;
  }
  pressed.textContent = "Copied";
  setTimeout(() => (pressed.textContent = "Copy"), 2000);
}

/** Pick one of a row of choices. */
function pick(button) {
  const { pick: key, value, need } = button.dataset, on = button.getAttribute("aria-checked") === "true";
  if (on && need === "true") return;
  const chosen = on ? null : JSON.parse(value), window_ = button.closest("dialog");
  if (window_) window_.dispatchEvent(new CustomEvent("pick", { detail: chosen }));
  else set(key, chosen);
}

document.addEventListener("click", (event) => {
  const target = event.target.closest("a,button,summary");
  if (!target) return;
  const { dataset } = target;
  if (target.tagName === "A") {
    const url = new URL(target.href);
    if (url.origin !== location.origin || !(pathOf(url) in PAGES) || event.ctrlKey || event.metaKey || event.shiftKey || event.button) return;
    event.preventDefault();
    go(url.pathname);
  } else if (dataset.pick) pick(target);
  else if (dataset.step) commit(target.parentElement.querySelector("input"), Number(dataset.step));
  else if (dataset.do) act(dataset.do, dataset.value);
});

document.addEventListener("input", ({ target }) => (typing = target.dataset.number ? target : null));

document.addEventListener("change", ({ target }) => {
  const { number, select, check } = target.dataset;
  if (number) commit(target);
  else if (select) set(select, select.startsWith("mine-") ? target.selectedOptions[0].text : Number(target.value));
  else if (check) set(check, target.checked);
});

document.addEventListener("submit", (event) => {
  if (!event.target.classList.contains("ask")) return;
  event.preventDefault();
  const box = document.activeElement;
  if (box?.dataset.number) S.drafts[S.home][box.dataset.number.slice(5)] = read(box); // Enter in a box sends what's in it
  act("submit");
});

document.addEventListener("keydown", (event) => {
  const { target, key } = event, way = { ArrowUp: 1, ArrowRight: 1, ArrowDown: -1, ArrowLeft: -1 }[key];
  if (target.dataset?.number) {
    if (key === "ArrowUp" || key === "ArrowDown") {
      event.preventDefault();
      commit(target, way);
    } else if (key === "Enter" && !target.closest("form")) commit(target);
  } else if (target.dataset?.pick && way) {
    event.preventDefault();
    const row = [...target.parentElement.children], at = row.indexOf(target), down = key === "ArrowDown" || key === "ArrowRight" ? 1 : -1;
    const next = row[(at + down + row.length) % row.length], name = target.dataset.pick;
    if (next.getAttribute("aria-checked") !== "true") pick(next);
    document.querySelector(`[data-pick="${CSS.escape(name)}"][data-value="${CSS.escape(next.dataset.value)}"]`)?.focus();
  }
});

analytics.start();
show(true);
