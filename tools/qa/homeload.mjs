// A/B benchmark of the HOME page's load on the real GPU: interleaved runs of
// two builds, each run on a FRESH Chrome profile (cold HTTP cache and cold GPU
// shader cache = a first visit), then a second load in the same profile (warm
// shader cache = a return visit).
//
// usage: node tools/qa/homeload.mjs <baseA> <baseB> [rounds=3] [fast|mobile] [path=/]
//   fast   = 1440x900 desktop, no throttling
//   mobile = 412x823 phone, 150 ms RTT, 1.6 Mbps, CPU x4 (like tools/qa/vitals.mjs)
// Prints a table of medians (A, B, B-A) and writes every run as JSON if OUT= is set.
// Serve both builds with tools/qa/serve.mjs (gzip, like GitHub Pages). Timings
// are noisy on a shared machine: report the medians with every run's spread.
// When other sessions share the machine, run it through the slot runner:
//   node tools/qa/slot.mjs node tools/qa/homeload.mjs ...
// (Round 30's copy lived in C:/Nerodyn/wt/bin; this one is the same script.)
import puppeteer from "file:///C:/Nerodyn/baybymaybe/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const [, , A, B, roundsArg = "3", prof = "fast", pagePath = "/"] = process.argv;
if (!A || !B) throw new Error("usage: homeload.mjs <baseA> <baseB> [rounds] [fast|mobile] [path]");
const rounds = +roundsArg;
const mobile = prof === "mobile";

async function once(base, browser, label) {
  const page = await browser.newPage();
  if (mobile) await page.setViewport({ width: 412, height: 823, deviceScaleFactor: 1.75, isMobile: true, hasTouch: true });
  else await page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 1 });
  const cdp = await page.createCDPSession();
  await cdp.send("Network.enable");
  if (mobile) {
    await cdp.send("Network.emulateNetworkConditions", { offline: false, latency: 150, downloadThroughput: (1.6 * 1024 * 1024) / 8, uploadThroughput: (750 * 1024) / 8 });
    await cdp.send("Emulation.setCPUThrottlingRate", { rate: 4 });
  }
  const bytes = {};
  const types = new Map();
  let requests = 0;
  cdp.on("Network.responseReceived", (e) => types.set(e.requestId, e.type));
  cdp.on("Network.loadingFinished", (e) => {
    const t = types.get(e.requestId) || "Other";
    bytes[t] = (bytes[t] || 0) + e.encodedDataLength;
    requests++;
  });
  const errs = [];
  page.on("pageerror", (e) => errs.push(e.message));
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 200)); });
  await page.evaluateOnNewDocument(() => {
    const v = (window.__hl = { fcp: 0, lcp: 0, cls: 0, tbt: 0, longest: 0, longtasks: 0, run: 0, done: 0 });
    new PerformanceObserver((l) => { for (const e of l.getEntries()) if (e.name === "first-contentful-paint") v.fcp = e.startTime; }).observe({ type: "paint", buffered: true });
    new PerformanceObserver((l) => { for (const e of l.getEntries()) v.lcp = e.startTime; }).observe({ type: "largest-contentful-paint", buffered: true });
    new PerformanceObserver((l) => { for (const e of l.getEntries()) if (!e.hadRecentInput) v.cls += e.value; }).observe({ type: "layout-shift", buffered: true });
    new PerformanceObserver((l) => {
      for (const e of l.getEntries()) {
        if (v.done) continue;
        v.longtasks++;
        v.tbt += Math.max(0, e.duration - 50);
        v.longest = Math.max(v.longest, e.duration);
      }
    }).observe({ type: "longtask", buffered: true });
    const watch = () => {
      const s = document.documentElement.dataset.intro;
      if (s === "run" && !v.run) v.run = performance.now();
      if (s === "done" && !v.done) { v.done = performance.now(); if (!v.run) v.run = v.done; }
    };
    const attach = () => {
      if (!document.documentElement) return setTimeout(attach, 0);
      new MutationObserver(watch).observe(document.documentElement, { attributes: true, attributeFilter: ["data-intro"] });
      watch();
    };
    attach();
  });
  await page.goto(base + pagePath, { waitUntil: "load", timeout: 180000 });
  await page.waitForFunction(() => window.__hl && window.__hl.done > 0, { timeout: mobile ? 150000 : 60000 }).catch(() => errs.push("intro never done"));
  await page.waitForFunction(() => performance.getEntriesByName("nd:lens").length > 0, { timeout: 20000 }).catch(() => {});
  await new Promise((r) => setTimeout(r, 500));
  const r = await page.evaluate(() => {
    const nav = performance.getEntriesByType("navigation")[0];
    const marks = {};
    for (const m of performance.getEntriesByType("mark")) if (m.name.startsWith("nd:")) marks[m.name] = m.startTime;
    return { ...window.__hl, dcl: nav.domContentLoadedEventEnd, load: nav.loadEventEnd, marks, heap: performance.memory ? performance.memory.usedJSHeapSize : 0 };
  });
  await page.close();
  const total = Object.values(bytes).reduce((a, b) => a + b, 0);
  return { label, ...r, bytes, total, requests, errs };
}

