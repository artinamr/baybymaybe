// Where the home page's layout shift comes from, on homeload's mobile profile
// (412x823 @1.75, 150 ms RTT, 1.6 Mbps, CPU x4), cold then warm, A and B alternating.
//   node tools/qa/homecls.mjs <baseA> <baseB> [rounds=2]
// Prints every layout-shift entry (time, value, recent input) with its sources.
// (Round 30's review: every shift was #stage-frame's intro animation.)
import puppeteer from "file:///C:/Nerodyn/baybymaybe/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const [, , A, B, rounds = "2"] = process.argv;

async function once(base, browser, label) {
  const page = await browser.newPage();
  await page.setViewport({ width: 412, height: 823, deviceScaleFactor: 1.75, isMobile: true, hasTouch: true });
  const cdp = await page.createCDPSession();
  await cdp.send("Network.enable");
  await cdp.send("Network.emulateNetworkConditions", { offline: false, latency: 150, downloadThroughput: (1.6 * 1024 * 1024) / 8, uploadThroughput: (750 * 1024) / 8 });
  await cdp.send("Emulation.setCPUThrottlingRate", { rate: 4 });
  await page.evaluateOnNewDocument(() => {
    const v = (window.__cls = { shifts: [], run: 0, done: 0 });
    const desc = (n) => {
      if (!n || !n.nodeType) return "?";
      if (n.nodeType !== 1) return n.parentElement ? desc(n.parentElement) + ">#text" : "#text";
      const id = n.id ? "#" + n.id : "";
      const cls = typeof n.className === "string" && n.className ? "." + n.className.trim().split(/\s+/).slice(0, 3).join(".") : "";
      return n.tagName.toLowerCase() + id + cls;
    };
    const r = (x) => `${Math.round(x.x)},${Math.round(x.y)} ${Math.round(x.width)}x${Math.round(x.height)}`;
    new PerformanceObserver((l) => {
      for (const e of l.getEntries())
        v.shifts.push({ t: Math.round(e.startTime), val: e.value, input: e.hadRecentInput, src: (e.sources || []).map((s) => `${desc(s.node)} ${r(s.previousRect)} -> ${r(s.currentRect)}`) });
    }).observe({ type: "layout-shift", buffered: true });
    const watch = () => {
      const s = document.documentElement.dataset.intro;
      if (s === "run" && !v.run) v.run = Math.round(performance.now());
      if (s === "done" && !v.done) v.done = Math.round(performance.now());
    };
    const attach = () => {
      if (!document.documentElement) return setTimeout(attach, 0);
      new MutationObserver(watch).observe(document.documentElement, { attributes: true, attributeFilter: ["data-intro"] });
      watch();
    };
    attach();
  });
  await page.goto(base + "/", { waitUntil: "load", timeout: 180000 });
  await page.waitForFunction(() => window.__cls && window.__cls.done > 0, { timeout: 150000 }).catch(() => {});
  await page.waitForFunction(() => performance.getEntriesByName("nd:lens").length > 0, { timeout: 20000 }).catch(() => {});
  await new Promise((r) => setTimeout(r, 1500));
  const v = await page.evaluate(() => window.__cls);
  await page.close();
  const total = v.shifts.filter((s) => !s.input).reduce((a, s) => a + s.val, 0);
  console.log(`\n== ${label}: total ${(total * 1000).toFixed(0)} (x1000), intro run ${v.run}, done ${v.done}, ${v.shifts.length} entries`);
  for (const s of v.shifts) console.log(`  ${String(s.t).padStart(6)} ms  ${(s.val * 1000).toFixed(1).padStart(6)}${s.input ? " (input)" : ""}  ${s.src.join(" | ")}`);
}

for (let i = 0; i < +rounds; i++) {
  const order = i % 2 ? [["B", B], ["A", A]] : [["A", A], ["B", B]];
  for (const [name, base] of order) {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), "nd-cls-"));
    const browser = await puppeteer.launch({
      executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe",
      headless: true,
      userDataDir: dir,
      args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", "--window-size=412,823"],
    });
    await once(base, browser, `round ${i + 1} ${name} cold`);
    await once(base, browser, `round ${i + 1} ${name} warm`);
    await browser.close();
    try { fs.rmSync(dir, { recursive: true, force: true }); } catch {}
  }
}
