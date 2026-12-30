// How much memory Firefox holds: with an empty page, and with the film at a place, at its most and once it stands.
import puppeteer from "file:///C:/Nerodyn/wt/story/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
import { spawn } from "node:child_process";
const held = spawn("powershell", ["-NoProfile", "-Command", "while ($true) { $p = Get-Process firefox -ErrorAction SilentlyContinue; if ($p) { '{0:N0} {1}' -f (($p | Measure-Object PrivateMemorySize64 -Sum).Sum / 1MB), (($p | Sort-Object PrivateMemorySize64 -Descending | Select-Object -First 3 | ForEach-Object { [int]($_.PrivateMemorySize64 / 1MB) }) -join '+') } ; Start-Sleep -Milliseconds 150 }"]);
let log = [];
held.stdout.on("data", (d) => log.push(...`${d}`.trim().split(/\r?\n/)));
const most = () => { const v = log.map((l) => +l.split(" ")[0].replace(/[,. ]/g, "")); const m = Math.max(...v); return `at most ${m} MB, at the end ${log.at(-1)}`; };
const b = await puppeteer.launch({ browser: "firefox", executablePath: "C:/Nerodyn/tools/browsers/firefox/win64-stable_162.0.2/core/firefox.exe", headless: true, defaultViewport: { width: 1440, height: 810 } });
const end = async (c) => { held.kill(); await b.close(); process.exit(c); };
const enough = setTimeout(() => (console.log("time's up"), end(1)), 100000);
const p = await b.newPage();
await new Promise((r) => setTimeout(r, 4000));
console.log("empty:", most());
for (const [name, url] of process.argv.slice(2).map((a) => a.split("="))) {
  log = [];
  await p.goto(decodeURIComponent(url), { waitUntil: "domcontentloaded" });
  await p.waitForFunction(() => { const s = window.__story?.state(); return s && ["film", "still"].includes(s.kind) && !s.fading && Math.abs(s.shown - s.wanted) < 0.1; }, { timeout: 25000, polling: 60 }).catch(() => console.log("not there"));
  await new Promise((r) => setTimeout(r, 6000));
  const s = await p.evaluate(() => { const s = window.__story.state(); return `${s.codec}, ${s.decoded} pictures held, ${JSON.stringify(s.memory)}`; });
  console.log(`${name}: ${most()} (${s})`);
  await p.goto("about:blank");
  await new Promise((r) => setTimeout(r, 2500));
}
clearTimeout(enough);
await end(0);
