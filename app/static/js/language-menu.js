// The language button and its list, usable with a mouse, touch and the keyboard.

import { $, setText } from "./dom.js";
import { language, setLanguage, t } from "./i18n.js";

const menu = $("#language");
const button = $("#language-button");
const list = $("#language-list");
const options = [...list.children];
const COLUMN = options.length / 2; // The list has two columns of equal height.

let changed = () => {};

export function onLanguageChange(listener) {
  changed = listener;
}

export function renderLanguageMenu() {
  for (const option of options) {
    const selected = option.dataset.language === language;
    option.setAttribute("aria-selected", String(selected));
    if (selected) setText($("#language-name"), option.textContent);
  }
  button.setAttribute("aria-label", `${t("language")}: ${$("#language-name").textContent}`);
}

function setOpen(open) {
  if (open === !list.hidden) return;
  list.hidden = !open;
  button.setAttribute("aria-expanded", String(open));
  if (open) options.find((option) => option.dataset.language === language).focus();
}

function choose(option) {
  setLanguage(option.dataset.language);
  changed();
  button.focus();
  setOpen(false);
}

button.addEventListener("click", () => setOpen(list.hidden));
button.addEventListener("keydown", (event) => {
  if (event.key !== "ArrowDown" && event.key !== "ArrowUp") return;
  event.preventDefault();
  setOpen(true);
});
list.addEventListener("click", (event) => {
  const option = event.target.closest("[data-language]");
  if (option) choose(option);
});
list.addEventListener("keydown", (event) => {
  const index = options.indexOf(document.activeElement);
  const last = options.length - 1;
  const target = {
    ArrowDown: Math.min(index + 1, last),
    ArrowUp: Math.max(index - 1, 0),
    ArrowRight: index + COLUMN <= last ? index + COLUMN : index,
    ArrowLeft: index - COLUMN >= 0 ? index - COLUMN : index,
    Home: 0,
    End: last,
  }[event.key];
  if (target !== undefined) {
    event.preventDefault();
    options[target].focus();
  } else if (event.key === "Enter" || event.key === " ") {
    event.preventDefault();
    choose(options[index]);
  } else if (event.key === "Escape") {
    setOpen(false);
    button.focus();
  }
});
// Closes the list when focus or a tap goes elsewhere.
menu.addEventListener("focusout", (event) => {
  if (!menu.contains(event.relatedTarget)) setOpen(false);
});
document.addEventListener("pointerdown", (event) => {
  if (!menu.contains(event.target)) setOpen(false);
});
