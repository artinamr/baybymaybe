// The first look in a fresh Firefox: does the picture change after it says it stands? Fields 32 x 18, several times, against the last.
import puppeteer from "file:///C:/Nerodyn/wt/story/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
const [, , base = "http://127.0.0.1:3151", P = "2.06", codec = "av1", browser = "firefox"] = process.argv;
const ff = browser === "firefox";
const b = await puppeteer.launch({ browser, executablePath: ff ? "C:/Nerodyn/tools/browsers/firefox/win64-stable_162.0.2/core/firefox.exe" : "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, args: ff ? [] : ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"], defaultViewport: { width: 1440, height: 810 } });
const enough = setTimeout(async () => { console.log("time's up"); await b.close(); process.exit(1); }, 100000);
for (let k = 0; k < 2; k++) {
  const p = await b.newPage();
  p.on("pageerror", (e) => console.log("PAGE ERROR", e.message));
  await p.goto(`${base}/story/?at=${P}&freeze=1&hud=0&set=full&codec=${codec}`, { waitUntil: "domcontentloaded" });
  await p.waitForFunction(() => { const s = window.__story?.state(); return s && ["film", "still"].includes(s.kind) && !s.fading && Math.abs(s.shown - s.wanted) < 0.1 && window.__story.frames() > 20; }, { timeout: 40000, polling: 60 }).catch(() => console.log("not there"));
  const looks = [];
  for (const wait of [0, 300, 600, 1000, 2000, 3000]) {
    await new Promise((r) => setTimeout(r, wait));
    looks.push(await p.evaluate(() => {
      const { player } = window.__story, c = player.context.canvas, [W, H] = [c.width, c.height], px = player.read(0, 0, W, H), out = [];
      for (let j = 0; j < 18; j++) for (let i = 0; i < 32; i++) {
        const s = [0, 0, 0]; let n = 0;
        for (let y = Math.round((j * H) / 18); y < Math.round(((j + 1) * H) / 18); y += 3) for (let x = Math.round((i * W) / 32); x < Math.round(((i + 1) * W) / 32); x += 3, n++) for (let q = 0; q < 3; q++) s[q] += px[(y * W + x) * 4 + q];
        out.push(...s.map((v) => v / n));
      }
      const s = window.__story.state();
      const small = {};
      for (const [k, v] of Object.entries(s)) if (["number", "string", "boolean"].includes(typeof v)) small[k] = typeof v === "number" ? +v.toFixed(3) : v;
      return { out, s: small, lamp: JSON.stringify(s.lamp), at: performance.now(), n: window.__story.frames() };
    }));
  }
  const last = looks.at(-1);
  for (const l of looks) {
    const d = l.out.map((v, i) => v - last.out[i]);
    const m = d.reduce((a, v, i) => (Math.abs(v) > Math.abs(d[a]) ? i : a), 0);
    const changed = Object.keys(l.s).filter((q) => l.s[q] !== last.s[q]).map((q) => `${q} ${l.s[q]}>${last.s[q]}`);
    console.log(`page ${k}, at ${l.at.toFixed(0)} ms, frame ${l.n}: most ${d[m].toFixed(1)} at field ${Math.floor(m / 3) % 32}, ${Math.floor(m / 96)}; average ${(d.reduce((a, v) => a + Math.abs(v), 0) / d.length).toFixed(2)}; lamp ${l.lamp}; ${changed.join(", ")}`);
  }
  console.log(JSON.stringify(last.s));
  await p.close();
}
clearTimeout(enough);
await b.close();
process.exit(0);
