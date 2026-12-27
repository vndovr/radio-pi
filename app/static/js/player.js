// Playback: what plays, where, and how it changes. Drawing is in view.js.
//
// Sound comes out in one place at a time: from this browser ("browser") or from
// the device that runs Radio Pi ("pi"). Any open page can control the device,
// so pollPi() regularly takes over what the device really does.

import { $ } from "./dom.js";
import { api, AppError, errorText } from "./api.js";
import { OUTPUT_KEY, PREVIEW_KEY, readStorage, STATION_KEY, writeStorage } from "./storage.js";
import { showToast } from "./toast.js";
import { followPiVolume } from "./volume.js";

const audio = $("#audio");

// Other modules read these values and change them only through the functions below.
export let current = loadStation();
export let output = readStorage(OUTPUT_KEY) === "pi" ? "pi" : "browser";
export let phase = "idle"; // idle | loading | playing | error
export let errorKey = ""; // The translation key of the reason when phase is "error".
export let piAvailable = false;
export let offline = false;

// While trying a search result: { back }, the station that returns afterwards.
let preview = null;
let piInUse = false; // This page shows or started playback on the device.
let playToken = 0; // Changes on every play or stop, so late answers can be ignored.
let piQueue = Promise.resolve();
let changed = () => {};

export function onPlayerChange(listener) {
  changed = listener;
}

export function isActive() {
  return phase === "playing" || phase === "loading";
}

/* ---------- Memory between visits ---------- */

function loadStation() {
  try {
    const station = JSON.parse(readStorage(STATION_KEY))?.station;
    return station?.id && station.stream_url ? station : null;
  } catch {
    return null;
  }
}

function rememberStation() {
  if (!preview) writeStorage(STATION_KEY, JSON.stringify({ station: current }));
}

function rememberOutput() {
  writeStorage(OUTPUT_KEY, output);
}

// Kept for this tab only, so a reload still knows that the device plays a preview.
function setPreview(value) {
  preview = value;
  writeStorage(PREVIEW_KEY, value ? current.id : "", "sessionStorage");
}

function isStoredPreview(station) {
  return readStorage(PREVIEW_KEY, "sessionStorage") === station.id;
}

/* ---------- Actions ---------- */

// Moving the same station to the other output keeps its preview.
export async function play(station, target = output, back = station.id === current?.id ? preview?.back : null) {
  if (target === "pi" && !piAvailable) target = "browser";
  const token = ++playToken;
  const previous = { current, output, phase, preview };
  current = station;
  setPreview(back ? { back } : null);
  output = target;
  phase = "loading";
  changed();

  // The old output is silenced only after the new one plays, so a failure can go back.
  try {
    if (target === "pi") {
      piInUse = true;
      await sendToPi(() => api.piStart(station));
      if (token !== playToken) return;
      releaseAudio();
    } else {
      audio.src = station.stream_url;
      await audio.play();
      if (token !== playToken) return;
      stopPi();
    }
    phase = "playing";
    rememberStation();
    rememberOutput();
  } catch (error) {
    if (token !== playToken) return;
    const reason = target === "browser" ? new AppError("browserFailed") : error;
    if (previous.phase === "playing" && previous.output !== target) {
      // The other output is still playing, so go back to it.
      ({ current, output, phase } = previous);
      setPreview(previous.preview);
      if (target === "pi") piInUse = false;
      showToast(errorText(reason));
    } else {
      phase = "error";
      errorKey = reason instanceof AppError && reason.key !== "requestFailed" ? reason.key : "offline";
      if (target === "browser") releaseAudio();
    }
  }
  changed();
}

// Plays a station without choosing it: the current one returns after a stop.
export function playPreview(station) {
  play(station, output, preview ? preview.back : current);
}

export function stop() {
  playToken += 1;
  phase = "idle";
  restoreStation();
  releaseAudio();
  stopPi();
  changed();
}

// Clearing the search leaves a playing preview alone. One that failed gives way.
export function dropFailedPreview() {
  if (!preview || isActive()) return;
  phase = "idle";
  restoreStation();
  changed();
}

// Saving a station while trying it makes it the current one.
export function keepPreview(station) {
  if (!preview || station.id !== current.id) return;
  setPreview(null);
  rememberStation();
  rememberOutput();
}

// The favorites may know more about the remembered station, such as its region.
export function updateCurrent(stations) {
  const known = stations.find((station) => station.id === current?.id);
  if (!known) return;
  current = known;
  rememberStation();
  changed();
}

// Remembers where to play when there is no station yet.
export function chooseOutput(target) {
  output = target;
  rememberOutput();
  changed();
}

function restoreStation() {
  if (!preview) return;
  current = preview.back;
  setPreview(null);
}

/* ---------- The browser output ---------- */

function releaseAudio() {
  audio.pause();
  audio.removeAttribute("src");
  audio.load();
}

audio.addEventListener("error", () => {
  if (output !== "browser" || phase !== "playing" || !audio.hasAttribute("src")) return;
  phase = "error";
  errorKey = "browserFailed";
  releaseAudio();
  changed();
});
// Headphones, media keys and phone calls can pause the stream from outside the page.
for (const event of ["pause", "ended"]) {
  audio.addEventListener(event, () => {
    if (output === "browser" && phase === "playing" && audio.paused) stop();
  });
}

if ("mediaSession" in navigator) {
  navigator.mediaSession.setActionHandler("play", () => { if (current) play(current); });
  navigator.mediaSession.setActionHandler("pause", stop);
  navigator.mediaSession.setActionHandler("stop", stop);
}

/* ---------- The device output ---------- */

// Commands for the device run one after another, so the last one wins.
function sendToPi(command) {
  const request = piQueue.then(command);
  piQueue = request.catch(() => {});
  return request;
}

function stopPi() {
  if (!piInUse) return;
  piInUse = false;
  sendToPi(api.piStop).catch((error) => showToast(errorText(error)));
}

export async function pollPi() {
  const token = playToken;
  const updateVolume = followPiVolume();
  let status;
  try {
    // Wait for commands already sent, so the answer is not older than them.
    await piQueue;
    status = await api.piStatus();
    offline = false;
  } catch {
    offline = true;
    changed();
    return;
  }
  updateVolume(status.volume);
  // Something was pressed meanwhile, so this answer may be out of date.
  if (token !== playToken || phase === "loading") return;

  piAvailable = status.available;
  const playingHere = phase === "playing" && output === "browser";
  if (!playingHere && status.playing) {
    followPi(status.station);
  } else if (!playingHere && output === "pi" && phase === "playing") {
    // The device stopped: the stream broke, or another page stopped it.
    piInUse = false;
    phase = status.failed ? "error" : "idle";
    errorKey = "deviceFailed";
    if (phase === "idle") restoreStation();
  }
  if (!piAvailable && output === "pi") output = "browser";
  changed();
}

// Shows what the device plays, also when another page started it.
function followPi(station) {
  if (station.id !== current?.id) {
    const back = isStoredPreview(station) ? current : null;
    current = station;
    setPreview(back ? { back } : null);
    rememberStation();
  } else {
    current = station;
  }
  output = "pi";
  phase = "playing";
  piInUse = true;
}
