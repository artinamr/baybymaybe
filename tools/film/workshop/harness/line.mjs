// line.mjs <base> <from P> <to P> <ms the hand takes> [tag] [w,h] [query] [throw]: take the line on the bar by its head, pull it to a place, hold it, let go.
// What the film shows on every frame of it, how long until it stands sharp, the gaps between frames; and pictures of it.
import { open, sleep } from "./chrome.mjs";
import fs from "node:fs";
const [, , base, from, to, ms = "900", tag = "line", size = "1440,900", q = "", hold = "1500"] = process.argv;
const [w, h] = size.split(",").map(Number);
const { b, p } = await open({ w, h, dpr: 1 });
try {
  if (process.env.REDUCED) await p.emulateMediaFeatures([{ name: "prefers-reduced-motion", value: "reduce" }]);
  await p.goto(`${base}/story/?at=${from}${q ? "&" + q : ""}`);
  await p.waitForFunction("window.__story", { timeout: 60000 });
  await p.waitForFunction(() => window.__story.state().kind === "film", { timeout: 60000 });
  await sleep(3500);
  await p.evaluate(() => {
    const log = (window.__log = []);
    const f = (now) => {
      requestAnimationFrame(f);
      const s = window.__story.state();
      const head = document.querySelector(".st-head i").getBoundingClientRect();
      log.push([Date.now(), now, s.P, s.Ps, s.t, s.kind, s.wanted, s.shown, s.racing, s.scrub, head.x + head.width / 2, s.decoded, s.buffered, [...document.querySelectorAll(".st-card[data-on]")].length, s.codec]);
    };
    requestAnimationFrame(f);
  });
  const line = await p.$eval(".st-prog", (e) => { const r = e.getBoundingClientRect(); return [r.x, r.y + r.height / 2, r.width]; });
  const at = (P) => line[0] + (P / 29.6) * line[2];
  const P0 = await p.evaluate(() => window.__story.state().P);
  const pics = [];
  const cdp = await p.createCDPSession();
  if (tag !== "-") {
    cdp.on("Page.screencastFrame", (f) => { pics.push([f.metadata.timestamp, f.data]); cdp.send("Page.screencastFrameAck", { sessionId: f.sessionId }).catch(() => {}); });
    await cdp.send("Page.startScreencast", { format: "jpeg", quality: 70, maxWidth: 960, maxHeight: 600, everyNthFrame: 2 });
  }
  await p.mouse.move(at(P0) + 2, line[1]);
  await sleep(400);
  await p.mouse.down();
  const t0 = Date.now();
  for (;;) {
    const k = Math.min(1, (Date.now() - t0) / +ms);
    const e = k * k * (3 - 2 * k);
    await p.mouse.move(at(P0 + (+to - P0) * e) + 2, line[1] + 1);
    if (k >= 1) break;
    await sleep(8);
  }
  const there = Date.now();
  await sleep(+hold);
  await p.mouse.up();
  const gone = Date.now();
  await sleep(3500);
  if (tag !== "-") await cdp.send("Page.stopScreencast");
  const L = await p.evaluate(() => window.__log);
  const rel = (n) => ((n - t0) / 1000).toFixed(2);
  let was = "";
  const gaps = [];
  for (let i = 1; i < L.length; i++) {
    const l = L[i];
    if (l[0] < t0) continue;
    gaps.push(l[1] - L[i - 1][1]);
    const say = `${l[5]}${l[8] ? " racing" : ""}${l[9] ? " scrub" : ""}${l[13] ? " words" : ""}`;
    if (say !== was) console.log(`${rel(l[0])} s  P ${l[2].toFixed(2)}  film at ${l[3].toFixed(2)}  ${say}`);
    was = say;
  }
  const land = L.find((l) => l[0] > t0 && Math.abs(l[3] - +to) < 0.05 && l[5] === "film" && Math.abs(l[6] - l[7]) < 1.5);
  gaps.sort((a, c) => a - c);
  const n = (k) => gaps[Math.min(gaps.length - 1, Math.floor(k * gaps.length))].toFixed(1);
  const during = L.filter((l) => l[0] > t0 && l[0] < there + 700);
  console.log(`the hand took ${there - t0} ms, let go at ${rel(gone)}; sharp at the place ${land ? rel(land[0]) + " s" : "never"} (${land ? land[0] - there : "-"} ms after the hand got there); ${L.at(-1)[14]}`);
  console.log(`frames median ${n(0.5)}, p95 ${n(0.95)}, worst ${n(1)} ms; while it ran: ${["film", "still", "poster", "none"].map((k) => `${k} ${during.filter((l) => l[5] === k).length}`).join(", ")}; ended at P ${L.at(-1)[2].toFixed(3)}, film ${L.at(-1)[3].toFixed(3)}`);
  console.log(`fastest: ${Math.max(...L.map((l, i) => (i && l[0] > t0 ? Math.abs(l[4] - L[i - 1][4]) / Math.max(0.004, (l[1] - L[i - 1][1]) / 1000) : 0))).toFixed(0)} seconds of film a second`);
  if (tag !== "-") {
    const dir = `C:/Nerodyn/story-film/player/shots/${tag}`;
    fs.mkdirSync(dir, { recursive: true });
    for (const f of fs.readdirSync(dir)) fs.unlinkSync(`${dir}/${f}`);
    const near = (t) => L.reduce((a, l) => (Math.abs(l[0] - t) < Math.abs(a[0] - t) ? l : a));
    let k = 0;
    for (const [ts, data] of pics) {
      if (ts * 1000 < t0 - 100) continue;
      const l = near(ts * 1000);
      fs.writeFileSync(`${dir}/${String(k++).padStart(3, "0")}_${rel(ts * 1000)}s_${l[3].toFixed(2)}_${l[5]}.jpg`, Buffer.from(data, "base64"));
    }
    console.log(`${k} pictures in shots/${tag}`);
  }
} finally {
  await b.close();
}
