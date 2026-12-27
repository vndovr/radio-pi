// The search form and its results.

import { api, AppError } from "./api.js";
import { countryCode } from "./countries.js";
import { $, setText } from "./dom.js";
import { t } from "./i18n.js";
import { dropFailedPreview } from "./player.js";

const TYPING_PAUSE = 450; // Milliseconds without typing before the search starts.
const MIN_LENGTH = 2; // The server refuses shorter queries.

const input = $("#search-input");
const status = $("#search-status");

export let results = [];
export let isSearching = false; // From the first answer until the field is cleared.
let statusKey = "";
let searchToken = 0; // Changes on every search, so late answers can be ignored.
let timer;
let changed = () => {};

export function onResultsChange(listener) {
  changed = listener;
}

export function focusSearch() {
  input.focus();
}

export function renderSearchStatus() {
  status.hidden = !statusKey;
  setText(status, statusKey ? t(statusKey) : "");
}

function setStatus(key) {
  statusKey = key;
  renderSearchStatus();
}

async function search() {
  clearTimeout(timer);
  const token = ++searchToken;
  const query = input.value.trim();
  if (query.length < MIN_LENGTH) {
    results = [];
    isSearching = false;
    dropFailedPreview();
    setStatus("");
    changed();
    return;
  }
  setStatus("searching");
  try {
    const found = await api.search(query, countryCode(query));
    if (token !== searchToken) return;
    results = found;
    setStatus(found.length ? "" : "noResults");
  } catch (error) {
    if (token !== searchToken) return;
    results = [];
    setStatus(error instanceof AppError ? "directoryFailed" : "offline");
  }
  isSearching = true;
  changed();
}

input.addEventListener("input", () => {
  clearTimeout(timer);
  timer = setTimeout(search, TYPING_PAUSE);
});
$("#search-form").addEventListener("submit", (event) => {
  event.preventDefault();
  input.blur(); // Hides the phone keyboard so the results are visible.
  search();
});
