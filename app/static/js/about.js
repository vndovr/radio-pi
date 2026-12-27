// The links at the bottom of the page and the About panel.

import { $ } from "./dom.js";

// The author's Buy Me a Coffee page. While it is empty, the page does not ask for support.
const SUPPORT_URL = "https://buymeacoffee.com/radchuk";

const panel = $("#about");

for (const link of document.querySelectorAll("[data-support-link]")) link.href = SUPPORT_URL;
for (const element of document.querySelectorAll("[data-support]")) element.hidden = !SUPPORT_URL;

$("#about-button").addEventListener("click", () => panel.showModal());
$("#about-close").addEventListener("click", () => panel.close());
// The panel has no padding of its own, so a click on it means the area around the content.
panel.addEventListener("click", (event) => {
  if (event.target === panel) panel.close();
});
