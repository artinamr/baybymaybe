// The wall round the phone: twenty stones, laid by numbers alone, so it can be checked without
// a browser. No two of them touch, none lies over the phone or the headline, and all of them
// are worth looking at.
import test from "node:test";
import assert from "node:assert/strict";
import { WALL } from "../src/content/cast.mjs";

// around.js shares its small sums with the page (src/js/loop.js), which listens to the window.
const quiet = { matches: false, addEventListener() {} };
Object.assign(globalThis, { matchMedia: () => quiet, addEventListener() {}, scrollY: 0 });
const { around } = await import("../src/js/around.js");

/** The stage as the styles lay it out (src/css/home.css) in a window of this size. */
function stage(w, h) {
  const big = w >= 900, bar = big ? 64 : 60, dock = big ? 76 : 70, space = h - bar - dock, edge = Math.max(Math.min(72, Math.max(20, w * 0.05)), w / 2 - 720);
  if (big) {
    const pw = Math.min(w * 0.24, (space * 0.9 - 16) * 0.4617 + 16), ph = (pw - 16) * 2.166 + 16;
    return { w, h, bar, foot: h - dock, big, ax: w * 0.75, ay: bar + space / 2, pw, ph, text: Math.min(w / 2 - 12, edge + 3.98 * Math.min(w * 0.099, h * 0.174, 168)) };
  }
  const pw = Math.min(w * 0.62, 300), ph = (pw - 16) * 2.166 + 16, top = 448;
  return { w, h: top + ph + 40, bar, foot: h - dock, big, ax: w / 2, ay: top + ph / 2, pw, ph, text: w };
}
const inside = (s, x, y) => {
  const dx = x - s.x, dy = y - s.y, n = s.radii.length, at = ((Math.atan2(dy, dx) / (Math.PI * 2)) * n + n) % n, i = Math.floor(at), t = at - i;
  return Math.hypot(dx, dy) < s.radii[i % n] * (1 - t) + s.radii[(i + 1) % n] * t;
};
const edge = (s, more = 0) => Array.from(s.radii, (r, k) => { const a = (k / s.radii.length) * Math.PI * 2; return [s.x + Math.cos(a) * (r + more), s.y + Math.sin(a) * (r + more)]; });

for (const [w, h] of [[1440, 900], [1536, 730], [1280, 720], [1366, 650], [1920, 1080], [2560, 1300], [1024, 768], [900, 700], [390, 844], [360, 640], [430, 932], [768, 1024]]) {
  test(`${w} by ${h}`, () => {
    const g = stage(w, h), { stones, pictures, box, joint } = around(g);
    assert.equal(stones.length, 20);
    assert.equal(new Set(pictures).size, WALL.length, "every video is up there once");
    stones.forEach((s, i) => {
      for (const [x, y] of edge(s)) {
        assert.ok(x > box[0] - 1 && x < box[2] + 1 && y > box[1] - 1 && y < box[3] + 1, `stone ${i} leaves the wall`);
        assert.ok(!(Math.abs(x - g.ax) < g.pw / 2 && Math.abs(y - g.ay) < g.ph / 2), `stone ${i} is over the phone`);
        if (g.big) assert.ok(x > g.text + 10, `stone ${i} is ${Math.round(g.text - x)} px into the headline`);
      }
      stones.forEach((o, j) => { if (i !== j) assert.ok(!edge(s, joint * 0.55).some(([x, y]) => inside(o, x, y)), `stones ${i} and ${j} touch`); });
      const across = Math.min(s.x + s.right, w) - Math.max(s.x + s.left, 0), down = Math.min(s.y + s.down, g.foot) - Math.max(s.y + s.up, g.bar);
      if (across > s.w * 0.6 && down > s.h * 0.6) assert.ok(s.w / s.h < 2.6 && s.h / s.w < 2.1, `stone ${i} is a sliver: ${Math.round(s.w)} by ${Math.round(s.h)}`);
    });
    const again = around(g);
    assert.deepEqual(again.stones.map((s) => [s.x, s.y]), stones.map((s) => [s.x, s.y]), "the same window gets the same wall");
  });
}
