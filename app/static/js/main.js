// Starts the page and connects its parts: a change in the data redraws the view.

import { errorText } from "./api.js";
import { favorites, loadFavorites, onFavoritesChange } from "./favorites.js";
import { language, t } from "./i18n.js";
import { onLanguageChange, renderLanguageMenu } from "./language-menu.js";
import { loadPlaceNames, loadPlaces } from "./places.js";
import { current, onPlayerChange, pollPi, updateCurrent } from "./player.js";
import { onResultsChange, renderSearchStatus } from "./search.js";
import { hideToast, showToast } from "./toast.js";
import { renderFavorites, renderPlayer, renderResults, setFavoritesOpen, showResults } from "./view.js";

const POLL_INTERVAL = 5000;

// Fills in the texts marked in index.html and redraws everything else.
function renderAll() {
  document.documentElement.lang = language;
  for (const element of document.querySelectorAll("[data-i18n]")) {
    element.textContent = t(element.dataset.i18n);
  }
  for (const element of document.querySelectorAll("[data-i18n-label]")) {
    element.setAttribute("aria-label", t(element.dataset.i18nLabel));
  }
  for (const element of document.querySelectorAll("[data-i18n-placeholder]")) {
    element.placeholder = t(element.dataset.i18nPlaceholder);
  }
  hideToast(); // Its message is in the old language.
  renderLanguageMenu();
  renderSearchStatus();
  renderFavorites();
  renderResults();
}

onPlayerChange(renderPlayer);
onFavoritesChange(renderFavorites);
onResultsChange(showResults);
onLanguageChange(() => loadPlaceNames().catch(console.warn).finally(renderAll));
await loadPlaces().catch(console.warn); // Without them, places keep the names from the directory.
renderAll();

loadFavorites()
  // Someone without a station yet starts from the favorites.
  .then(() => {
    updateCurrent(favorites);
    if (!current && favorites.length) setFavoritesOpen(true);
  })
  .catch((error) => showToast(errorText(error)));

// The device can also be controlled from other pages, so ask it regularly.
pollPi();
setInterval(pollPi, POLL_INTERVAL);
document.addEventListener("visibilitychange", () => {
  if (!document.hidden) pollPi();
});
