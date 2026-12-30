// node harness/mote.mjs <base> <P> [seconds] : watches a rest for so long and says where the page itself changes the picture most, and by what: with and without the dust, with and without the lean.
import { open, sleep } from "./chrome.mjs";
const [, , base, P, secs = "14"] = process.argv;
const { b, p } = await open({ w: 1440, h: 810, dpr: 1 });
await p.goto(`${base}/?at=${P}&hud=0`);
await p.waitForFunction("window.__story", { timeout: 60000 });
await sleep(3000);
const out = await p.evaluate(async (secs) => {
  const { reel, player } = window.__story;
  const own = Object.fromEntries(["dust", "lamp", "give"].map((k) => [k, reel[k].bind(reel)]));
  reel.creep = () => 0;
  const nap = (ms) => new Promise((r) => setTimeout(r, ms));
  const set = (dust, give) => { reel.dust = dust ? own.dust : () => 0; reel.give = give ? own.give : () => 0; };
  const shot = () => player.read(0, 0, 1440, 810);
  set(false, false); await nap(2500);
  const a = shot();
  const res = {};
  for (const [name, d, g] of [["dust", true, false], ["lean", false, true]]) {
    set(d, g); await nap(2500);
    let top = [0];
    const t0 = performance.now();
    while (performance.now() - t0 < secs * 500) {
      const c = shot();
      for (let i = 0; i < a.length; i += 4) {
        const v = Math.abs(a[i] - c[i]) * 0.3 + Math.abs(a[i + 1] - c[i + 1]) * 0.59 + Math.abs(a[i + 2] - c[i + 2]) * 0.11;
        if (v > top[0]) top = [Math.round(v), (i / 4) % 1440, Math.floor(i / 4 / 1440), [...a.subarray(i, i + 3)], [...c.subarray(i, i + 3)]];
      }
      await nap(300);
    }
    res[name] = top;
    set(false, false); await nap(1500);
  }
  return res;
}, Number(secs));
console.log(P, JSON.stringify(out));
await b.close();
