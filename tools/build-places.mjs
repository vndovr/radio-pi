// Makes app/static/places/*.json: names of regions, and of cities that are regions, by their ISO 3166-2 code.
// The names come from Unicode CLDR. Run it with Node: node tools/build-places.mjs

import { mkdir, writeFile } from "node:fs/promises";
import { translations } from "../app/static/js/translations.js";

const CLDR = "https://raw.githubusercontent.com/unicode-org/cldr/release-49";
const TARGET = new URL("../app/static/places/", import.meta.url);

async function download(path) {
  const response = await fetch(`${CLDR}/${path}`);
  if (!response.ok) throw new Error(`${path}: ${response.status}`);
  return response.text();
}

async function readNames(language) {
  const xml = await download(`common/subdivisions/${language}.xml`);
  const names = {};
  for (const [, id, text] of xml.matchAll(/<subdivision type="([a-z]{2}[a-z0-9]{1,3})"[^>]*>([^<]+)</g)) {
    const code = `${id.slice(0, 2)}-${id.slice(2)}`.toUpperCase();
    // Small digits tell equal names apart: "Вашингтон²".
    names[code] = text.replaceAll("&amp;", "&").replace(/[¹²³⁴-⁹]/g, "").trim();
  }
  return names;
}

const save = (name, text) => writeFile(new URL(name, TARGET), text);

await mkdir(TARGET, { recursive: true });
await save("LICENSE.txt", `cities.json
Data from GeoNames (https://www.geonames.org), licensed under CC BY 4.0
(https://creativecommons.org/licenses/by/4.0/). A selection, changed by tools/build-cities.mjs.

All other files
Data from Unicode CLDR, changed by tools/build-places.mjs.

${await download("LICENSE")}`);
const english = await readNames("en");
await save("en.json", JSON.stringify(english));
for (const language of Object.keys(translations)) {
  if (language === "en") continue;
  // places.js falls back to English, so equal names are left out.
  const names = Object.entries(await readNames(language)).filter(([code, name]) => name !== english[code]);
  await save(`${language}.json`, JSON.stringify(Object.fromEntries(names)));
}
