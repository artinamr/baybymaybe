// The closing button, pressed the moment it can be seen: with the wheel still turning, gliding to the rest, or while the film plays.
import { open, sleep } from "./chrome.mjs";
const base = process.argv[2] ?? "http://127.0.0.1:3147";
const { b, p } = await open({ w: 1280, h: 720, dpr: 1 });
const enough = setTimeout(async () => { console.log("time's up"); await b.close(); process.exit(1); }, 100000);
await p.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
await p.waitForFunction(() => window.__story?.state().ready, { timeout: 60000, polling: 60 });
await sleep(500);
await p.evaluate(() => document.querySelectorAll(".st-door .st-btn")[1]?.click());
await p.waitForFunction(() => window.__story.way() === null && window.__story.state().Ps > 0.05, { timeout: 30000, polling: 60 });
await p.mouse.move(640, 300);
const at = () => p.evaluate(() => { const s = window.__story.state(); const r = document.querySelector("#contact").getBoundingClientRect(); const q = [...document.querySelectorAll('.st-end a[href="#contact"]')].pop().getBoundingClientRect(); return { P: +s.P.toFixed(3), Ps: +s.Ps.toFixed(3), form: Math.round(r.top), playing: s.playing, x: q.x + q.width / 2, y: q.y + q.height / 2, seen: getComputedStyle(document.querySelector(".st-end-in")).opacity }; });
const shown = () => p.waitForFunction(() => document.documentElement.hasAttribute("data-st-paper"), { timeout: 30000, polling: "raf" });
for (const [name, go] of [
  ["the wheel still turning", async () => { await p.evaluate(() => window.__story.jump(28.3)); await sleep(700); let on = true; shown().then(() => (on = false)); while (on) { await p.mouse.wheel({ deltaY: 100 }); await sleep(60); } }],
  ["one second after it", async () => { await p.evaluate(() => window.__story.jump(28.3)); await sleep(700); for (let i = 0; i < 12; i++) { await p.mouse.wheel({ deltaY: 100 }); await sleep(60); } await shown(); await sleep(1000); }],
  ["the film playing", async () => { await p.evaluate(() => window.__story.jump(28.3)); await sleep(700); await p.keyboard.press("k"); await shown(); }],
  ["the film playing, half a second on", async () => { await p.evaluate(() => window.__story.jump(28.3)); await sleep(700); await p.keyboard.press("k"); await shown(); await sleep(500); }],
]) {
  await go();
  const a = await at();
  await p.mouse.click(a.x, a.y);
  await sleep(2200);
  const z = await at();
  console.log(z.form > -5 && z.form < 360 && !z.playing ? "PASS" : "FAIL", `${name}: pressed at ${a.P} (the film at ${a.Ps}, playing ${a.playing}, the words ${a.seen} there), the form ${z.form} px from the top`);
}
clearTimeout(enough);
await b.close();
process.exit(0);
