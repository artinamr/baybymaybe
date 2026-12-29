// The style card's preview: a few seconds of Sid, cut the way the card says. The card's own
// words are the example in the app (App Store, screenshot 5); the other settings are near it.
// Shared by the page (its first state) and the script (every other one).
import { at } from "./cast.mjs";

/** For each setting: what it says on the card, its value, and what it does to this page. */
export const CARD = {
  pace: [["steady pace", 3, "three seconds", []], ["quick pace", 1.5, "second and a half", ["faster"]], ["slow pace", 5, "five seconds", ["slower"]]],
  words: [["three words", 3, "", ["three-words"]], ["one word", 1, "", ["one-word"]], ["five words", 5, "", []]],
  case: [["in capitals", "upper", "", ["caps"]], ["in lowercase", "lower", "", ["lower"]], ["the way you’d write them", "none", "", []]],
  place: [["a little below the middle", 60, "", []], ["right in the middle", 50, "", []], ["near the bottom", 71, "", []]],
  air: [["leave a little room to breathe", 0.24, "", []], ["leave hardly any room", 0.03, "", ["no-pauses"]], ["leave plenty of room", 0.62, "", []]],
};
/** What the preview says: a caption about captions, so it is plain that it is a sample. */
const LINE = [["This", "is", "what", "your", "captions"], ["look", "like", "when", "Cobble"], ["cuts", "them", "your", "way."]];
/** Three moments of one of Sid's videos (cells of upright.webp), one after the other. */
const SHOTS = [3, 4, 5];
export const LONGEST = 7.2;

/** @param {{pace:number, words:number, air:number}} o */
export function plan({ pace, words, air }) {
  const caps = [];
  let t = air;
  for (const part of LINE) {
    for (let i = 0; i < part.length; i += words) {
      const group = part.slice(i, i + words), d = group.reduce((s, w) => s + 0.19 + 0.04 * w.length, 0);
      caps.push({ t, d, text: group.join(" ") });
      t += d;
    }
    t += air;
  }
  const total = t, clips = [];
  for (let a = 0, i = 0; a < total - 0.35; a += pace, i++) clips.push({ t: a, d: Math.min(pace, total - a), raw: SHOTS[i % SHOTS.length] });
  if (clips.length) clips.at(-1).d = total - clips.at(-1).t;
  return { caps, clips, total };
}
const pc = (n) => `${((n / LONGEST) * 100).toFixed(2)}%`;
export const cellAt = (i) => at("upright", i);
/** Its timeline, as in the app: clips on one row, captions under them. */
const thumbs = (raw) => `<i class="s-upright" style="background-position:${cellAt(raw)}"></i>`.repeat(8);
export const strip = (p) =>
  p.clips.map((c) => `<b style="left:${pc(c.t)};width:${pc(c.d)}">${thumbs(c.raw)}</b>`).join("") +
  p.caps.map((c) => `<s style="left:${pc(c.t)};width:${pc(c.d)}"></s>`).join("");
