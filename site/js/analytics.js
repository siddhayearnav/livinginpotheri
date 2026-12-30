// Google Analytics: counts visits and pages. A shared link holds someone's rent, so Google only gets a page's own address, never what follows the question mark.
const id = document.body.dataset.analytics;

function tag() {
  window.dataLayer.push(arguments); // Google's script reads the arguments object itself
}

export const counting = Boolean(id);
let last = document.referrer;

/** Say which page is about to open. Google's script counts it by itself when the address changes. */
export function opening(path, title) {
  if (!id) return;
  const address = location.origin + path;
  tag("set", { page_location: address, page_title: title, page_referrer: last });
  last = address;
}

export function start() {
  if (!id) return;
  window.dataLayer = window.dataLayer || [];
  opening(location.pathname, document.title);
  tag("js", new Date());
  tag("config", id, { allow_google_signals: false, allow_ad_personalization_signals: false });
  document.head.append(Object.assign(document.createElement("script"), { async: true, src: `https://www.googletagmanager.com/gtag/js?id=${id}` }));
}
