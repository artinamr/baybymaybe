// Off to another page in the middle of the film, and back with the browser's own button: is it there again, as it was?
import { open, sleep } from "./chrome.mjs";
const base = process.argv[2] ?? "http://127.0.0.1:3152";
const { b, p } = await open({ w: 1440, h: 810, args: ["--enable-features=BackForwardCache"] });
const enough = setTimeout(async () => { console.log("time's up"); await b.close(); process.exit(1); }, 80000);
const errs = [];
p.on("pageerror", (e) => errs.push(e.message));
await p.goto(`${base}/story/?at=7.49`, { waitUntil: "domcontentloaded" });
const there = (s = 20) => p.waitForFunction(() => { const s = window.__story?.state(); return s && ["film", "still"].includes(s.kind) && !s.fading && Math.abs(s.shown - s.wanted) < 1; }, { timeout: s * 1000, polling: 60 }).then(() => true, () => false);
await there();
await p.evaluate(() => { window.__mine = Math.random(); window.addEventListener("pageshow", (e) => (window.__again = { persisted: e.persisted, at: performance.now() })); });
const mine = await p.evaluate(() => window.__mine);
await p.evaluate(() => window.__story.jump(9.2));
await sleep(1500);
const was = await p.evaluate(() => { const s = window.__story.state(); return { P: s.P, kind: s.kind, shown: s.shown, codec: s.codec }; });
await p.goto(`${base}/faq/`, { waitUntil: "load" });
await sleep(1500);
await p.goBack({ waitUntil: "domcontentloaded" }).catch(() => {});
const t0 = Date.now();
const again = await p.evaluate(() => ({ mine: window.__mine, again: window.__again, y: scrollY })).catch((e) => e.message);
const ok = await there();
const took = Date.now() - t0;
await sleep(500);
const now = await p.evaluate(() => { const s = window.__story.state(); const px = window.__story.player.read(600, 300, 60, 60); let v = 0; for (let i = 0; i < px.length; i += 4) v += px[i] + px[i + 1] + px[i + 2]; return { P: s.P, kind: s.kind, shown: s.shown, codec: s.codec, errors: s.errors, light: +(v / (px.length / 4) / 3).toFixed(1) }; });
const kept = again.mine === mine && again.again?.persisted;
console.log(kept ? "the browser had kept the page" : `NOT kept by the browser (${JSON.stringify(again)}): this says nothing`);
console.log(ok && Math.abs(now.P - was.P) < 0.02 && now.light > 0 ? "PASS" : "FAIL", `there again after ${took} ms: ${JSON.stringify(now)}, was ${JSON.stringify(was)}`);
// And it goes on: scroll, once more away and back.
await p.mouse.move(700, 400);
for (let i = 0; i < 12; i++) { await p.mouse.wheel({ deltaY: 120 }); await sleep(60); }
await sleep(2500);
console.log(await p.evaluate(() => { const s = window.__story.state(); return `scrolled on to P ${s.P.toFixed(2)}, ${s.kind}, ${Math.abs(s.shown - s.wanted).toFixed(2)} off, errors ${s.errors}`; }), errs.length ? errs : "no page errors");
clearTimeout(enough);
await b.close();
process.exit(0);
