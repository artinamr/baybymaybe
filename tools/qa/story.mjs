// The story (/story/), used: the door, the film starting, scroll, settling on a
// composed frame, the keys, a part's label on hover, play and pause, the last words
// waiting for the paper; then a film that can't be had, "Rather read it?", reduced
// motion, and the transcript in the HTML. PASS/FAIL per check; exits 1 on a FAIL.
// (The picture itself, frame by frame, is tools/qa/film-player.mjs.)
// usage: node tools/qa/story.mjs <base> [part]   (serve a plain build of out/ first)
//   part: 1 the film, used · 2 no film to be had · 3 reading, reduced motion, the HTML (default: all three;
//   they don't depend on each other, so they can run side by side)
// The browser: CHROME=<path>; on Windows the real GPU (ANGLE/D3D11), elsewhere
// SwiftShader (slow: the film draws about a frame a second, so allow minutes).
import puppeteer from "puppeteer-core";

const B = process.argv[2] || "http://127.0.0.1:3100";
const only = process.argv[3];
const win = process.platform === "win32";
const CHROME = process.env.CHROME || (win ? "C:/Program Files/Google/Chrome/Application/chrome.exe" : "/opt/pw-browsers/chromium");
const GL = win ? ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"] : ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let fails = 0;
const ok = (c, m) => {
  if (!c) fails++;
  console.log(c ? "PASS" : "FAIL", m);
};
const launch = (extra = []) => puppeteer.launch({ executablePath: CHROME, headless: true, protocolTimeout: 600000, args: ["--no-sandbox", ...extra] });
const watch = (page, errs) => {
  page.on("pageerror", (e) => errs.push("pageerror: " + e.message.slice(0, 300)));
  page.on("console", (m) => {
    if (m.type() === "error" && !/webpack-hmr|WebSocket|favicon/.test(m.text())) errs.push("console: " + m.text().slice(0, 300));
  });
};

