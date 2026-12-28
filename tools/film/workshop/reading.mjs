// reading.mjs: every card, how long it is fully up while the film plays by itself, against 0.8 s + 0.28 s a word
import { existsSync, readFileSync } from "node:fs";
import { createRequire, registerHooks } from "node:module";
import { fileURLToPath, pathToFileURL } from "node:url";
const root = pathToFileURL("C:/Nerodyn/wt/story/");
const ts = createRequire("C:/Nerodyn/wt/story/package.json")("typescript");
registerHooks({
  resolve(name, from, next) {
    const to = name.startsWith("@/") ? new URL(name.slice(2), root) : /^\.\.?\//.test(name) && from.parentURL ? new URL(name, from.parentURL) : null;
    if (to && existsSync(fileURLToPath(to.href + ".ts"))) return { url: to.href + ".ts", shortCircuit: true };
    return next(name, from);
  },
  load(url, about, next) {
    if (!url.startsWith("file:") || !url.endsWith(".ts")) return next(url, about);
    const { outputText } = ts.transpileModule(readFileSync(fileURLToPath(url), "utf8"), { compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 } });
    return { format: "module", source: outputText, shortCircuit: true };
  },
});
const T = await import(new URL("components/story/timeline.ts", root).href);
const { CHAPTERS } = await import(new URL("content/story.ts", root).href);
const { spring } = await import(new URL("components/story/film/ease.ts", root).href);
const { CARDS, FACT_DELAY, FILM_LEN, RESTS, cardOn, dwellAt, journey, said, travelDuration } = T;
const W = 4.2;
// when is something that eases out by cubic-bezier(.16, 1, .3, 1) 98% there?
const bez = (x) => { const f = (t, a, b) => 3 * (1 - t) ** 2 * t * a + 3 * (1 - t) * t * t * b + t ** 3; let lo = 0, hi = 1; for (let i = 0; i < 50; i++) { const m = (lo + hi) / 2; if (f(m, 0.16, 0.3) < x) lo = m; else hi = m; } return f(lo, 1, 1); };
let near = 0; while (bez(near) < 0.98) near += 0.001;
const n = (s) => (s ?? "").split(/\s+/).filter((w) => /[\p{L}\d]/u.test(w)).length;
// the film as it plays itself, 60 pictures a second
const ps = []; const s = { x: 0, v: 0 }; let t = 0;
const run = (P, secs) => { for (let i = 0; i < Math.round(secs * 60); i++) { spring(s, P(i / 60), W, 1 / 60); t += 1 / 60; ps.push([t, s.x]); } };
run(() => 0, dwellAt(0));
for (let i = 1; i < RESTS.length; i++) {
  const ms = travelDuration(RESTS[i - 1], RESTS[i]);
  run((u) => RESTS[i - 1] + (RESTS[i] - RESTS[i - 1]) * journey(Math.min(1, (u * 1000) / ms), ms), ms / 1000);
  if (RESTS[i] < FILM_LEN) run(() => RESTS[i], dwellAt(RESTS[i]));
}
const rows = [];
for (const c of CARDS) {
  const ch = CHAPTERS.find((k) => k.id === c.id);
  const { title, line } = said(ch, c.part);
  const secs = (a, b) => ps.filter(([, p]) => p >= a && p < b).length / 60;
  const rests = RESTS.filter((r) => cardOn(c, r));
  const up = Math.max(0.09 + 0.046 * (n(title) - 1) + 1.15 * near, line ? 0.42 + near : 0);
  const row = (name, words, on, inn, rests) => rows.push({ name, words, on, up: on - inn, need: 0.8 + 0.28 * words, rests });
  if (c.part === "main" && ch.fact) {
    row(`${c.id} main`, n(title) + n(ch.line), secs(c.in, c.in + FACT_DELAY), up, rests.filter((r) => r < c.in + FACT_DELAY));
    row(`${c.id} finding`, n(ch.fact.text), secs(c.in + FACT_DELAY, c.out), 0.26 + near, rests.filter((r) => r >= c.in + FACT_DELAY));
  } else row(`${c.id} ${c.part}`, n(title) + n(line), secs(c.in, c.out), up, rests);
}
console.log(`the film plays by itself in ${(t / 60).toFixed(2)} minutes; a word is there ${near.toFixed(2)} of the way through its rise`);
console.log(`${"card".padEnd(20)}words   up, s  needs, s   short by   on, s   rests (held, s)`);
for (const r of rows.sort((a, b) => a.up - a.need - (b.up - b.need)))
  console.log(`${r.name.padEnd(20)}${String(r.words).padStart(4)}${r.up.toFixed(1).padStart(9)}${r.need.toFixed(1).padStart(9)}${(r.need > r.up ? (r.need - r.up).toFixed(1) : "").padStart(11)}${r.on.toFixed(1).padStart(9)}   ${r.rests.map((p) => `${p} (${dwellAt(p)})`).join(", ")}`);
