// The finished reel. In the film it plays by itself when the line opens. In the plain version
// of the page it waits for its button. Tap it and it stops; leave it and it stops.
import { STOP } from "../content/reel.mjs";
import { $, wake } from "./loop.js";
import { quiet } from "./device.js";
import { mood } from "./rider.js";

const gate = $(".gate"), video = $(".reel-v"), button = $("[data-again]"), says = $("span", button);
const SAYS = { play: "Play the reel", pause: "Pause", again: "Watch it again" };
let on = false;      // it has been started
let held = false;    // you stopped it, or the browser wouldn't start it by itself
let plain = true;    // no film on this page to start it

const over = () => video.currentTime >= STOP - 0.05;
function show() {
  const is = !video.paused ? "pause" : on && over() ? "again" : "play";
  if (button.dataset.is !== is) { button.dataset.is = is; says.textContent = SAYS[is]; }
  button.hidden = !plain && !on && !held;
}
function begin() {
  on = true; held = false;
  quiet();
  if (over()) video.currentTime = 0;
  video.play().then(wake).catch((e) => { if (e.name !== "AbortError") { on = false; held = true; } }).finally(show);
  show();
}

/** How much of it has been played, in seconds, and whether it is playing. */
export const played = () => (on ? Math.min(video.currentTime, STOP) : 0);
export const playing = () => on && !video.paused;
/** The film has got to it. */
export const arrive = () => { if (!held && video.paused && !(on && over())) begin(); };
/** The film has left it: it stops, and with `reset` it starts again next time. */
export const leave = (reset) => {
  if (!video.paused) video.pause();
  if (reset && (on || held)) { on = held = false; video.currentTime = 0; show(); }
};
export const plainReel = (yes) => { plain = yes; if (yes && !video.paused) { held = true; video.pause(); } show(); };

export function startReel() {
  video.controls = false;
  gate.addEventListener("click", () => { if (video.paused) begin(); else { held = true; video.pause(); } });
  video.addEventListener("timeupdate", () => { if (!video.paused && video.currentTime >= STOP) { video.pause(); mood("wow", 1500); } });
  video.addEventListener("playing", () => { show(); wake(); });
  video.addEventListener("pause", show);
  new IntersectionObserver(([e]) => { if (plain && !e.isIntersecting) leave(false); }).observe(gate);
  show();
}
