// gaps.mjs <tag...>: where in the start the slow frames were
import fs from "node:fs";
for (const tag of process.argv.slice(2)) {
  const L = JSON.parse(fs.readFileSync(`C:/Nerodyn/story-film/player/shots/${tag}-log.json`));
  let T = 0;
  const out = [];
  for (const x of L) { T += x[0]; if (x[0] > 20) out.push(`${(T / 1000).toFixed(2)}s:${x[0].toFixed(0)}ms(${x[2]} t=${x[3].toFixed(2)})`); }
  console.log(tag, out.join("  "));
}
