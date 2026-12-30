// The browser's own pace on an empty page: how long from one frame to the next, with nothing to draw.
import { open } from "./chrome.mjs";
const { b, p } = await open({ w: 1440, h: 810 });
await p.goto("about:blank");
console.log(await p.evaluate(() => new Promise((r) => { const g = []; let l = 0; const f = (t) => { if (l) g.push(t - l); l = t; if (g.length < 300) requestAnimationFrame(f); else { g.sort((a, b) => a - b); r(`empty page: median ${g[150].toFixed(2)}, p95 ${g[285].toFixed(2)}, worst ${g[299].toFixed(2)} ms`); } }; requestAnimationFrame(f); })));
await b.close();
