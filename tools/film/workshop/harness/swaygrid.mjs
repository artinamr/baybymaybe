import fs from "node:fs";
import { createRequire } from "node:module";
const require = createRequire("C:/Nerodyn/wt/story/package.json");
const ts = require("typescript");
const dir = "C:/Nerodyn/story-film/player/harness/.ts/";
fs.mkdirSync(dir, { recursive: true });
const js = (f) => ts.transpileModule(fs.readFileSync(`C:/Nerodyn/wt/story/components/story/film/${f}.ts`, "utf8"), { compilerOptions: { module: "ESNext", target: "ES2022" } }).outputText.replace(/from "\.\/(\w+)"/g, 'from "./$1.mjs"');
fs.writeFileSync(`${dir}ease.mjs`, js("ease"));
const src = js("sway");
const dt = 1 / 60;
const sweep = (a, b, T) => (t) => (t < T ? a + (b - a) * (0.5 - 0.5 * Math.cos((Math.PI * t) / T)) : b);
const ways = {
  "half .5": sweep(0.3, 0.8, 0.5), "half 1.2": sweep(0.8, 0.3, 1.2), buttons: sweep(0.9, 0.12, 0.8), "full .35": sweep(0.02, 0.98, 0.35), flick: sweep(0.98, 0.02, 0.15),
  "fro 4s": (t) => 0.5 + 0.4 * Math.sin((2 * Math.PI * t) / 4), "fro 3.4s": (t) => 0.6 + 0.3 * Math.sin((2 * Math.PI * t) / 3.4), shaken: (t) => 0.5 + 0.45 * Math.sin((2 * Math.PI * t) / 0.4),
};
console.log("push flick lean soft hard | " + Object.keys(ways).join(" | "));
let k = 0;
for (const [P, F, L, S, H] of [[25, 42, 4.6, 9.5, 9], [30, 46, 4.6, 8.5, 9], [30, 46, 4.6, 8, 14], [34, 52, 4.4, 8, 14], [34, 60, 4.4, 8, 20], [38, 60, 4.2, 7.5, 14], [34, 60, 4, 8.5, 25]]) {
  const f = `${dir}sway${Date.now()}${k++}.mjs`;
  let s = src;
  for (const [n, v] of [["PUSH", `[${P}, ${F}]`], ["LEAN", L], ["SOFT", S], ["HARD", H]]) s = s.replace(new RegExp(`const ${n} = [^;]+;`), `const ${n} = ${v};`);
  fs.writeFileSync(f, s);
  const { Sway } = await import(`file:///${f}`);
  const row = [];
  for (const path of Object.values(ways)) {
    let far = 0;
    for (const lead of [180, 230, 280, 330]) {
      const w = new Sway(16);
      for (let i = 0; i < lead; i++) w.step(dt, 0, null);
      let was = path(0);
      for (let t = 0; t < 14; t += dt) { const x = path(t); w.step(dt, x - was, Math.max(-1, Math.min(1, (x - 0.6) * 2))); was = x; far = Math.max(far, Math.abs(w.a)); }
    }
    row.push(far.toFixed(1));
  }
  console.log([P, F, L, S, H].join(" ").padEnd(22), row.join("   "));
  fs.unlinkSync(f);
}
