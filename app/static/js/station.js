// What the page shows about a station.

import { countryCode, countryName } from "./countries.js";
import { t } from "./i18n.js";
import { placeName } from "./places.js";

// Stations saved by older versions carry this text instead of an empty name.
const OLD_UNNAMED = "Без названия";

export function nameOf(station) {
  return ownNameOf(station) || t("unnamed");
}

// Empty when the directory has no name.
export function ownNameOf(station) {
  return station.name === OLD_UNNAMED ? "" : (station.name || "").trim();
}

export function iconUrl(station) {
  return `/api/icons/${encodeURIComponent(station.id)}`;
}

// Returns undefined when the country is unknown.
export function flagUrl(station) {
  const code = codeOf(station);
  return code && `/static/flags/${code}.svg`;
}

export function placeOf(station) {
  const code = codeOf(station);
  const country = code ? countryName(code) : station.country;
  const place = placeName(station.region, station.state, code);
  return [place !== country && place, country].filter(Boolean).join(", ");
}

// Stations saved by older versions may have only the name of the country.
function codeOf(station) {
  return station.country_code || countryCode(station.country || "");
}

// The directory fills in genres and stream quality unevenly, so show only what exists.
export function genresOf(station) {
  return (station.tags || "").split(",").map((tag) => tag.trim())
    .filter((tag) => tag && tag.length <= 20).slice(0, 3).join(" • ");
}

export function qualityOf(station) {
  const codec = station.codec && station.codec !== "UNKNOWN" ? station.codec : "";
  return [codec, station.bitrate ? `${station.bitrate}\u00a0kbps` : ""].filter(Boolean).join(" • ");
}
