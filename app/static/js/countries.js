// Country names: from what people type to a code, and back.

import { language } from "./i18n.js";
import { ownCountryNames } from "./places.js";
import { simplify } from "./text.js";
import { translations } from "./translations.js";

// Names people may type that the browser's own list does not have.
const COUNTRY_ALIASES = {
  usa: "US", america: "US", "америка": "US", "great britain": "GB", britain: "GB", england: "GB",
  "англия": "GB", "британия": "GB", holland: "NL", "голландия": "NL", "czech republic": "CZ",
  turkey: "TR", "белоруссия": "BY", "молдавия": "MD", "киргизия": "KG", "южная корея": "KR",
  "англія": "GB", anglia: "GB", angleterre: "GB", inghilterra: "GB", inglaterra: "GB", ingiltere: "GB",
  "grossbritannien": "GB", "grande-bretagne": "GB", "gran bretagna": "GB", "gran bretana": "GB", "gra-bretanha": "GB",
  "голландія": "NL", holandia: "NL", holanda: "NL", hollande: "NL", olanda: "NL", hollanda: "NL",
  amerika: "US", ameryka: "US", amerique: "US", eeuu: "US", eua: "US", abd: "US",
  engeland: "GB", anglie: "GB", englanti: "GB", engleska: "GB", "енглеска": "GB", "αγγλια": "GB",
  "groot-brittannie": "GB", "marea britanie": "GB", "nagy-britannia": "GB", "velka britanie": "GB", "μεγαλη βρετανια": "GB",
  hollandia: "NL", holandsko: "NL", hollanti: "NL", "холандия": "NL", "холандија": "NL", "ολλανδια": "NL",
  "сащ": "US", "сад": "US", "ηπα": "US", "αμερικη": "US",
  "russian federation": "RU", "united states of america": "US",
  "united kingdom of great britain and northern ireland": "GB", uae: "AE", "оаэ": "AE", "эмираты": "AE",
};

let codes; // Built at the first search: it takes a moment.

export function countryCode(name) {
  codes ??= buildCodes();
  return codes.get(normalize(name));
}

export function countryName(code) {
  return ownCountryNames[language]?.[code] ?? new Intl.DisplayNames([language], { type: "region", style: "short" }).of(code);
}

function normalize(name) {
  // As in "The Netherlands".
  return simplify(name).replace(/^the /, "");
}

// Maps country names in every language of the page to two-letter codes.
function buildCodes() {
  const map = new Map(Object.entries(COUNTRY_ALIASES).map(([name, code]) => [normalize(name), code]));
  const letters = [..."ABCDEFGHIJKLMNOPQRSTUVWXYZ"];
  const regions = letters.flatMap((first) => letters.map((second) => first + second))
    // Old codes, such as SU, turn into a current one and would give a wrong match.
    .filter((code) => new Intl.Locale(`und-${code}`).region === code);
  // Serbian is written in both alphabets.
  for (const locale of [...Object.keys(translations), "sr-Latn"]) {
    for (const style of ["long", "short"]) {
      const names = new Intl.DisplayNames([locale], { type: "region", style, fallback: "none" });
      for (const code of regions) {
        const name = names.of(code);
        if (name && !map.has(normalize(name))) map.set(normalize(name), code);
      }
    }
  }
  for (const names of Object.values(ownCountryNames)) {
    for (const [code, name] of Object.entries(names)) {
      if (!map.has(normalize(name))) map.set(normalize(name), code);
    }
  }
  return map;
}