const runs = [];
for (let i = 0; i < rounds; i++) {
  const order = i % 2 ? [["B", B], ["A", A]] : [["A", A], ["B", B]];
  for (const [name, base] of order) {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), "nd-homeload-"));
    const browser = await puppeteer.launch({
      executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe",
      headless: true,
      userDataDir: dir,
      args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", mobile ? "--window-size=412,823" : "--window-size=1440,900"],
    });
    const cold = await once(base, browser, name + " cold");
    const warm = await once(base, browser, name + " warm");
    await browser.close();
    try { fs.rmSync(dir, { recursive: true, force: true }); } catch {}
    runs.push({ build: name, kind: "cold", ...cold }, { build: name, kind: "warm", ...warm });
    console.error(`round ${i + 1} ${name}: cold run ${Math.round(cold.run)} done ${Math.round(cold.done)} | warm run ${Math.round(warm.run)}${cold.errs.length ? " ERR " + cold.errs.join(" | ") : ""}`);
  }
}

const med = (xs) => { const s = xs.filter((x) => Number.isFinite(x)).sort((a, b) => a - b); if (!s.length) return NaN; const m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };
const metrics = [
  ["fcp", (r) => r.fcp], ["lcp", (r) => r.lcp], ["loader gone (intro run)", (r) => r.run], ["intro done", (r) => r.done],
  ["nd:start", (r) => r.marks["nd:start"]], ["nd:gl", (r) => r.marks["nd:gl"]], ["nd:env", (r) => r.marks["nd:env"]],
  ["nd:compiled", (r) => r.marks["nd:compiled"]], ["nd:full", (r) => r.marks["nd:full"]], ["nd:lens", (r) => r.marks["nd:lens"]],
  ["dcl", (r) => r.dcl], ["load", (r) => r.load], ["TBT to done", (r) => r.tbt], ["longest task", (r) => r.longest], ["long tasks", (r) => r.longtasks],
  ["cls x1000", (r) => r.cls * 1000], ["JS heap MB", (r) => r.heap / 1e6], ["requests", (r) => r.requests],
  ["bytes total KB", (r) => r.total / 1024], ["bytes Script KB", (r) => (r.bytes.Script || 0) / 1024], ["bytes Stylesheet KB", (r) => (r.bytes.Stylesheet || 0) / 1024],
  ["bytes Font KB", (r) => (r.bytes.Font || 0) / 1024], ["bytes Image KB", (r) => (r.bytes.Image || 0) / 1024], ["bytes Document KB", (r) => (r.bytes.Document || 0) / 1024],
  ["bytes Fetch/XHR/Other KB", (r) => ((r.bytes.Fetch || 0) + (r.bytes.XHR || 0) + (r.bytes.Other || 0)) / 1024],
];
for (const kind of ["cold", "warm"]) {
  console.log(`\n== ${kind} (${prof}, ${rounds} rounds, medians; times in ms) ==`);
  console.log("metric".padEnd(28) + "A".padStart(10) + "B".padStart(10) + "B-A".padStart(10));
  for (const [name, f] of metrics) {
    const a = med(runs.filter((r) => r.build === "A" && r.kind === kind).map(f));
    const b = med(runs.filter((r) => r.build === "B" && r.kind === kind).map(f));
    console.log(name.padEnd(28) + a.toFixed(0).padStart(10) + b.toFixed(0).padStart(10) + (b - a).toFixed(0).padStart(10));
  }
}
const errs = runs.flatMap((r) => r.errs.map((e) => r.label + ": " + e));
console.log("\nerrors: " + (errs.length ? [...new Set(errs)].slice(0, 10).join(" | ") : "none"));
if (process.env.OUT) fs.writeFileSync(process.env.OUT, JSON.stringify(runs, null, 1));
