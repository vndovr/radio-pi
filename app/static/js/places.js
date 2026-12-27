// Names of regions and cities in the language of the page.
//
// The directory gives most places an ISO 3166-2 code: "Gorod Minsk" is BY-HM. The names
// for the codes come from Unicode CLDR and are made by tools/build-places.mjs. Large cities
// come from GeoNames and are made by tools/build-cities.mjs; the server searches by them too.
// Names in overrides.json win over all others.

import { language } from "./i18n.js";
import { simplify } from "./text.js";

export let ownCountryNames = {};
let ownPlaceNames = {};
let cities = [];
let citiesByName; // Built at the first use: it takes a moment.
let names = {};
let englishNames = {};

// Call this once, before the first drawing.
export async function loadPlaces() {
  const [overrides, allCities, english] = await Promise.all(["overrides", "cities", "en"].map(read));
  ownCountryNames = overrides.countries;
  ownPlaceNames = overrides.places;
  cities = [...overrides.cities, ...allCities];
  englishNames = english;
  await loadPlaceNames();
}

// Call this before drawing in a new language.
export async function loadPlaceNames() {
  const wanted = language;
  const loaded = await read(wanted);
  if (wanted === language) names = loaded; // It may have changed again meanwhile.
}

// A place that nobody knows keeps the text from the directory.
export function placeName(region, state, countryCode) {
  return ownPlaceNames[language]?.[region] ?? names[region] ?? englishNames[region]
    ?? cityName(state, countryCode) ?? state;
}

function cityName(name, countryCode) {
  if (!name) return undefined;
  citiesByName ??= buildIndex();
  const city = citiesByName.get(simplify(name))?.find(({ country }) => country === countryCode);
  return city && (city.names[language] ?? city.names.en);
}

function buildIndex() {
  const index = new Map();
  for (const city of cities) {
    const spellings = [...city.terms, ...Object.values(city.names), ...city.others ?? []];
    for (const spelling of new Set(spellings.map(simplify))) {
      if (!index.has(spelling)) index.set(spelling, []);
      index.get(spelling).push(city);
    }
  }
  return index;
}

async function read(file) {
  const response = await fetch(`/static/places/${file}.json`);
  if (!response.ok) throw new Error(`${file}.json: ${response.status}`);
  return response.json();
}
