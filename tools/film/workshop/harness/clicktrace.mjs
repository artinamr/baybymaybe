// clicktrace.mjs <base> [sound|silent] [cpu]: what the page's thread does in the first second after the click that starts the film
import { createRequire } from "node:module";
const require = createRequire("C:/Nerodyn/wt/story/package.json");
const puppeteer = require("puppeteer-core");
const [, , base, how = "sound", cpu = "4", q = ""] = process.argv;
const b = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, protocolTimeout: 100000, args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"], defaultViewport: { width: 1440, height: 810 } });
try {
  const p = await b.newPage();
  await p.evaluateOnNewDocument(() => { window.__gaps = []; let l = 0; const f = (n) => { if (l && n - l > 25) __gaps.push([n, n - l]); l = n; requestAnimationFrame(f); }; requestAnimationFrame(f); });
  await p.emulateCPUThrottling(+cpu);
  await p.goto(`${base}/story/${q}`, { waitUntil: "domcontentloaded" });
  await p.waitForFunction(() => window.__story, { timeout: 60000 });
  await new Promise((x) => setTimeout(x, 3500));
  const label = how === "sound" ? /^start with sound/i : /^start in silence/i;
  const spot = await p.evaluate((src) => {
    const re = new RegExp(src, "i");
    const el = [...document.querySelectorAll("button")].filter((e) => e.offsetParent && re.test(e.textContent));
    const e = el[0]; const r = e.getBoundingClientRect();
    return { x: r.x + r.width / 2, y: r.y + r.height / 2, all: [...document.querySelectorAll("button")].filter((e) => e.offsetParent).map((e) => e.textContent) };
  }, label.source);
  console.log("buttons:", spot.all.join(" | "));
  const cdp = await p.createCDPSession();
  const events = [];
  cdp.on("Tracing.dataCollected", (e) => events.push(...e.value));
  await cdp.send("Tracing.start", { transferMode: "ReportEvents", traceConfig: { includedCategories: ["devtools.timeline", "disabled-by-default-devtools.timeline", "disabled-by-default-v8.cpu_profiler", "v8.execute", "blink.user_timing", "toplevel", "webaudio", "disabled-by-default-webaudio.audionode", "audio"] } });
  const t0 = await p.evaluate(() => performance.now());
  await p.mouse.move(spot.x, spot.y);
  await p.mouse.down();
  await p.mouse.up();
  await new Promise((x) => setTimeout(x, 1500));
  const done = new Promise((r) => cdp.once("Tracing.tracingComplete", r));
  await cdp.send("Tracing.end");
  await done;
  console.log("gaps after the click:", (await p.evaluate((t) => __gaps.filter((g) => g[0] > t).slice(0, 14).map((g) => `${g[1].toFixed(0)}@${(g[0] - t).toFixed(0)}`), t0)).join(" "));
  // The renderer's main thread: the one with the click.
  const click = events.find((e) => e.name === "EventDispatch" && e.args?.data?.type === "click");
  const main = events.filter((e) => e.pid === click.pid && e.tid === click.tid && e.ph === "X").sort((a, b) => a.ts - b.ts);
  const at = (ts) => ((ts - click.ts) / 1000).toFixed(0);
  const tasks = main.filter((e) => /RunTask|ThreadControllerImpl::RunTask/.test(e.name) && e.dur > 12000 * (+cpu > 1 ? 1 : 0.5) && e.ts > click.ts - 50000);
  const seen = new Set();
  for (const T of tasks) {
    if (seen.has(T.ts)) continue; seen.add(T.ts);
    console.log(`\nTASK ${at(T.ts)} ms: ${(T.dur / 1000).toFixed(0)} ms`);
    const inside = main.filter((e) => e.ts >= T.ts && e.ts + e.dur <= T.ts + T.dur && e !== T && e.dur > 2500);
    const lines = [];
    const stack = [];
    for (const e of inside) {
      while (stack.length && e.ts >= stack.at(-1).ts + stack.at(-1).dur) stack.pop();
      if (lines.length < 40) lines.push("  ".repeat(stack.length + 1) + `${e.name}${e.args?.data?.type ? " " + e.args.data.type : ""}${e.args?.data?.functionName ? " " + e.args.data.functionName : ""}${e.args?.data?.url ? " " + e.args.data.url.split("/").pop().slice(0, 24) + ":" + (e.args.data.lineNumber ?? "") + ":" + (e.args.data.columnNumber ?? "") : ""} ${(e.dur / 1000).toFixed(1)}`);
      stack.push(e);
    }
    console.log(lines.join("\n"));
  }
  // The CPU profile's own view: self time per function in the first 700 ms.
  const chunks = events.filter((e) => e.name === "ProfileChunk" && e.pid === click.pid);
  const start = events.find((e) => e.name === "Profile" && e.pid === click.pid && e.tid === click.tid);
  if (start) {
    const nodes = new Map(); const self = new Map(); let ts = start.args.data.startTime;
    const mine = chunks.filter((e) => e.id === start.id);
    for (const c of mine) {
      const d = c.args.data;
      for (const n of d.cpuProfile?.nodes ?? []) nodes.set(n.id, n);
      (d.cpuProfile?.samples ?? []).forEach((s, i) => { const dt = d.timeDeltas[i]; ts += dt; if (ts > click.ts - 20000 && ts < click.ts + 700000) self.set(s, (self.get(s) ?? 0) + dt); });
    }
    // Inclusive, in the click itself and the frame after it.
    for (const [name, from, to] of [['the click', -6, 100], ['the frame after it', 100, 190]]) {
      const parent = new Map(); for (const n of nodes.values()) { if (n.parent) parent.set(n.id, n.parent); for (const c of n.children ?? []) parent.set(c, n.id); }
      const inc = new Map(); let t2 = start.args.data.startTime;
      for (const c of mine) { const d = c.args.data; (d.cpuProfile?.samples ?? []).forEach((s, i) => { const dt = d.timeDeltas[i]; t2 += dt; const x = (t2 - click.ts) / 1000; if (x < from || x > to) return; const got = new Set(); for (let n = s; n; n = parent.get(n)) { const f = nodes.get(n)?.callFrame; if (!f) break; const k = (f.functionName || '(anonymous)') + ' ' + (f.url ? f.url.split('/').pop().slice(0, 18) + ':' + f.lineNumber + ':' + f.columnNumber : ''); if (!got.has(k)) { got.add(k); inc.set(k, (inc.get(k) ?? 0) + dt); } } }); }
      console.log('\n' + name + ', with what it calls:');
      for (const [k, us] of [...inc].sort((a, b) => b[1] - a[1]).slice(0, 34)) console.log((us / 1000).toFixed(1).padStart(8) + ' ms  ' + k);
    }
    const by = new Map();
    for (const [id, us] of self) { const f = nodes.get(id)?.callFrame; if (!f) continue; const k = `${f.functionName || "(anonymous)"} ${f.url ? f.url.split("/").pop().slice(0, 18) + ":" + f.lineNumber + ":" + f.columnNumber : ""}`; by.set(k, (by.get(k) ?? 0) + us); }
    console.log("\nself time, first 0.7 s:"); 
    for (const [k, us] of [...by].sort((a, b) => b[1] - a[1]).slice(0, 26)) console.log(`${(us / 1000).toFixed(1).padStart(8)} ms  ${k}`);
  }
} finally { await b.close(); }