// 1. The film, used.
if (!only || only === "1") {
  const browser = await launch(GL);
  const page = await browser.newPage();
  const errs = [];
  watch(page, errs);
  await page.setViewport(win ? { width: 1280, height: 800 } : { width: 960, height: 600 });
  const st = () => page.evaluate(() => window.__story?.state());
  const attr = (sel, a) => page.evaluate((sel, a) => document.querySelector(sel)?.getAttribute(a) ?? null, sel, a);
  await page.goto(`${B}/story/`, { waitUntil: "domcontentloaded" });
  await page.waitForFunction(() => document.documentElement.hasAttribute("data-st"), { timeout: 60000 });
  ok((await attr("html", "data-st")) === "door", "opens on the door");
  ok((await page.$eval("h1", (e) => e.textContent.trim())) === "The quiet leak", "the door's title");
  ok((await page.$$(".st-door .st-btn")).length === 2, "two ways in: with sound, in silence");
  const t0 = Date.now();
  await page.waitForFunction(() => !!window.__story, { timeout: 300000, polling: 500 });
  console.log(`  (film ready after ${Date.now() - t0} ms)`);
  await page.click(".st-btn:not(.st-btn-pri)");
  await page.waitForFunction(() => document.documentElement.getAttribute("data-st") === "film", { timeout: 60000 });
  ok(true, "starts in silence");
  ok((await st()).sound === false, "the sound is off");

  // It opens by itself, as far as its first composed frame (film-player.mjs `opens` has the rest of it).
  await page.mouse.move(520, 300);
  const rests = (await st()).rests;
  const opened = await page.waitForFunction((P) => window.__story.way() === null && Math.abs(window.__story.state().Ps - P) < 0.01, { timeout: 40000, polling: 100 }, rests[1]).then(() => true, () => false);
  ok(opened, `it opens by itself, on its first composed frame (P ${(await st()).P.toFixed(2)} of ${rests[1]})`);
  for (let i = 0; i < 10; i++) {
    await page.mouse.wheel({ deltaY: 220 });
    await sleep(120);
  }
  await sleep(2500);
  const s1 = await st();
  ok(s1.P > rests[1] + 0.3, `the wheel moves the film (P ${s1.P.toFixed(2)})`);
  await sleep(6000);
  const s2 = await st();
  ok(rests.some((r) => Math.abs(r - s2.P) < 0.03), `left alone, it settles on a composed frame (P ${s2.P.toFixed(3)})`);

  await page.keyboard.press("ArrowDown");
  await sleep(4500);
  const s3 = await st();
  ok(s3.P > s2.P + 0.2, `the down arrow goes on to the next frame (P ${s3.P.toFixed(3)})`);

  // A resting pointer: the film slides a part under it, and no label pops up over the words.
  await page.evaluate(() => window.__story.jump(10.3));
  await sleep(3000);
  const rest = await st();
  const restTip = await page.$eval(".st-tip", (e) => e.hasAttribute("data-on"));
  ok(!restTip, `a part sliding under a resting pointer shows no label (under it: ${rest.hover ?? "nothing"})`);

  // A part of the picture, wherever the footage says there is one while the film rests: the middle of it.
  const spot = await page.evaluate(() => {
    const { reel } = window.__story;
    for (const P of window.__story.state().rests) {
      if (P < 2.5 || P > 14.5) continue;
      const at = {};
      for (let y = 0.3; y < 0.8; y += 0.04)
        for (let x = 0.55; x < 0.92; x += 0.03) {
          const part = reel.spot(reel.t(P), x, y);
          if (part) (at[part] ??= []).push([x, y]);
        }
      const [part, all] = Object.entries(at).sort((p, q) => q[1].length - p[1].length)[0] ?? [];
      if (all?.length > 6) return { P, part, at: [0, 1].map((i) => all.reduce((n, v) => n + v[i], 0) / all.length) };
    }
    return null;
  });
  if (!spot) console.log("  (this footage has no parts to point at)");
  else {
    await page.evaluate((P) => window.__story.jump(P), spot.P);
    await sleep(2500);
    const xy = await page.evaluate(([x, y]) => window.__story.player.place(x, y).map((v) => (v * innerWidth) / document.querySelector(".st-film canvas").width), spot.at);
    await page.mouse.move(...xy);
    await sleep(1500);
    const tip = await page.$eval(".st-tip", (e) => (e.hasAttribute("data-on") ? e.textContent.trim() : ""));
    ok(tip.length > 10, `hovering a part says what it is (${spot.part} at P ${spot.P}: "${tip.slice(0, 50)}…")`);
  }

  // At the window's edges the label stays in the window, and clear of the bar; and on the bar there is none.
  const edges = await page.evaluate(async () => {
    const S = window.__story;
    const raf = () => new Promise((r) => requestAnimationFrame(r));
    const found = {};
    for (const P of S.state().rests) {
      if (P < 2.5 || P > 27.5) continue;
      S.jump(P);
      for (let i = 0; i < 4; i++) await raf();
      const try_ = (name, cx, cy) => {
        const part = S.player.under({ cx, cy, has: true });
        if (part) found[name] ??= { P, part, at: [cx, cy] };
      };
      for (let k = 0.2; k < 0.8; k += 0.05) {
        try_("right", innerWidth - 8, k * innerHeight);
        try_("low", (0.45 + 0.4 * k) * innerWidth, innerHeight - 92);
      }
    }
    return found;
  });
  for (const [edge, { P, part, at }] of Object.entries(edges)) {
    await page.evaluate((P) => window.__story.jump(P), P);
    await sleep(2500);
    await page.mouse.move(at[0] - 30, at[1] - 30);
    await page.mouse.move(...at, { steps: 4 });
    await sleep(900);
    const [on, box, bar, w] = await page.evaluate(() => {
      const [e, h] = [".st-tip", ".st-hud"].map((q) => document.querySelector(q));
      const { left, top, right, bottom } = e.getBoundingClientRect();
      return [e.hasAttribute("data-on"), [left, top, right, bottom].map(Math.round), Math.round(h.getBoundingClientRect().top), innerWidth];
    });
    ok(on && box[0] >= 0 && box[1] >= 0 && box[2] <= w && box[3] <= bar, `at the window's ${edge} edge the label (${part}) stays inside, clear of the bar (${box.join(", ")}; the window is ${w} wide, the bar begins at ${bar})`);
  }
  if (Object.keys(edges).length) {
    const [x, y] = await page.$eval(".st-ticks li:nth-child(8) button", (e) => (({ x, y, width, height }) => [x + width / 2, y + height / 2])(e.getBoundingClientRect()));
    await page.mouse.move(x, y, { steps: 6 });
    await sleep(500);
    ok(!(await page.$eval(".st-tip", (e) => e.hasAttribute("data-on"))), "and on the bar there is only the bar's own");
  }

  const s35 = await st();
  await page.click(".st-play");
  await sleep(9000);
  const s4 = await st();
  ok(s4.playing && s4.P > s35.P + 0.1, `play runs the film (P ${s35.P.toFixed(2)} to ${s4.P.toFixed(2)})`);
  await page.keyboard.press("k");
  await sleep(600);
  ok((await st()).playing === false, "K pauses it");

  // The last picture stands alone; the page's last words come when it has turned to paper.
  const said = () => page.$eval(".st-end-in", (e) => Number(getComputedStyle(e).opacity));
  await page.evaluate(() => window.__story.jump(29));
  await sleep(1200);
  ok((await said()) === 0 && (await attr("html", "data-st-paper")) === null, "the last picture has no words on it");
  await page.keyboard.press("End");
  await sleep(4500);
  ok((await attr("html", "data-st-paper")) !== null && (await said()) === 1, "the end turns to paper, and the offer is on it");
  ok((await page.$eval(".st-end h2", (e) => e.textContent)).includes("Find your leaks"), "it ends on the offer");
  ok(errs.length === 0, `no errors${errs.length ? ": " + errs.slice(0, 3).join(" | ") : ""}`);
  await browser.close();
}

