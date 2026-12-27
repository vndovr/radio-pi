// The volume button and its slider. The browser and the device have separate levels:
// the first is kept in this browser, the second on the server, for all pages.

import { api, errorText } from "./api.js";
import { $ } from "./dom.js";
import { t } from "./i18n.js";
import { readStorage, VOLUME_KEY, writeStorage } from "./storage.js";
import { showToast } from "./toast.js";

const SEND_PAUSE = 150; // Milliseconds between requests while the slider moves.

const audio = $("#audio");
const box = $("#volume");
const button = $("#volume-button");
const panel = $("#volume-panel");
const slider = $("#volume-slider");

let output = "browser"; // The output that the slider controls now.
let browserVolume = loadBrowserVolume();
let piVolume = null; // Unknown until the server reports it.
let moves = 0; // Counts slider moves, so an older answer of the server can be ignored.
let sending = false;

// iPhones ignore volume set by a page: only their own buttons work.
const browserVolumeWorks = (() => {
  const probe = new Audio();
  probe.volume = 0.5;
  return probe.volume === 0.5;
})();

function loadBrowserVolume() {
  const value = parseInt(readStorage(VOLUME_KEY), 10);
  return value >= 0 && value <= 100 ? value : 100;
}

export function renderVolume(currentOutput) {
  output = currentOutput;
  const value = output === "pi" ? piVolume : browserVolume;
  const shown = output === "pi" ? value !== null : browserVolumeWorks;
  box.hidden = !shown;
  if (!shown) {
    setOpen(false);
    return;
  }
  slider.value = value;
  slider.style.setProperty("--level", `${value}%`);
  button.dataset.level = value === 0 ? "off" : value < 50 ? "low" : "high";
  const label = `${t("volume")}: ${t(output === "pi" ? "onDevice" : "inBrowser")}`;
  button.title = label;
  button.setAttribute("aria-label", label);
  slider.setAttribute("aria-label", label);
}

// Another page can change the volume of the device too. Call this before asking the
// server, and the returned function with its answer: a slider moved here meanwhile wins.
export function followPiVolume() {
  const movesBefore = moves;
  return (volume) => {
    if (movesBefore !== moves || sending || slider.matches(":active")) return;
    piVolume = volume;
    renderVolume(output);
  };
}

function changeVolume(value) {
  moves += 1;
  if (output === "pi") {
    piVolume = value;
    sendPiVolume();
  } else {
    browserVolume = value;
    audio.volume = value / 100;
    writeStorage(VOLUME_KEY, String(value));
  }
  renderVolume(output);
}

// Sends one request at a time with a short pause, and always the last value.
async function sendPiVolume() {
  if (sending) return;
  sending = true;
  let sent;
  try {
    while (sent !== piVolume) {
      sent = piVolume;
      await api.piVolume(sent);
      await new Promise((resolve) => setTimeout(resolve, SEND_PAUSE));
    }
  } catch (error) {
    showToast(errorText(error));
  }
  sending = false;
}

function setOpen(open) {
  panel.hidden = !open;
  button.setAttribute("aria-expanded", String(open));
}

audio.volume = browserVolume / 100;
button.addEventListener("click", () => {
  setOpen(panel.hidden);
  if (!panel.hidden) slider.focus({ focusVisible: false });
});
slider.addEventListener("input", () => changeVolume(slider.valueAsNumber));
box.addEventListener("keydown", (event) => {
  if (event.key !== "Escape" || panel.hidden) return;
  setOpen(false);
  button.focus();
});
// Closes the panel when focus or a tap goes elsewhere.
box.addEventListener("focusout", (event) => {
  if (event.relatedTarget && !box.contains(event.relatedTarget)) setOpen(false);
});
document.addEventListener("pointerdown", (event) => {
  if (!box.contains(event.target)) setOpen(false);
});
