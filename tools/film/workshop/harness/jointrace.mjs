// jointrace.mjs <base> [cpu]: what the page's thread does where the way in ends and the scroll takes the film over (from 0.5 s before it to 1.2 s after)
import { createRequire } from "node:module";
const require = createRequire("C:/Nerodyn/wt/story/package.json");
const puppeteer = require("puppeteer-core");
const [, , base, cpu = "1"] = process.argv;
const b = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, protocolTimeout: 100000, args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"], defaultViewport: { width: 1440, height: 810 } });
try {
  const p = await b.newPage();
  await p.evaluateOnNewDocument(() => { window.__gaps = []; let l = 0; const f = (n) => { if (l && n - l > 25) __gaps.push([n, n - l]); l = n; requestAnimationFrame(f); }; requestAnimationFrame(f); });
  await p.emulateCPUThrottling(+cpu);
  await p.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
  await p.waitForFunction(() => window.__story, { timeout: 60000 });
  await new Promise((x) => setTimeout(x, 3500));
  await p.evaluate(() => [...document.querySelectorAll(".st-btn")].pop().click());
  await p.waitForFunction(() => window.__story.state().t > -0.9, { timeout: 30000, polling: 30 });
  const cdp = await p.createCDPSession();
  const events = [];
  cdp.on("Tracing.dataCollected", (e) => events.push(...e.value));
  await cdp.send("Tracing.start", { transferMode: "ReportEvents", traceConfig: { includedCategories: ["devtools.timeline", "disabled-by-default-devtools.timeline", "blink.user_timing", "toplevel"] } });
  await p.evaluate(() => {
    const raf = (n) => { if (window.__story.way() === null) { performance.mark("JOIN"); window.__join = n; } else requestAnimationFrame(raf); };
    requestAnimationFrame(raf);
  });
  await p.waitForFunction(() => window.__join && performance.now() - window.__join > 1300, { timeout: 30000, polling: 60 });
  const done = new Promise((r) => cdp.once("Tracing.tracingComplete", r));
  await cdp.send("Tracing.end");
  await done;
  console.log("gaps from the join on:", (await p.evaluate(() => __gaps.filter((g) => g[0] > __join - 400 && g[0] < __join + 1300).map((g) => `${g[1].toFixed(0)}@${(g[0] - __join).toFixed(0)}`))).join(" "));
  const join = events.find((e) => e.name === "JOIN");
  const main = events.filter((e) => e.pid === join.pid && e.tid === join.tid && e.ph === "X").sort((a, b) => a.ts - b.ts);
  const at = (ts) => ((ts - join.ts) / 1000).toFixed(0);
  const tasks = main.filter((e) => /RunTask/.test(e.name) && e.dur > 14000 * (+cpu > 1 ? 1.6 : 1) && e.ts > join.ts - 450000);
  const seen = new Set();
  for (const T of tasks) {
    if (seen.has(T.ts)) continue; seen.add(T.ts);
    console.log(`\nTASK at ${at(T.ts)} ms: ${(T.dur / 1000).toFixed(0)} ms`);
    const inside = main.filter((e) => e.ts >= T.ts && e.ts + e.dur <= T.ts + T.dur && e !== T && e.dur > 1500);
    const lines = [];
    const stack = [];
    for (const e of inside) {
      while (stack.length && e.ts >= stack.at(-1).ts + stack.at(-1).dur) stack.pop();
      const d = e.args?.data ?? {};
      const n = e.args?.elementCount ?? e.args?.beginData?.dirtyObjects ?? d.elementCount;
      if (lines.length < 30) lines.push("  ".repeat(stack.length + 1) + `${e.name}${d.type ? " " + d.type : ""}${d.functionName ? " " + d.functionName : ""}${n !== undefined ? ` (${n} elements${e.args?.beginData ? ` of ${e.args.beginData.totalObjects}, partial ${e.args.beginData.partialLayout}` : ""})` : ""} ${(e.dur / 1000).toFixed(1)}`);
      stack.push(e);
    }
    console.log(lines.join("\n"));
  }
  const sum = {};
  for (const e of main) if (e.ts > join.ts - 100000 && e.ts < join.ts + 600000 && /^(UpdateLayoutTree|Layout|Paint|PrePaint|Layerize|Commit|FunctionCall|FireAnimationFrame|HitTest|ScrollLayer|UpdateLayer)$/.test(e.name)) sum[e.name] = (sum[e.name] ?? 0) + e.dur / 1000;
  console.log("\nin the 0.7 s round it (ms):", JSON.stringify(Object.fromEntries(Object.entries(sum).map(([k, v]) => [k, +v.toFixed(1)]))));
} finally { await b.close(); }
