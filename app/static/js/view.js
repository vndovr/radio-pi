// Draws the player and the station lists, and handles their buttons.

import { $, setText } from "./dom.js";
import { addFavorite, favorites, isFavorite, removeFavorite } from "./favorites.js";
import { t } from "./i18n.js";
import { monogramOf, toneOf } from "./monogram.js";
import * as player from "./player.js";
import { focusSearch, isSearching, results } from "./search.js";
import { flagUrl, genresOf, iconUrl, nameOf, ownNameOf, placeOf, qualityOf } from "./station.js";
import { showToast } from "./toast.js";
import { renderVolume } from "./volume.js";

const HEART = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20s-7.5-4.6-7.5-10.2A4.1 4.1 0 0 1 12 7.4a4.1 4.1 0 0 1 7.5 2.4C19.5 15.4 12 20 12 20Z"/></svg>';

const favoritesPanel = $("#favorites");
const resultsPanel = $("#results");
const favoritesToggle = $("#favorites-toggle");
const addCurrent = $("#add-current");
const outputButtons = document.querySelectorAll("[data-output]");

// During a search: whether to open the favorites again afterwards. Otherwise null.
let reopenFavorites = null;

/* ---------- Pictures ---------- */

// The player is drawn often. Setting the same address again would reload the picture.
function setImage(image, url) {
  if (image.dataset.url === url) return false;
  image.dataset.url = url;
  image.src = url;
  return true;
}

// Shows nothing without an address. A picture that failed to load stays hidden.
function showImage(image, url) {
  if (!url) {
    image.hidden = true;
    delete image.dataset.url;
  } else if (setImage(image, url)) {
    image.hidden = false;
  }
}

function hideWhenBroken(image) {
  image.addEventListener("error", () => { image.hidden = true; });
}

// The frame shows the monogram, or a plain symbol, while the picture in it is hidden.
function setArt(frame, station) {
  frame.dataset.monogram = station ? monogramOf(ownNameOf(station)) : "";
  frame.dataset.tone = station ? toneOf(station) : "";
  showImage(frame.querySelector("img"), station && iconUrl(station));
}

/* ---------- The player ---------- */

// The kind picks the small icon, the key picks the words.
function statusOf() {
  if (!player.current) return ["hint", "chooseHint"];
  if (player.offline && player.output === "pi") return ["error", "offline"];
  if (player.phase === "loading") return ["loading", "connecting"];
  if (player.phase === "error") return ["error", player.errorKey];
  if (player.phase === "playing") return ["playing", player.output === "pi" ? "playingDevice" : "playingBrowser"];
  return ["stopped", "stopped"];
}

export function renderPlayer() {
  const { current } = player;
  const [statusKind, statusKey] = statusOf();
  $("#player").dataset.phase = player.phase;
  $("#player").classList.toggle("empty", !current);
  $("#status-line").dataset.status = statusKind;
  setText($("#status"), t(statusKey));
  setText($("#now-name"), current ? nameOf(current) : t("chooseStation"));
  setText($("#now-place"), current ? placeOf(current) : "");
  setText($("#now-genres"), current ? genresOf(current) : "");
  setText($("#now-quality"), current ? qualityOf(current) : "");
  showImage($("#now-flag"), current && flagUrl(current));
  setArt($("#now-art"), current);

  outputButtons.forEach(renderOutputButton);
  renderVolume(player.output);
  document.querySelectorAll(".station").forEach(renderRowState);

  addCurrent.hidden = !current || isFavorite(current);
  if (current) setText(addCurrent, t("addCurrent", { name: nameOf(current) }));

  if ("mediaSession" in navigator) {
    navigator.mediaSession.metadata = current && player.isActive() && player.output === "browser"
      ? new MediaMetadata({ title: nameOf(current), artist: "Radio Pi" })
      : null;
  }
}

function renderOutputButton(button) {
  const target = button.dataset.output;
  const active = target === player.output && player.isActive();
  const unavailable = target === "pi" && !player.piAvailable;
  const label = `${t(active ? "stop" : "play")}: ${t(target === "pi" ? "onDevice" : "inBrowser")}`;
  button.classList.toggle("active", active);
  button.setAttribute("aria-label", label);
  button.setAttribute("aria-disabled", String(unavailable));
  button.title = unavailable ? t(player.offline ? "offline" : "deviceOff") : label;
}

// Each output has one button: it plays the current station there, or stops it.
function pressOutput(target) {
  if (target === "pi" && !player.piAvailable) {
    showToast(t(player.offline ? "offline" : "deviceOff"));
  } else if (target === player.output && player.isActive()) {
    player.stop();
  } else if (player.current) {
    player.play(player.current, target);
  } else {
    // Nothing to play yet: remember the output and lead to the stations.
    player.chooseOutput(target);
    if (favorites.length) setFavoritesOpen(true);
    else focusSearch();
  }
}

export function setFavoritesOpen(open) {
  favoritesPanel.hidden = !open;
  favoritesToggle.setAttribute("aria-expanded", String(open));
  resultsPanel.hidden = open && isSearching; // One list at a time.
  if (reopenFavorites !== null) reopenFavorites = open;
}

