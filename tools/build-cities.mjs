// Makes app/static/places/cities.json: large cities in all languages of the page.
//
// The names come from GeoNames, and the choice of cities from the station directory.
// 1. Unpack cities15000.zip and alternateNamesV2.zip from download.geonames.org/export/dump/
// 2. Save https://all.api.radio-browser.info/json/stations?hidebroken=true as stations.json
// 3. Run: node tools/build-cities.mjs cities15000.txt alternateNamesV2.txt stations.json

import { createReadStream } from "node:fs";
import { readFile, writeFile } from "node:fs/promises";
import { createInterface } from "node:readline";
import { translations } from "../app/static/js/translations.js";

const [citiesFile, namesFile, stationsFile] = process.argv.slice(2);
const TARGET = new URL("../app/static/places/cities.json", import.meta.url);
const LANGUAGES = Object.keys(translations);

// Where the languages of the page are spoken.
const HOME_COUNTRIES = new Set(("GB US IE CA AU NZ CZ DK DE AT CH ES MX AR CO CL PE VE EC UY FR BE LU IT HU NL PL PT BR "
  + "RO MD FI SE TR CY GR BG RU BY KZ KG RS BA ME UA").split(" "));
const MIN_STATIONS = 5; // A city with this many stations is taken,
const MIN_POPULATION = 50_000; // unless it is small: towns called "University" would match too much;
const HOME_POPULATION = 200_000; // so is one this large in a home country,
const WORLD_POPULATION = 1_500_000; // or this large anywhere, and so is every capital.
const MAX_TERMS = 3; // Spellings to look for in the directory, for each city.

const WORD = /[\p{L}\p{N}\p{M}]+/gu;
const simplify = (text) => (text.normalize("NFC").toLowerCase().match(WORD) ?? []).join(" ");

async function* readRows(file) {
  for await (const line of createInterface({ input: createReadStream(file) })) yield line.split("\t");
}

async function readCities() {
  const cities = new Map();
  for await (const row of readRows(citiesFile)) {
    const [id, name, asciiName, , , , , kind, country] = row;
    if (kind === "PPLX") continue; // A district of a city.
    cities.set(id, {
      name, asciiName, country, isCapital: kind === "PPLC", population: Number(row[14]),
      names: {}, spellings: new Set([name, asciiName]),
    });
  }
  for await (const [, id, language, name, isPreferred, isShort, isColloquial, isHistoric] of readRows(namesFile)) {
    const city = cities.get(id);
    // Longer codes, such as "link" and "iata", are not languages.
    if (!city || isHistoric || !/^[a-z]{2,3}$/.test(language)) continue;
    // Short names, such as "York", would match too much.
    if (!isShort && !isColloquial) city.spellings.add(name);
    if (!LANGUAGES.includes(language)) continue;
    const rank = (isPreferred ? 4 : 0) - (isShort ? 2 : 0) - (isColloquial ? 8 : 0)
      + (name === city.name || name === city.asciiName ? 1 : 0)
      // The page writes Serbian in Cyrillic.
      - (language === "sr" && !/\p{Script=Cyrillic}/u.test(name) ? 16 : 0);
    (city.names[language] ??= []).push({ name, rank });
  }
  return [...cities.values()];
}

// Finds which stations mention each city, by every spelling.
async function countStations(cities) {
  const byWords = new Map(); // "PL warszawa" → the largest city with this name.
  const spellings = new Map(); // One for texts that differ only in capital letters.
  for (const city of cities.toSorted((a, b) => b.population - a.population)) {
    city.found = new Map();
    if (city.population < MIN_POPULATION && !city.isCapital) continue;
    for (const spelling of city.spellings) {
      const words = simplify(spelling);
      if (words.length < 3) continue;
      const key = `${city.country} ${words}`;
      if (!byWords.has(key)) byWords.set(key, city);
    }
  }
  const stations = JSON.parse(await readFile(stationsFile, "utf8"));
  stations.forEach((station, index) => {
    // The directory compares letter by letter, so the spelling is taken as it is there.
    const count = (text) => {
      const found = byWords.get(`${station.countrycode} ${simplify(text)}`)?.found;
      if (!found) return false;
      const key = text.toLowerCase();
      if (!spellings.has(key)) spellings.set(key, text);
      const spelling = spellings.get(key);
      if (!found.has(spelling)) found.set(spelling, new Set());
      found.get(spelling).add(index);
      return true;
    };
    count(station.state ?? "");
    // The longest name wins, so "New York" is not York.
    const name = (station.name ?? "").normalize("NFC");
    const words = [...name.matchAll(WORD)];
    for (let start = 0; start < words.length; start += 1) {
      for (let end = Math.min(start + 4, words.length) - 1; end >= start; end -= 1) {
        if (count(name.slice(words[start].index, words[end].index + words[end][0].length))) {
          start = end;
          break;
        }
      }
    }
  });
  for (const city of cities) city.stations = new Set([...city.found.values()].flatMap((found) => [...found])).size;
}

// The few spellings that together find the most stations.
function chooseTerms(city, english) {
  const terms = [];
  const seen = new Set();
  const left = new Map(city.found);
  while (terms.length < MAX_TERMS - 1 && left.size) {
    const gain = ([, found]) => [...found].filter((index) => !seen.has(index)).length;
    const best = [...left].sort((a, b) => gain(b) - gain(a))[0];
    if (!gain(best)) break;
    terms.push(best[0]);
    best[1].forEach((index) => seen.add(index));
    left.delete(best[0]);
  }
  terms.push(english);
  // The directory ignores capital letters and looks for parts of words, so "Milan" also finds "Milano".
  const lower = terms.map((term) => term.toLowerCase());
  return terms.filter((term, index) => !lower.some((other, otherIndex) => (
    otherIndex !== index && lower[index].includes(other) && (other !== lower[index] || otherIndex < index)
  )));
}

function describe(city) {
  const pick = (language) => city.names[language]?.toSorted((a, b) => b.rank - a.rank)[0].name;
  const english = pick("en") ?? city.name;
  const names = { en: english };
  for (const language of LANGUAGES) {
    const name = pick(language);
    if (name && name !== english) names[language] = name; // places.js falls back to English.
  }
  const terms = chooseTerms(city, english);
  const known = new Set([...Object.values(names), ...terms].map(simplify));
  const others = [];
  for (const { name } of Object.values(city.names).flat()) {
    if (known.has(simplify(name))) continue;
    known.add(simplify(name));
    others.push(name);
  }
  return { country: city.country, terms, names, ...(others.length && { others }) };
}

const cities = await readCities();
await countStations(cities);
const chosen = cities
  .filter((city) => city.stations >= MIN_STATIONS || city.isCapital || city.population >= WORLD_POPULATION
    || (HOME_COUNTRIES.has(city.country) && city.population >= HOME_POPULATION))
  // The first city with a name wins in a search.
  .sort((a, b) => b.stations - a.stations || b.population - a.population);
await writeFile(TARGET, `[\n${chosen.map((city) => JSON.stringify(describe(city))).join(",\n")}\n]\n`);
console.log(`${chosen.length} cities`);
