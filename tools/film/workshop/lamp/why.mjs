import { open, sleep } from "../harness/chrome.mjs";
const { b, p } = await open({ w: 1440, h: 810, dpr: 1 });
p.on("pageerror", (e) => console.log("ERR", String(e)));
p.on("console", (c) => ["error", "warning"].includes(c.type()) && console.log(c.text()));
await p.goto(`${process.argv[2]}/story/?at=0&hud=0`);
await p.waitForFunction("window.__story", { timeout: 60000 });
await p.evaluate((n) => { const s = window.__story; s.jump(s.reel.P(n / 60)); }, +(process.argv[3] || 1307));
await p.mouse.move(600, 500);
for (let i = 0; i < 8; i++) {
  await sleep(1000);
  console.log(await p.evaluate(() => { const s = window.__story.state(), q = window.__story.player; return JSON.stringify({ P: s.P, kind: s.kind, scale: q.scale, cost: q.cost, mode: q.mode, dim: q.dim, later: q.pic.later?.length, fl: q.pic.float, door: !!q.door, full: q.door?.full, lamp: s.lamp, lampAt: q.lampAt, rate: q.line.rate, stock: q.stock, stills: q.stills && q.stills.busy, drift: s.drift }); }));
}
await b.close();
