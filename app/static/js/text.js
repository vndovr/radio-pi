// Text as people type it.

// Makes different spellings of a name equal: "España" and "espana", "Нью-Йорк" and "нью йорк".
export function simplify(text) {
  return text.toLowerCase().normalize("NFD").replace(/\p{M}/gu, "")
    .replaceAll("ß", "ss").replaceAll("ł", "l").replaceAll("ı", "i").replaceAll("ø", "o")
    .replace(/[^\p{L}\p{N}]+/gu, " ").trim();
}
