// doorpage.mjs <base> <tag> [W,H,dpr] [cpu]: the start screen on the built page: from the first paint to the film.
// env: BARS=1 real scroll bars; REDUCED=1; NOGL=1; MOBILE=1; MBIT=20 slow line; KEEP=1 only the door
import fs from "node:fs";
import { createRequire } from "node:module";
const require = createRequire("C:/Nerodyn/wt/story/package.json");
const puppeteer = require("puppeteer-core");
const [, , base, tag = "page", size = "1440,810,1", cpu = "1"] = process.argv;
const [W, H, D = 1] = size.split(",").map(Number);
const E = process.env;
const b = await puppeteer.launch({
  executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, protocolTimeout: 120000,
  ignoreDefaultArgs: E.BARS ? ["--hide-scrollbars"] : [],
  args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", ...(E.NOGL ? ["--disable-3d-apis"] : [])],
  defaultViewport: { width: W, height: H, deviceScaleFactor: D, isMobile: !!E.MOBILE, hasTouch: !!E.MOBILE },
});
const p = await b.newPage();
const cdp = await p.createCDPSession();
const errs = [], reqs = [];
p.on("pageerror", (e) => errs.push(String(e)));
p.on("console", (m) => ["error", "warn"].includes(m.type()) && errs.push(m.text()));
const T0 = {};
p.on("request", (r) => { const u = new URL(r.url()); if (u.pathname.includes("/story/")) reqs.push([Date.now(), u.pathname.split("/story/")[1] || "(page)"]); });
if (E.REDUCED) await p.emulateMediaFeatures([{ name: "prefers-reduced-motion", value: "reduce" }]);
if (E.MBIT) { await cdp.send("Network.enable"); await cdp.send("Network.emulateNetworkConditions", { offline: false, latency: 40, downloadThroughput: (+E.MBIT * 1e6) / 8, uploadThroughput: 1e6 }); }
await p.evaluateOnNewDocument(() => {
  window.MARK = {};
  new PerformanceObserver((l) => { for (const e of l.getEntries()) window.MARK.lcp = [Math.round(e.startTime), e.element?.tagName + "." + (e.element?.className || ""), e.url?.split("/").pop() || ""]; }).observe({ type: "largest-contentful-paint", buffered: true });
  new PerformanceObserver((l) => { for (const e of l.getEntries()) window.MARK.cls = (window.MARK.cls || 0) + e.value; }).observe({ type: "layout-shift", buffered: true });
  const t = setInterval(() => {
    const r = document.documentElement;
    if (r?.hasAttribute("data-st-lit") && !window.MARK.lit) window.MARK.lit = Math.round(performance.now());
    const s = window.__story?.state();
    if (s?.door?.level) for (let i = 1; i <= s.door.level; i++) window.MARK["lamp" + i] ??= Math.round(performance.now());
    if (s?.door?.full) window.MARK.lampAll ??= Math.round(performance.now());
  }, 8);
});
const start = Date.now();
await p.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
const shot = async (n) => fs.writeFileSync(`C:/Nerodyn/story-film/player/shots/${tag}-${n}.jpg`, await p.screenshot({ type: "jpeg", quality: 92 }));
await p.waitForFunction(() => document.querySelector(".st-still img")?.complete, { timeout: 30000 });
await shot("still");
await p.waitForFunction(() => document.documentElement.hasAttribute("data-st-lit") || document.documentElement.dataset.st === "nofilm", { timeout: 60000 }).catch(() => errs.push("never lit"));
await new Promise((r) => setTimeout(r, 2600));
await shot("lit");
console.log("marks, ms since the page began:", JSON.stringify(await p.evaluate(() => window.MARK)));
console.log("order:", reqs.slice(0, 26).map(([t, u]) => `${t - start}:${u.replace(/-[0-9a-f]{10}/, "")}`).join("  "));
if (+cpu > 1) await cdp.send("Emulation.setCPUThrottlingRate", { rate: +cpu });
const door = await p.evaluate(() => { const s = window.__story?.state(); const q = (x) => { const r = document.querySelector(x)?.getBoundingClientRect(); return r && [r.x, r.y, r.width, r.height].map(Math.round); }; return { st: document.documentElement.dataset.st, cw: document.documentElement.clientWidth, iw: innerWidth, canvas: q(".st-film canvas") ?? q("#st-stage canvas"), stage: q("#st-stage"), still: q(".st-still img"), kind: s?.kind, door: s?.door, codec: s?.codec, memory: s?.memory }; });
console.log(JSON.stringify(door));
if (!E.KEEP) {
  await p.evaluate(() => {
    window.LOG = [];
    let last = 0;
    const loop = (now) => { const s = window.__story?.state(); if (s) window.LOG.push([now - last, s.door?.angle ?? null, s.kind, s.t, s.P, s.Ps, s.wait, scrollY, document.documentElement.clientWidth]); last = now; requestAnimationFrame(loop); };
    requestAnimationFrame(loop);
  });
  await p.evaluate(() => [...document.querySelectorAll(".st-btn")].pop()?.click());
  const t0 = Date.now();
  // Wheels turned during the way in must do nothing.
  await new Promise((r) => setTimeout(r, 700));
  await shot("in07");
  await p.mouse.move(W / 2, H / 2).catch(() => {});
  if (!E.MOBILE) for (let i = 0; i < 6; i++) { await p.mouse.wheel({ deltaY: 240 }); await new Promise((r) => setTimeout(r, 60)); }
  await new Promise((r) => setTimeout(r, Math.max(0, 1900 - (Date.now() - t0))));
  await shot("in19");
  await new Promise((r) => setTimeout(r, Math.max(0, 7600 - (Date.now() - t0))));
  await shot("film");
  const L = await p.evaluate(() => window.LOG.slice(2));
  fs.writeFileSync(`C:/Nerodyn/story-film/player/shots/${tag}-log.json`, JSON.stringify(L));
  const g = L.map((x) => x[0]).sort((a, b) => a - b);
  console.log(`start: ${g.length} frames, gaps median ${g[g.length >> 1]?.toFixed(1)} p95 ${g[Math.floor(g.length * 0.95)]?.toFixed(1)} worst ${g[g.length - 1]?.toFixed(1)} ms; clientWidth ${[...new Set(L.map((x) => x[8]))].join("/")}; page moved while held: ${Math.max(...L.filter((x) => x[3] < -0.02).map((x) => x[7]), 0)}`);
  let T = 0, say = [], step = 0;
  for (const x of L) { T += x[0]; if (T >= step) { step += 300; say.push(`${(T / 1000).toFixed(2)}s ${x[2]} a=${x[1]?.toFixed(1) ?? "-"} t=${x[3].toFixed(2)} P=${x[4].toFixed(3)} Ps=${x[5].toFixed(3)} w=${x[6].toFixed(2)}`); } }
  console.log(say.join("\n"));
}
console.log(errs.length ? "ERRORS " + [...new Set(errs)].join(" | ") : "no errors");
await b.close();
