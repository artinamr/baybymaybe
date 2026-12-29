// node mend.mjs <base> [codec] : is the ten-bit loss measured once, and what is it?
import { open, sleep } from "./chrome.mjs";
const { b, p } = await open({ w: 1440, h: 810, dpr: 1 });
await p.evaluateOnNewDocument(() => { const f = WebGL2RenderingContext.prototype.readPixels; window.__reads = []; WebGL2RenderingContext.prototype.readPixels = function (...a) { const t = performance.now(); const r = f.apply(this, a); window.__reads.push([a[2], a[3], +(performance.now() - t).toFixed(1)]); return r; }; });
await p.goto(`${process.argv[2]}/story/?at=6&hud=0&set=full&codec=${process.argv[3] || "hevc"}`);
await p.waitForFunction("window.__story", { timeout: 60000 });
for (const P of [6, 9, 14, 22]) { await p.evaluate((P) => window.__story.jump(P), P); await sleep(1500); }
console.log(await p.evaluate(() => ({ lost: window.__story.player.pic?.lost, reads: window.__reads.length, some: window.__reads.slice(0, 12) })));
await b.close();
