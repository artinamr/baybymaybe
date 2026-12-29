// watch.mjs <base> <from P> <to P> <tag> [a picture every so many ms] [w,h]: press Play and watch a stretch as a visitor would: a picture every so often with the time since the start on it, and when each card and each rest came and went
import { open, sleep } from "./chrome.mjs";
import fs from "node:fs";
const [, , base, from, to, tag, every = "500", size = "1440,810"] = process.argv;
const [w, h] = size.split(",").map(Number);
const { b, p } = await open({ w, h, dpr: 1 });
try {
  await p.goto(`${base}/story/?at=${from}`);
  await p.waitForFunction("window.__story", { timeout: 60000 });
  await sleep(2500);
  const cdp = await p.createCDPSession();
  const pics = [];
  cdp.on("Page.screencastFrame", (f) => {
    pics.push([f.metadata.timestamp, f.data]);
    cdp.send("Page.screencastFrameAck", { sessionId: f.sessionId }).catch(() => {});
  });
  await p.evaluate(() => {
    const log = (window.__log = []);
    const cards = [...document.querySelectorAll(".st-card")].map((e) => [e, `${e.dataset.ch}${e.classList.contains("st-card-beat") ? " beat" : ""}`]);
    const f = () => {
      requestAnimationFrame(f);
      const s = window.__story.state();
      const on = cards.filter(([e]) => e.hasAttribute("data-on")).map(([, n]) => n).join("+");
      log.push([Date.now(), s.P, s.Ps, s.t, on, s.playing]);
    };
    requestAnimationFrame(f);
  });
  await cdp.send("Page.startScreencast", { format: "jpeg", quality: 62, maxWidth: 960, maxHeight: 600, everyNthFrame: 2 });
  await sleep(300);
  const t0 = Date.now();
  await p.click(".st-play");
  for (;;) {
    await sleep(200);
    const P = await p.evaluate(() => window.__story.state().Ps);
    if (P >= +to || Date.now() - t0 > 90000) break;
  }
  await cdp.send("Page.stopScreencast");
  const L = await p.evaluate(() => window.__log);
  // The story of it: when each card is up, and where the film stands.
  const rel = (n) => ((n - t0) / 1000).toFixed(1);
  let was = "", stood = null;
  for (let i = 1; i < L.length; i++) {
    const [n, , Ps, t, on] = L[i];
    if (on !== was) { console.log(`${rel(n)} s  (film ${t.toFixed(2)})  ${on ? "UP   " + on : "DOWN " + was}`); was = on; }
    const v = (Ps - L[i - 1][2]) / Math.max(1, n - L[i - 1][0]);
    if (Math.abs(v) < 2e-6) stood ??= [n, Ps, t];
    else if (stood) { if (n - stood[0] > 500) console.log(`${rel(stood[0])} to ${rel(n)} s  stood at P ${stood[1].toFixed(2)}, film ${stood[2].toFixed(2)}`); stood = null; }
  }
  const at = (n) => L.reduce((a, l) => (Math.abs(l[0] - n) < Math.abs(a[0] - n) ? l : a));
  fs.mkdirSync(`C:/Nerodyn/story-film/player/shots/${tag}`, { recursive: true });
  for (const f of fs.readdirSync(`C:/Nerodyn/story-film/player/shots/${tag}`)) fs.unlinkSync(`C:/Nerodyn/story-film/player/shots/${tag}/${f}`);
  let next = 0, k = 0;
  for (const [ts, data] of pics) {
    const ms = ts * 1000 - t0;
    if (ms < next) continue;
    next = ms - (ms % +every) + +every;
    const l = at(ts * 1000);
    fs.writeFileSync(`C:/Nerodyn/story-film/player/shots/${tag}/${String(k++).padStart(3, "0")}_${(ms / 1000).toFixed(1)}s_${l[3].toFixed(2)}.jpg`, Buffer.from(data, "base64"));
  }
  console.log(`${pics.length} pictures caught, ${k} kept in shots/${tag}`);
  const gaps = L.slice(1).map((l, i) => l[0] - L[i][0]).sort((a, b) => a - b);
  console.log("frames", L.length, "median", gaps[gaps.length >> 1], "p95", gaps[Math.floor(gaps.length * 0.95)], "worst", gaps.at(-1));
} finally { await b.close(); }
