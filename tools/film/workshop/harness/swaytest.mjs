// swaytest.mjs: how far the lamp goes for the ways a hand moves
import fs from "node:fs";
import { createRequire } from "node:module";
const require = createRequire("C:/Nerodyn/wt/story/package.json");
const ts = require("typescript");
const dir = "C:/Nerodyn/story-film/player/harness/.ts/";
fs.mkdirSync(dir, { recursive: true });
for (const f of ["ease", "sway"]) fs.writeFileSync(`${dir}${f}.mjs`, ts.transpileModule(fs.readFileSync(`C:/Nerodyn/wt/story/components/story/film/${f}.ts`, "utf8"), { compilerOptions: { module: "ESNext", target: "ES2022" } }).outputText.replace(/from "\.\/(\w+)"/g, 'from "./$1.mjs"'));
const { Sway } = await import(`file:///${dir}sway.mjs?${Date.now()}`);
const dt = 1 / 60;
const go = (path, secs = 12) => {
  // path(t) -> x 0..1 of the window; lamp at 0.6
  const s = new Sway(16);
  for (let i = 0; i < 300; i++) s.step(dt, 0, null);
  const peaks = []; let was = path(0), pa = s.a, up = 0;
  let far = 0, fast = 0;
  for (let t = 0; t < secs; t += dt) {
    const x = path(t);
    s.step(dt, x - was, Math.max(-1, Math.min(1, (x - 0.6) * 2)));
    was = x;
    const d = Math.sign(s.a - pa);
    if (d && up && d !== up) peaks.push(pa.toFixed(1));
    if (d) up = d;
    pa = s.a; far = Math.max(far, Math.abs(s.a)); fast = Math.max(fast, Math.abs(s.v));
  }
  return `most ${far.toFixed(1)} deg, ${fast.toFixed(0)} deg/s; turns at ${peaks.slice(0, 6).join(", ")}`;
};
const sweep = (a, b, T) => (t) => (t < T ? a + (b - a) * (0.5 - 0.5 * Math.cos((Math.PI * t) / T)) : b);
console.log("quarter window, 0.5 s:     ", go(sweep(0.45, 0.7, 0.5)));
console.log("half window, 0.5 s:        ", go(sweep(0.3, 0.8, 0.5)));
console.log("half window, 1.2 s:        ", go(sweep(0.8, 0.3, 1.2)));
console.log("to the buttons, 0.8 s:     ", go(sweep(0.9, 0.12, 0.8)));
console.log("full window, 0.35 s:       ", go(sweep(0.02, 0.98, 0.35)));
console.log("full window, 0.15 s (flick):", go(sweep(0.98, 0.02, 0.15)));
console.log("slowly to and fro (4 s):   ", go((t) => 0.5 + 0.4 * Math.sin((2 * Math.PI * t) / 4)));
console.log("to and fro with the swing: ", go((t) => 0.6 + 0.3 * Math.sin((2 * Math.PI * t) / 3.4)));
console.log("shaken (0.4 s):            ", go((t) => 0.5 + 0.45 * Math.sin((2 * Math.PI * t) / 0.4)));
