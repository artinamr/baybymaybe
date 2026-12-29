// node second.mjs <base> [P] : a machine taken for a slow one at first is asked again at a rest, and gets its light (and its sharpness) after all
import { open, sleep } from "../harness/chrome.mjs";
const [, , base, P = "12.62"] = process.argv;
const { b, p } = await open({ w: 1440, h: 810, dpr: 1.5 });
p.on("pageerror", (e) => console.log("ERR", String(e)));
await p.goto(`${base}/story/?at=${P}`);
await p.waitForFunction("window.__story?.state().ready", { timeout: 60000 });
await sleep(2500);
const look = () => p.evaluate(() => { const s = window.__story.state(), l = window.__story.player; return `cost ${s.cost.toFixed(1)}, canvas ${s.canvas}, asks left ${l.asks}, light ${s.lamp ? s.lamp.truth.toFixed(2) : "-"}`; });
console.log("measured:", await look());
await p.evaluate(() => { const l = window.__story.player; l.cost = 12; l.most = 1.2e6; l.size(l.cw, l.ch, l.dpr); });
await p.mouse.move(700, 600);
for (let i = 0; i < 12; i++) { await sleep(700); console.log(((i + 1) * 0.7).toFixed(1), "s:", await look()); }
await b.close();
