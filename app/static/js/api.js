// Requests to the Radio Pi server.

import { t } from "./i18n.js";

// Error codes of the server (app/errors.py) and the words for them.
const SERVER_ERRORS = {
  device_off: "deviceOff",
  mpv_missing: "mpvMissing",
  invalid_stream: "invalidStream",
  directory_failed: "directoryFailed",
};

// An error with a translated explanation. Any other error means a lost connection.
export class AppError extends Error {
  constructor(key, values) {
    super(key);
    this.key = key;
    this.values = values;
  }
}

export function errorText(error) {
  return error instanceof AppError ? t(error.key, error.values) : t("offline");
}

async function request(path, method = "GET", body) {
  const response = await fetch(path, {
    method,
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body && JSON.stringify(body),
  });
  if (!response.ok) {
    const { detail } = await response.json().catch(() => ({}));
    throw new AppError(SERVER_ERRORS[detail] ?? "requestFailed", { status: response.status });
  }
  return response.status === 204 ? null : response.json();
}

export const api = {
  search: (query, countryCode) => {
    const params = new URLSearchParams({ q: query });
    if (countryCode) params.set("country_code", countryCode);
    return request(`/api/search?${params}`);
  },
  listFavorites: () => request("/api/stations"),
  saveFavorite: (station) => request("/api/stations", "POST", station),
  deleteFavorite: (station) => request(`/api/stations/${encodeURIComponent(station.id)}`, "DELETE"),
  piStatus: () => request("/api/player/pi"),
  piStart: (station) => request("/api/player/pi/start", "POST", station),
  piVolume: (volume) => request("/api/player/pi/volume", "POST", { volume }),
  piStop: () => request("/api/player/pi/stop", "POST"),
};
