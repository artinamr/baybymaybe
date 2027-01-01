// words.mjs <port> [WxH] : every card of the page as it stands on the screen, each part a picture with nothing behind it, and where its words are
import { createRequire } from "node:module"; import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
const require = createRequire("C:/Nerodyn/baybymaybe/package.json"); const pp = require("puppeteer-core");
const [port, size = "1920x1080", ...WHICH] = process.argv.slice(2),      // (names after the size: only these, the others stay as they are)
  [w, h] = size.split("x").map(Number), OUT = "C:/Nerodyn/story-film/watch/words"; mkdirSync(OUT, { recursive: true });
const MID = [["open-main", 1.95], ["open-beat", 2.43], ["website-main", 3.4], ["website-beat", 4.35], ["inbox-main", 5.9], ["inbox-beat", 7.35], ["admin-main", 8.3], ["admin-second", 9.1], ["admin-third", 9.75], ["admin-beat", 10.27], ["followup-main", 11.3], ["followup-beat", 12.55], ["you-main", 13.85], ["you-beat", 14.75], ["turn-main", 15.45], ["turn-beat", 17.85], ["new-website-main", 18.5], ["new-ai-main", 20.2], ["new-ai-beat", 21.1], ["new-platform-main", 22.7], ["new-followup-main", 24.2], ["new-followup-beat", 25.45], ["new-you-main", 26.65]];
const b = await pp.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, args: ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", "--mute-audio", "--hide-scrollbars"] });
const end = setTimeout(() => b.close(), 112000); const wait = (ms) => new Promise((r) => setTimeout(r, ms));
try {
  const pg = await b.newPage(); await pg.setViewport({ width: w, height: h });
  await pg.goto(`http://localhost:${port}/story/?at=1.95&codec=hevc&freeze=1`, { waitUntil: "domcontentloaded" });
  await pg.waitForFunction(() => window.__story?.state().kind === "film", { timeout: 30000, polling: 100 });
  await pg.evaluate(() => { const s = document.createElement("style"); s.id = "only"; document.head.append(s);
    window.only = (q) => (s.textContent = q ? `[data-take], [data-take] *:not(.st-fact) { opacity: 1 !important; transform: none !important; animation: none !important; transition: none !important } html, body { background: transparent !important } body *, body *::before, body *::after { visibility: hidden !important } ${q} { visibility: visible !important }` : ""); });
  const was = `${OUT}/words.json`, all = WHICH.length && existsSync(was) ? JSON.parse(readFileSync(was, "utf8")).cards : {};
  for (const [name, P] of MID.filter((m) => !WHICH.length || WHICH.includes(m[0]))) {
    await pg.evaluate((P) => (window.only(""), window.__story.jump(P)), P);
    const cut = name.lastIndexOf("-"), ch = name.slice(0, cut), part = name.slice(cut + 1);
    await pg.waitForFunction((ch) => document.querySelector(`.st-card[data-on][data-ch="${ch}"]`), { timeout: 8000, polling: 50 }, ch); await wait(750);
    const r = await pg.evaluate((ch) => {
      for (const a of document.getAnimations()) try { a.finish(); } catch {}
      const c = document.querySelector(`.st-card[data-on][data-ch="${ch}"]`); document.querySelectorAll("[data-take]").forEach((e) => e.removeAttribute("data-take")); c.setAttribute("data-take", "");
      const box = (e) => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; };
      const f = c.querySelector(".st-fact"), l = c.querySelector(".st-l"), t = c.querySelector(".st-t");
      return { text: t.textContent, light: document.documentElement.hasAttribute("data-st-light"), t: box(t), words: [...t.querySelectorAll(".w")].map(box), l: l && l.textContent ? box(l) : null, f: f ? box(f) : null, fact: c.hasAttribute("data-fact") };
    }, ch);
    const take = async (q, file, clip) => {
      for (let k = 0; k < 5; k++) {
        await pg.evaluate((q) => (window.only(q), new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))), q);
        const a = await pg.screenshot({ path: `${OUT}/${file}.png`, omitBackground: true, ...(clip ? { clip } : {}) });
        if (!clip || a.length > 2500) return; await wait(150);
      }
      console.log("EMPTY", file);
    };
    const around = ([x0, y0, x1, y1]) => ({ x: Math.max(0, Math.floor(x0) - 8), y: Math.max(0, Math.floor(y0) - 12) + (r.top = 0), width: Math.ceil(x1 - x0) + 24, height: Math.ceil(y1 - y0) + 30 });
    const top = await pg.evaluate(() => scrollY), at = (c) => ({ ...c, y: c.y + top }); r.P = P; r.at = {};
    await take(".st-ground, .st-ground::before, .st-ground::after", `${name}-ground`);
    r.at.t = around(r.t); await take("[data-take] .st-t, [data-take] .st-t *", `${name}-t`, at(r.at.t));
    if (r.l && !r.fact) { r.at.l = around(r.l); await take("[data-take] .st-l, [data-take] .st-l *", `${name}-l`, at(r.at.l)); }
    if (r.f) { await pg.addStyleTag({ content: "[data-take] .st-fact { opacity: 1 !important; transform: none !important; transition: none !important }" }); r.f = await pg.evaluate(() => { const q = document.querySelector("[data-take] .st-fact").getBoundingClientRect(); return [q.left, q.top, q.right, q.bottom]; }); r.at.f = around(r.f); await take("[data-take] .st-fact, [data-take] .st-fact *", `${name}-f`, at(r.at.f)); }
    all[name] = r; console.log(name, r.text.slice(0, 50), r.light ? "ink" : "paper", r.words.length, "words", r.l ? "line" : "", r.f ? "fact" : "", r.fact ? "(fact was up)" : "");
  }
  writeFileSync(`${OUT}/words.json`, JSON.stringify({ size: [w, h], cards: all }));
} finally { clearTimeout(end); await b.close().catch(() => {}); }
