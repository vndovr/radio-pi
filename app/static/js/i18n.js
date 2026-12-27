// The current language and the lookup of its words.

import { LANGUAGE_KEY, readStorage, writeStorage } from "./storage.js";
import { translations } from "./translations.js";

const stored = readStorage(LANGUAGE_KEY);
export let language = Object.hasOwn(translations, stored) ? stored : "en";

export function setLanguage(value) {
  language = value;
  writeStorage(LANGUAGE_KEY, value);
}

export function t(key, values = {}) {
  return translations[language][key].replace(/\{(\w+)\}/g, (_, name) => values[name] ?? "");
}
