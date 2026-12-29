// node change.mjs <base> <from rest index> [n] : steps from rest to rest with the lamp held up; the frames' gaps while its light is fetched, laid on the card and comes up; and (second run) how the picture's light goes over
import { open, sleep } from "../harness/chrome.mjs";
const [, , base, from = "3", n = "4"] = process.argv;
for (const look of process.env.ONLY ? [process.env.ONLY === "look"] : [false, true]) {
  const { b, p } = await open({ w: 1440, h: 900, dpr: 1 });
  p.on("pageerror", (e) => console.log("ERR", String(e)));
  await p.goto(`${base}/story/`);
  await p.waitForFunction("window.__story?.state().ready || window.READY", { timeout: 60000 });
  if (!(await p.evaluate("window.READY !== undefined"))) { await sleep(+(process.env.DOOR || 6000)); await p.evaluate(() => [...document.querySelectorAll("button")].find((x) => /without|silen/i.test(x.textContent))?.click()); }
  await sleep(9500);
  await p.mouse.move(1440 * 0.62, 900 * 0.45);
  await p.evaluate((i) => window.__story.jump(window.__story.state().rests[i]), +from);
  await sleep(2500);
  if (process.env.DIM) await p.evaluate(() => { window.__story.player.dim = true; });
  await p.evaluate((look) => {
    const pl = window.__story.player;
    window.log = [];
    let was = performance.now();
    const go = (t) => {
      const l = pl.looks[pl.li];
      const e = { t, gap: t - was, truth: +pl.truth.toFixed(3), at: pl.lampAt, x: +pl.x.toFixed(2), clear: +(pl.clear ?? 0).toFixed(2), row: pl.lamps?.row ?? 0, on: pl.lamps?.on ?? -1 };
      was = t;
      if (look && window.log.length % 2) { const [w, h] = pl.state().canvas; const a = pl.read(Math.round(w * 0.3), Math.round(h * 0.25), Math.round(w * 0.6), Math.round(h * 0.5)); let s = 0; for (let i = 0; i < a.length; i += 4 * 37) s += a[i] * 0.2126 + a[i + 1] * 0.7152 + a[i + 2] * 0.0722; e.lum = s / (a.length / (4 * 37)); }
      window.log.push(e);
      window.raf = requestAnimationFrame(go);
    };
    window.raf = requestAnimationFrame(go);
  }, look);
  for (let k = 0; k < +n; k++) {
    const mark = await p.evaluate(() => window.log.length);
    await p.keyboard.press("ArrowDown");
    await sleep(4800);
    const log = await p.evaluate((m) => window.log.slice(m), mark);
    const i0 = log.findIndex((e, i) => i > 20 && e.truth > 0 && e.at >= 0);
    if (!look) {
      const g = log.map((e) => e.gap).sort((a, b) => a - b);
      const worst = log.reduce((a, e, i) => (e.gap > log[a].gap ? i : a), 0);
      console.log(`rest ${+from + k + 1}: ${log.length} frames, median ${g[g.length >> 1].toFixed(1)}, worst ${g.at(-1).toFixed(1)} (truth ${log[worst].truth}, row ${log[worst].row}, x ${log[worst].x}); over 25 ms: ${g.filter((x) => x > 25).length}; its light comes up ${i0 < 0 ? "never" : ((log[i0].t - log[0].t) / 1000).toFixed(2) + " s after the key"}, laid ${log.filter((e, i) => i && e.row !== log[i - 1].row).length} times; worst while laid ${Math.max(0, ...log.filter((e, i) => i && (e.row !== log[i - 1].row || e.on !== log[i - 1].on)).map((e) => e.gap)).toFixed(1)}; worst while it comes ${i0 < 0 ? "-" : Math.max(...log.slice(i0, i0 + 40).map((e) => e.gap)).toFixed(1)}`);
    } else {
      const s = i0 < 0 ? [] : log.slice(Math.max(0, i0 - 8), i0 + 70).filter((e) => e.lum !== undefined);
      console.log(`rest ${+from + k + 1}: light ${s.filter((_, i) => i % 2 === 0).map((e) => `${e.lum.toFixed(1)}${e.truth ? `(${e.truth.toFixed(1)})` : ""}`).join(" ")}; most from frame to frame ${Math.max(0, ...s.slice(1).map((e, i) => Math.abs(e.lum - s[i].lum))).toFixed(2)}`);
    }
  }
  await b.close();
}
