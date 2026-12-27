export const $ = (selector) => document.querySelector(selector);

// Changes the text only when needed, so screen readers do not repeat a status.
export function setText(element, text) {
  if (element.textContent !== text) element.textContent = text;
}
