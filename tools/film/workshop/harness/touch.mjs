// touch.mjs <base> <w,h,dpr> <tag> [mobile]: what the pointer finds: labels over the picture's parts, a tick of the bar, the keyboard's first stops, the end
import { open, sleep } from "./chrome.mjs";
const [, , base, size = "1440,900,1", tag = "tch", mobile] = process.argv;
const [w, h, dpr] = size.split(",").map(Number);
const { b, p } = await open({ w, h, dpr });
const shot = (n) => p.screenshot({ path: `C:/Nerodyn/story-film/player/shots/${tag}-${n}.jpg`, type: "jpeg", quality: 88 });
const land = async (P) => {
  await p.evaluate((P) => window.__story.jump(P), P);
  await sleep(500);
  for (let i = 0; i < 60; i++) { const s = await p.evaluate(() => window.__story.state()); if (s.kind === "film" && !s.fading) break; await sleep(60); }
  await sleep(1300);
};
try {
  if (mobile) await p.setViewport({ width: w, height: h, deviceScaleFactor: dpr, isMobile: true, hasTouch: true });
  await p.goto(`${base}/story/?at=1.44`);
  await p.waitForFunction("window.__story", { timeout: 60000 });
  await land(1.44);
  const spot = async (part, x = 0.5, y = 0.5) => p.evaluate((part, x, y) => {
    // (Where the part's box stands on the screen now: asked of the player itself.)
    const { player, reel } = window.__story;
    const t = player.t;
    const s = reel.doc.spots.find((s) => s.part === part && s.keys[0][0] <= t && s.keys[s.keys.length - 1][0] >= t);
    if (!s) return null;
    let i = 0; while (i < s.keys.length - 2 && s.keys[i + 1][0] <= t) i++;
    const [a, c] = [s.keys[i], s.keys[i + 1]]; const k = Math.min(1, Math.max(0, (t - a[0]) / (c[0] - a[0] || 1)));
    const box = [1, 2, 3, 4].map((j) => a[j] + (c[j] - a[j]) * k);
    return box;
  }, part, x, y);
  if (!mobile) {
    for (const [P, part, X, Y] of [[1.44, "hall", 0.51, 0.62], [3.2, "phone", 0.52, 0.42], [7.49, "inbox", 0.52, 0.75], [9.1, "admin", 0.62, 0.35], [13.9, "owner", 0.45, 0.8], [20.27, "reply", 0.68, 0.3], [23.5, "quote", 0.62, 0.3], [26.88, "you", 0.55, 0.45]]) {
      await land(P);
      await p.mouse.move(X * w, Y * h - 8); await sleep(60);
      await p.mouse.move(X * w, Y * h, { steps: 5 });
      await sleep(900);
      const hv = await p.evaluate(() => window.__story.state().hover);
      console.log(P, part, "under the pointer:", hv);
      await shot("hover" + P);
      await p.mouse.move(X * w, 4);
    }
    await land(7.49);
    const tick = await p.evaluate(() => { const r = document.querySelectorAll(".st-ticks button")[7].getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2, r.width, r.height]; });
    console.log("tick", tick.map((v) => Math.round(v)).join(" "));
    await p.mouse.move(tick[0], tick[1]); await sleep(700);
    await shot("tick");
    await p.mouse.move(5, 300);
    for (let i = 0; i < 4; i++) await p.keyboard.press("Tab");
    await sleep(400);
    console.log("focus after four tabs:", await p.evaluate(() => document.activeElement?.getAttribute("aria-label") || document.activeElement?.textContent));
    await shot("tab");
  }
  await land(28.9); await shot("e1");
  await p.evaluate(() => window.__story.jump(29.6)); await sleep(2500); await shot("end");
} finally { await b.close(); }
