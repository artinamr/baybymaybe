// How the page comes back up into the film from below it.
import { film, native, page, place, run, start, timeline, wheel, window } from "file:///C:/Nerodyn/wt/story/tools/qa/film-page.mjs";
const c = start({ P: 29.6 });
native(33 * 900);
run(c, 1);
const f = (x) => x.toFixed(3);
let t = 0;
const see = (m) => console.log(m, `${t.toFixed(1)} s: page ${f(place())} P ${f(c.P)} Ps ${f(c.Ps)} v ${f(c.sp.v)} dir ${c.dir} gliding ${c.gliding} goal ${c.goal} vel ${c.lenis.velocity?.toFixed(2)} ${c.lenis.isScrolling}`);
for (let i = 0; i < 40; i++) { wheel(-120); run(c, 0.08); t += 0.08; if (i % 4 === 3) see("wheel"); }
for (let i = 0; i < 24; i++) { run(c, 0.25); t += 0.25; see("after"); }
console.log("ceiling there", f(timeline.capAt(29.5)), f(timeline.capAt(28.5)));
void film, page, window;
