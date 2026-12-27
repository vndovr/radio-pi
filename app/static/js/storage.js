// Browser storage that never throws: the page also works when storage is blocked.
// Pass sessionStorage's name to keep a value for this tab only.

export const LANGUAGE_KEY = "radio-pi-language";
export const STATION_KEY = "radio-pi-last-station";
export const OUTPUT_KEY = "radio-pi-output";
export const VOLUME_KEY = "radio-pi-volume";
export const PREVIEW_KEY = "radio-pi-preview";

export function readStorage(key, area = "localStorage") {
  try { return window[area].getItem(key); } catch { return null; }
}

export function writeStorage(key, value, area = "localStorage") {
  try { window[area].setItem(key, value); } catch { /* Nothing to do. */ }
}
