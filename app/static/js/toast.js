// The short message at the bottom of the page.

import { $ } from "./dom.js";

const toast = $("#toast");
let timer;

export function hideToast() {
  toast.hidden = true;
}

// With an undo function, the message also gets an Undo button.
export function showToast(message, undo) {
  clearTimeout(timer);
  toast.querySelector("span").textContent = message;
  const button = toast.querySelector("button");
  button.hidden = !undo;
  button.onclick = () => {
    hideToast();
    undo();
  };
  toast.hidden = false;
  timer = setTimeout(hideToast, 6000);
}
