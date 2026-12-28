// planes.mjs <base> <P,P,...>: the film's own frame and its still as they lie on the card (light and colour), written out as raw files.
import fs from "node:fs";
import { open, sleep } from "./chrome.mjs";
const [, , base, places = "1.44,9.14,27.73", more = ""] = process.argv;
const { b, p } = await open({ w: 1440, h: 810, dpr: 2 });
const list = places.split(",").map(Number);
await p.goto(`${base}/story/?at=${list[0]}&freeze=1${more}`, { waitUntil: "load" });
await p.waitForFunction(() => window.READY || window.FAILED, { timeout: 40000 });
const out = [];
for (const [i, P] of list.entries()) {
  if (i) await p.evaluate((P) => window.__story.jump(P), P), await sleep(250);
  await p.waitForFunction((P) => Math.abs(window.__story.state().t - window.__story.reel.t(P)) < 0.06 && window.__story.state().still?.clear >= 1 && window.__story.player.looks.every((l) => l.clear >= 1), { timeout: 12000 }, P).catch(() => console.log("no still at", P));
  await sleep(300);
  const r = await p.evaluate(() => {
    const pl = window.__story.player, gl = pl.pic.gl;
    const look = pl.looks.find((l) => l.clear >= 1);
    const read = (s) => {
      const o = {};
      for (const [k, f, w, h] of [["y", s.fy, s.w, s.h], ["c", s.fc, s.w / 2, s.h / 2]]) {
        const d = new Uint8Array(w * h * 4);
        gl.bindFramebuffer(gl.FRAMEBUFFER, f);
        gl.pixelStorei(gl.PACK_ALIGNMENT, 1);
        gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, d);
        gl.bindFramebuffer(gl.FRAMEBUFFER, null);
        // (only what is in it, as text for the way out)
        const n = k === "y" ? 1 : 2;
        const e = new Uint8Array(w * h * n);
        for (let q = 0; q < w * h; q++) for (let j = 0; j < n; j++) e[q * n + j] = d[q * 4 + j];
        let t = "";
        for (let q = 0; q < e.length; q += 32768) t += String.fromCharCode(...e.subarray(q, q + 32768));
        o[k] = [w, h, btoa(t)];
      }
      return o;
    };
    const s = window.__story.state();
    const i = s.still.at;
    if (!look) return { none: JSON.stringify([s.P, s.t, s.still, pl.looks.map((l) => l.clear)]) };
    return { shown: s.shown, codec: s.codec, hard: s.hard, film: read(look.a), still: read(pl.stills.get(i)) };
  });
  if (r.none) { console.log(P, r.none); continue; }
  for (const k of ["film", "still"]) for (const q of ["y", "c"]) {
    const [w, h, t] = r[k][q];
    fs.writeFileSync(`C:/Nerodyn/story-film/player/shots/plane-${i}-${k}-${q}.raw`, Buffer.from(t, "base64"));
    r[k][q] = [w, h];
  }
  out.push({ P, ...r });
}
fs.writeFileSync("C:/Nerodyn/story-film/player/shots/planes.json", JSON.stringify(out));
console.log(JSON.stringify(out));
await b.close();