// New results take the place of the favorites. The button brings either list back.
export function showResults() {
  if (isSearching) {
    const reopen = reopenFavorites ?? !favoritesPanel.hidden;
    setFavoritesOpen(false);
    reopenFavorites = reopen;
  } else if (reopenFavorites !== null) {
    setFavoritesOpen(reopenFavorites);
    reopenFavorites = null;
  }
  renderResults();
}

/* ---------- Station lists ---------- */

// Each list is drawn on its own. renderPlayer() then fills in the state of all rows,
// so a heart in the other list changes in place, with its smooth transition.

export function renderFavorites() {
  $("#favorites-empty").hidden = favorites.length > 0;
  $("#favorites-list").replaceChildren(...favorites.map((station) => makeRow(station, false)));
  renderPlayer();
}

export function renderResults() {
  $("#results-list").replaceChildren(...results.map((station) => makeRow(station, true)));
  renderPlayer();
}

function makeRow(station, isResult) {
  const row = document.createElement("li");
  row.className = "station";
  row.station = station; // renderRowState() needs it.
  row.append(makeStationButton(station, isResult));
  if (isResult) row.append(makeResultButton(station));
  row.append(makeHeartButton(station));
  return row;
}

// The picture and the name: the wide part of a row.
function makeStationButton(station, isResult) {
  const image = document.createElement("img");
  image.alt = "";
  image.loading = "lazy";
  hideWhenBroken(image);
  const art = document.createElement("span");
  art.className = "art";
  art.setAttribute("aria-hidden", "true");
  art.append(image);
  setArt(art, station);

  const flag = document.createElement("img");
  flag.className = "flag";
  flag.alt = "";
  hideWhenBroken(flag);
  showImage(flag, flagUrl(station));

  const name = document.createElement("strong");
  name.className = "clip";
  name.textContent = nameOf(station);
  const place = document.createElement("small");
  place.className = "clip";
  place.append(flag, placeOf(station));
  const title = document.createElement("span");
  title.className = "station-title";
  // The same moving bars as in the player. They show only while the station plays.
  title.append(name, $("#status-line .s-playing").cloneNode(true));
  const text = document.createElement("span");
  text.append(title, place);

  const button = makeButton("station-play");
  button.append(art, text);
  button.addEventListener("click", () => {
    if (!isResult) {
      setFavoritesOpen(false);
      player.play(station);
    } else if (!isPlaying(station)) {
      playResult(station);
    }
  });
  return button;
}

// The visible play and stop button of a search result.
function makeResultButton(station) {
  const button = makeButton("round-button result-button");
  // The same play and stop icons as in the player.
  button.append(...$("[data-output=browser]").cloneNode(true).children);
  button.addEventListener("click", () => {
    if (isPlaying(station)) player.stop();
    else playResult(station);
  });
  return button;
}

function makeHeartButton(station) {
  const button = makeButton("icon-button heart-button");
  button.innerHTML = HEART;
  button.addEventListener("click", () => (isFavorite(station) ? removeFavorite(station) : addFavorite(station)));
  return button;
}

function makeButton(className) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = className;
  return button;
}

// Sets everything in a row that can change. Rebuilding the row instead would lose
// the focus and reload the picture.
function renderRowState(row) {
  const { station } = row;
  const selected = station.id === player.current?.id;
  row.classList.toggle("selected", selected);
  row.classList.toggle("playing", selected && player.phase === "playing");
  row.querySelector(".station-play").setAttribute("aria-current", String(selected));

  const saved = isFavorite(station);
  const heart = row.querySelector(".heart-button");
  heart.setAttribute("aria-pressed", String(saved));
  heart.setAttribute("aria-label", t(saved ? "remove" : "add", { name: nameOf(station) }));

  const playButton = row.querySelector(".result-button");
  if (playButton) {
    const active = isPlaying(station);
    playButton.classList.toggle("active", active);
    playButton.setAttribute("aria-label", `${t(active ? "stop" : "play")}: ${nameOf(station)}`);
  }
}

function isPlaying(station) {
  return station.id === player.current?.id && player.isActive();
}

// A search result is only tried out, unless it is saved or already chosen.
function playResult(station) {
  if (station.id === player.current?.id || isFavorite(station)) player.play(station);
  else player.playPreview(station);
}

/* ---------- Events ---------- */

// Shows the full text of a cut line.
document.addEventListener("mouseover", ({ target }) => {
  const line = target.closest(".clip");
  if (line) line.title = line.scrollWidth > line.clientWidth ? line.textContent : "";
});

hideWhenBroken($("#now-art img"));
hideWhenBroken($("#now-flag"));
favoritesToggle.addEventListener("click", () => setFavoritesOpen(favoritesPanel.hidden));
addCurrent.addEventListener("click", () => addFavorite(player.current));
for (const button of outputButtons) {
  button.addEventListener("click", () => pressOutput(button.dataset.output));
}
