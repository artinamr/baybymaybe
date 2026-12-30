import { make, run, wheel, native, touch, window, page, f, film } from "./sim.mjs";
const size = (w, h) => { window.innerWidth = w; window.innerHeight = h; window.scrollY = Math.min(window.scrollY, page.height() - h); window.dispatchEvent(new Event("resize")); };
const at = (c) => `P ${f(c.P)} Ps ${f(c.Ps)}`;
// B: the window's height changes while the film stands at a rest.
for (const [name, a, b, P] of [
  ["a window made lower (900 to 720)", [1440, 900], [1440, 720], 20.27],
  ["maximised (720 to 1000)", [1200, 720], [1920, 1000], 20.27],
  ["zoomed in to 125%", [1536, 730], [1229, 584], 14.88],
  ["a phone turned on its side", [390, 740], [844, 340], 9.2],
  ["...and upright again", [844, 340], [390, 740], 9.2],
]) {
  const c = make({ w: a[0], h: a[1], alone: false });
  c.jump(P);
  run(c, 2);
  const was = at(c);
  size(...b);
  run(c, 0.05);
  const soon = at(c);
  run(c, 8);
  console.log(`${name}: ${was}; two frames on ${soon}; 8 s on ${at(c)}`);
}
// C: a phone's toolbar goes, and comes, while the finger scrolls.
for (const P of [2.06, 9.2, 20.27, 26.68]) {
  const c = make({ w: 390, h: 664, alone: false });
  c.jump(P);
  run(c, 2);
  const was = at(c);
  size(390, 744);
  run(c, 6);
  const gone = at(c);
  size(390, 664);
  run(c, 0.05);
  const back = at(c);
  run(c, 6);
  console.log(`toolbar hides at ${was}: film goes to ${gone}; shows again: ${back}, then ${at(c)}   (film.vh ${film.vh})`);
}
