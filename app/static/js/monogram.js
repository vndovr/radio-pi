// The letters and the tone of the square shown for a station without a picture.

// Words that say nothing about a station. They count only when nothing else is left.
const COMMON_WORDS = new Set([
  "radio", "radyo", "радио", "радіо", "радијо", "ραδιο", "ραδιοφωνο", "webradio", "station", "the",
  "fm", "am", "dab", "hd", "hq", "online", "stream", "фм", "онлайн", "www", "com",
  "mp3", "aac", "kbps", "kbit", "mhz", "khz", "мгц",
]);
const FREQUENCY = /\d+[.,]\d+/g;
const TONES = 6; // As many as in app.css.

// One or two letters: "AB" for "Antenne Bayern", "U" for "Radio Unistar", "B2" for "BBC Radio 2".
// Returns an empty string when the name has no letters or digits.
export function monogramOf(name) {
  const words = wordsOf(name.replace(FREQUENCY, " "));
  const telling = words.filter((word) => !COMMON_WORDS.has(simplify(word)));
  return lettersOf(telling) || numberOf(telling) || numberOf(wordsOf(name)) || lettersOf(words);
}

// The same station always gets the same tone.
export function toneOf(station) {
  let hash = 0;
  for (const letter of station.id) hash = (hash * 31 + letter.codePointAt(0)) >>> 0;
  return hash % TONES;
}

// Also splits joined words, such as "RadioZET", "bigFM" and "SWR3", but keeps "80s" whole.
function wordsOf(name) {
  // NFKC turns decorative letters into plain ones.
  const split = name.normalize("NFKC").replace(/(\p{Ll})(\p{Lu})/gu, "$1 $2");
  return split.match(/\p{L}[\p{L}\p{M}]*|\p{N}+(?:s(?!\p{L}))?/gu) ?? [];
}

function simplify(word) {
  return word.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
}

// A single digit counts as a word, because it tells "Radio 1" from "Radio 2".
// Longer numbers are mostly frequencies and years.
function lettersOf(words) {
  let useful = words.filter((word) => !/^\p{N}{2}/u.test(word));
  if (!useful.some((word) => /^\p{L}/u.test(word))) return "";
  // Leaves out small words, as in "Voice of Peace".
  const capitalized = useful.filter((word) => !/^\p{Ll}/u.test(word));
  if (capitalized.some((word) => /^\p{L}/u.test(word))) useful = capitalized;

  const letters = useful.slice(0, 2).map(firstLetter);
  // Two letters look right only in scripts with capitals. Arabic ones would even join.
  return letters.every((letter) => /[\p{Lu}\p{N}]/u.test(letter)) ? letters.join("") : letters[0];
}

function firstLetter(word) {
  const letter = String.fromCodePoint(word.codePointAt(0));
  // Georgian has capitals in Unicode, but few fonts do.
  return /\p{Script=Georgian}/u.test(letter) ? letter : String.fromCodePoint(letter.toUpperCase().codePointAt(0));
}

// "Radio 357" is known by its number.
function numberOf(words) {
  return words.find((word) => /^\p{N}/u.test(word))?.match(/^\p{N}{1,3}/u)[0] ?? "";
}
