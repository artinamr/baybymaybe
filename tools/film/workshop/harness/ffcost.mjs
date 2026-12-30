// What a frame costs in Firefox, asked in several ways (the browser has no clock of the card's own there).
import puppeteer from "file:///C:/Nerodyn/wt/story/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
const [, , base = "http://127.0.0.1:3147", browser = "firefox", codec = "h264"] = process.argv;
const ff = browser === "firefox";
const b = await puppeteer.launch({ browser, executablePath: ff ? "C:/Nerodyn/tools/browsers/firefox/win64-stable_162.0.2/core/firefox.exe" : "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, args: ff ? [] : ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"], defaultViewport: { width: 1440, height: 810 } });
const enough = setTimeout(async () => { console.log("time's up"); await b.close(); process.exit(1); }, 100000);
const p = await b.newPage();
p.on("pageerror", (e) => console.log("PAGE ERROR", e.message));
await p.goto(`${base}/story/?at=7.49&freeze=1&hud=0&set=full&codec=${codec}`, { waitUntil: "domcontentloaded" });
await p.waitForFunction(() => { const s = window.__story?.state(); return s && ["film", "still"].includes(s.kind) && !s.fading && window.__story.frames() > 20; }, { timeout: 40000, polling: 60 });
console.log("at the start it said", await p.evaluate(() => window.__story.state().cost));
await new Promise((r) => setTimeout(r, 3000));
console.log(await p.evaluate(async () => {
  const q = window.__story.player, pic = q.pic, gl = q.context;
  const l = { ...q.looks[q.li], mix: 0.5, lamp: 1, dust: 1, lit: null, truth: 0 };
  const t = pic.target(gl.RGBA8, 1920, 1080);
  const draw = () => pic.aside(l, q.motes, 1920, 1080, t.f);
  const beat = (ms = 12) => new Promise((r) => setTimeout(r, ms));
  const now = () => performance.now();
  const out = {};
  const own = [];
  for (let i = 0; i < 4; i++) own.push(+(await pic.cost(l, q.motes, 1920, 1080)).toFixed(2));
  out.itsOwn = own;
  const empty = [], three = [], nine = [], less = [];
  for (let i = 0; i < 8; i++) {
    for (let k = 0; k < 4; k++) draw();
    gl.flush();
    await beat();
    pic.finish();
    let a = now(); pic.finish(); let e = now() - a; empty.push(+e.toFixed(2));
    a = now(); for (let k = 0; k < 3; k++) draw(); pic.finish(); const m3 = now() - a; three.push(+(m3 / 3).toFixed(2));
    a = now(); for (let k = 0; k < 9; k++) draw(); pic.finish(); const m9 = now() - a; nine.push(+(m9 / 9).toFixed(2));
    less.push(+((m9 - m3) / 6).toFixed(2));
    await beat();
  }
  Object.assign(out, { empty, three, nine, less });
  gl.deleteFramebuffer(t.f); gl.deleteTexture(t.t);
  return JSON.stringify(out, null, 1).replace(/\n\s+(?=[\d\]])/g, " ");
}));
clearTimeout(enough);
await b.close();
process.exit(0);
