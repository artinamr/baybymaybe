import { open, sleep } from "./chrome.mjs";
const [, , base, P] = process.argv;
const { b, p } = await open({ w: 1440, h: 810, dpr: 2 });
p.on("console", (m) => console.log("page:", m.text().slice(0, 200)));
await p.goto(`${base}/story/?at=${P}&hud=0`);
await p.waitForFunction("window.__story", { timeout: 60000 });
for (let i = 0; i < 9; i++) { await sleep(1500); console.log(JSON.stringify(await p.evaluate(() => { const s = window.__story.state(); return { P: s.P, kind: s.kind, still: s.still, lamp: s.lamp, cost: s.cost, canvas: s.canvas, codec: s.codec, shown: s.shown, wanted: s.wanted, tall: s.tall, seen: s.seen, rate: s.rate, wait: s.wait }; }))); }
await b.close();
