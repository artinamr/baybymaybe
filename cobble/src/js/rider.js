// The mascot. There is one of him, and he rides the playhead: where you are on the page is
// where he is on its timeline. He never moves by himself. He only looks.
import { $ } from "./loop.js";

const el = $("[data-rider]");
let timer = 0;
/** neutral, happy, focused, wow, interested or sleepy; for a while, or until told otherwise. */
export function mood(name, ms = 0) {
  if (!el) return;
  clearTimeout(timer);
  el.dataset.mood = name;
  if (ms) timer = setTimeout(() => { el.dataset.mood = "happy"; }, ms);
}