// 2. No film to be had: it says so, and the story is there to read.
if (!only || only === "2") {
  const browser = await launch(GL);
  const page = await browser.newPage();
  const errs = [];
  page.on("pageerror", (e) => errs.push(e.message));
  await page.setViewport({ width: 1280, height: 800 });
  await page.setRequestInterception(true);
  page.on("request", (r) => (r.url().includes("/story/film.json") ? r.abort() : r.continue()));
  await page.goto(`${B}/story/`, { waitUntil: "networkidle0", timeout: 120000 });
  await sleep(1500);
  const r = await page.evaluate(() => ({ st: document.documentElement.getAttribute("data-st"), sorry: !!document.querySelector(".st-door-sorry"), tr: !!document.getElementById("transcript") }));
  ok(r.st === "nofilm" && r.sorry && r.tr, `no film: a plain message and the transcript (${JSON.stringify(r)})`);
  ok(errs.length === 0, `no film: no errors${errs.length ? ": " + errs[0] : ""}`);
  await browser.close();
}

// 3. "Rather read it?", reduced motion, and the words in the HTML.
if (!only || only === "3") {
  const browser = await launch(GL);
  const page = await browser.newPage();
  const errs = [];
  watch(page, errs);
  await page.setViewport({ width: 1280, height: 800 });
  await page.emulateMediaFeatures([{ name: "prefers-reduced-motion", value: "reduce" }]);
  await page.goto(`${B}/story/`, { waitUntil: "domcontentloaded" });
  // (Hydrated: the page has said which phase it is in.)
  await page.waitForFunction(() => document.documentElement.hasAttribute("data-st") && !!document.querySelector(".st-door-read"), { timeout: 60000 });
  ok((await page.evaluate(() => document.documentElement.hasAttribute("data-reduced"))) === true, "reduced motion is honoured");
  await sleep(1200);
  await page.click(".st-door-read");
  await sleep(1500);
  const r = await page.evaluate(() => ({ st: document.documentElement.getAttribute("data-st"), top: Math.round(document.getElementById("transcript").getBoundingClientRect().top) }));
  ok(r.st === "read" && Math.abs(r.top) < 200, `"Rather read it?" goes to the words (${JSON.stringify(r)})`);
  ok(errs.length === 0, `reading: no errors${errs.length ? ": " + errs[0] : ""}`);
  await browser.close();

  const html = await (await fetch(`${B}/story/`)).text();
  const h3 = (html.match(/<h3/g) || []).length;
  ok(h3 >= 12, `the transcript is in the HTML (${h3} chapter headings)`);
  ok(html.includes("blog.google/products/admanager/the-need-for-mobile-speed"), "the cited source is in the HTML");
  ok(!/\u2014/.test(html.replace(/<script[\s\S]*?<\/script>/g, "")), "no em dashes in what a reader sees");
}

console.log(fails ? `${fails} FAILED` : "all passed");
process.exit(fails ? 1 : 0);
