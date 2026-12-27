// Saved stations. The server keeps them; this is the page's copy.

import { api, errorText } from "./api.js";
import { t } from "./i18n.js";
import { keepPreview } from "./player.js";
import { nameOf } from "./station.js";
import { showToast } from "./toast.js";

export let favorites = [];
let changed = () => {};

export function onFavoritesChange(listener) {
  changed = listener;
}

export function isFavorite(station) {
  return favorites.some((item) => item.id === station.id);
}

export async function loadFavorites() {
  favorites = await api.listFavorites();
  changed();
}

export async function addFavorite(station) {
  try {
    await api.saveFavorite(station);
    keepPreview(station);
    await loadFavorites();
  } catch (error) {
    showToast(errorText(error));
  }
}

export async function removeFavorite(station) {
  try {
    await api.deleteFavorite(station);
    await loadFavorites();
    showToast(t("removed", { name: nameOf(station) }), () => addFavorite(station));
  } catch (error) {
    showToast(errorText(error));
  }
}
