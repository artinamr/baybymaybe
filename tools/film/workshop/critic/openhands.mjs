import { film, frame, start, time, timeline, wheel } from "file:///C:/Nerodyn/wt/story/tools/qa/film-page.mjs";
const { LET_GO } = timeline;
for (const fps of [60]) for (let to = +(process.argv[2] ?? 15.364); to < +(process.argv[3] ?? 15.4); to += +(process.argv[4] ?? 0.003)) {
  const c = start({ P: 14.88, alone: true });
  for (let left = (to - 14.88) * film.vh; left > 0; left -= 40) wheel(Math.min(40, left)), frame(c, 1000 / fps);
  const t0 = time.now; const aims = (c.lenis.targetScroll) / film.vh;
  let there = 0, was = 0, log = [];
  while (!film.playing && time.now - t0 < 20000) {
    was = c.Ps;
    frame(c, 1000 / fps);
    if (Math.abs(c.Ps - LET_GO) > 0.003) there = time.now;
  }
  const at = c.Ps;
  let back = 0, last = c.Ps;
  for (let i = 0; i < 120; i++) { frame(c, 1000 / fps); back = Math.min(back, c.Ps - last); last = c.Ps; }
  console.log(fps, to.toFixed(3), "aimed at", aims.toFixed(4), "goes after", ((time.now - t0) / 1000 - 120 / fps).toFixed(2), "stood", ((time.now - 120000 / fps - there) / 1000).toFixed(2), "from", was.toFixed(4), at.toFixed(4), "back", back.toFixed(5));
}
