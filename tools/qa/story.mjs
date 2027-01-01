// The story (/story/), used: the door, the film starting, scroll, settling on a
// composed frame, the keys, a part's label on hover, play and pause, the last words
// waiting for the paper, the film again by the keys, and back to the top from the foot of
// the page; then a film that can't be had, "Rather read it?", reduced motion, and the
// transcript in the HTML; the whole window for the film, and the line on its bar, taken
// hold of; the start screen in windows of every size. PASS/FAIL per check; exits 1 on a FAIL.
// (The picture itself, frame by frame, is tools/qa/film-player.mjs.)
// usage: node tools/qa/story.mjs <base> [part]   (serve a plain build of out/ first)
//   part: 1 the film, used · 2 no film to be had · 3 reading, reduced motion, the HTML · 4 the window's edge, the
//   line by mouse and by keys · 5 the line under a finger · 6 the start screen, in small windows and at 400% zoom
//   (default: all; they don't depend on each other)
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
const launch = (extra = [], own = {}) => puppeteer.launch({ executablePath: CHROME, headless: true, protocolTimeout: 600000, args: ["--no-sandbox", ...extra], ...own });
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
    // (A pointer that only goes across it, as one carries the light about, meets no label. One that rests there does.)
    let met = 0;
    for (let i = 0; i < 24; i++) {
      await page.mouse.move(xy[0] + 40 * Math.sin(i / 3), xy[1] + 24 * Math.cos(i / 3));
      await sleep(40);
      met += await page.$eval(".st-tip", (e) => Number(e.hasAttribute("data-on")));
    }
    ok(!met, `no label for a pointer that moves about (${met} of 24)`);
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
  // (A button that changes its name isn't "pressed" as well: "Pause, pressed" says nothing anybody could make sense of.)
  const named = await page.evaluate(() => [document.querySelector(".st-play").getAttribute("aria-label"), document.querySelectorAll(".st-bar [aria-pressed], .st-hud [aria-pressed]").length]);
  ok(named[0] === "Pause" && !named[1], `...and its button says what a press does now ("${named[0]}", and ${named[1]} controls that say "pressed" too)`);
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

  // Watched again, by the keys: it starts over, nothing of the page's end is left on it, and Space is the film's again.
  const lies = () => page.evaluate(() => (({ opacity }, { backgroundColor }) => Number(opacity) > 0.01 || !/, 0\)$|transparent/.test(backgroundColor))(getComputedStyle(document.querySelector(".st-end-in")), getComputedStyle(document.querySelector(".st-end"))));
  await page.focus(".st-again");
  await page.keyboard.press("Enter");
  await sleep(2600);
  const s5 = await st();
  const where = await page.evaluate(() => document.activeElement?.closest(".st-hud, .st-end, .site-foot, .st-tr")?.className ?? document.activeElement?.tagName);
  ok(s5.playing && s5.Ps > 0.05 && s5.Ps < 2 && where === "st-hud", `"Watch it again" with Enter: it plays from the start (P ${s5.Ps.toFixed(2)}), and the focus is with the film's controls (${where})`);
  ok(!(await lies()), "...and the page's last words lie nowhere over it");
  // (It coasts to a stand, over a second.)
  await page.keyboard.press("Space");
  await sleep(1300);
  const s6 = await st();
  await sleep(900);
  const s7 = await st();
  ok(!s6.playing && s6.Ps >= s5.Ps && s6.Ps < s5.Ps + 0.3 && Math.abs(s7.Ps - s6.Ps) < 0.005, `...and Space stops it where it is, as ever (P ${s6.Ps.toFixed(3)}, then ${s7.Ps.toFixed(3)})`);
  // From the foot of the page back to the top, by the words there and by the mark in the signature: there, and at once.
  for (const [sel, name] of [[".sf-bar-top", '"Back to the top"'], [".sf-sig-mark", "the mark at the foot"]]) {
    await page.evaluate(() => window.__story.jump(29.6));
    await sleep(900);
    await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
    await sleep(900);
    await page.focus(sel);
    await page.keyboard.press("Enter");
    const t1 = Date.now();
    const top = await page.waitForFunction(() => scrollY < 2 && window.__story.state().Ps < 0.01, { timeout: 5000, polling: 30 }).then(() => Date.now() - t1, () => null);
    await sleep(1500);
    const s8 = await st();
    ok(top !== null && s8.Ps < 0.02 && !(await lies()), `${name} leads to the top (${top === null ? "never" : `${top} ms`}; P ${s8.Ps.toFixed(2)} a while later), and the page's end lies nowhere over it`);
  }
  ok(errs.length === 0, `no errors${errs.length ? ": " + errs.slice(0, 3).join(" | ") : ""}`);
  await browser.close();
}

// 2. No film to be had: it says so, and the story is there to read.
if (!only || only === "2") {
  const browser = await launch(GL);
  // (What the film is made of isn't there; it doesn't come for some seconds; it never comes.)
  for (const [name, gone] of [["there is no film", 0], ["the line is gone for 6 s", 6], ["the line is gone", Infinity]]) {
    const page = await browser.newPage();
    const errs = [];
    page.on("pageerror", (e) => errs.push(e.message));
    await page.setViewport({ width: 1280, height: 800 });
    await page.setRequestInterception(true);
    let from = 0;
    page.on("request", (r) => {
      if (!r.url().includes("/story/film.json")) return r.continue();
      from ||= Date.now();
      return !gone ? r.respond({ status: 404, body: "" }) : Date.now() - from < gone * 1000 ? r.abort("internetdisconnected") : r.continue();
    });
    await page.goto(`${B}/story/`, { waitUntil: "domcontentloaded", timeout: 120000 });
    await page.waitForFunction(() => window.__story || document.documentElement.dataset.st === "nofilm", { timeout: 60000, polling: 100 });
    const s = (Date.now() - from) / 1000;
    const r = await page.evaluate(() => ({ st: document.documentElement.getAttribute("data-st"), sorry: !!document.querySelector(".st-door-sorry"), tr: !!document.getElementById("transcript") }));
    if (gone === 6) ok(r.st === "door" && !r.sorry && s < 13, `${name}: the film is ready ${(s - gone).toFixed(1)} s after it is back (${JSON.stringify(r)})`);
    else ok(r.st === "nofilm" && r.sorry && r.tr && (gone ? s > 18 && s < 28 : s < 4), `${name}: a plain message and the transcript, after ${s.toFixed(1)} s (${JSON.stringify(r)})`);
    ok(errs.length === 0, `${name}: no errors${errs.length ? ": " + errs[0] : ""}`);
    await page.close();
  }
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
  // (It is a page like any other now, so it has what a page is scrolled by.)
  const bar = await page.evaluate(() => [getComputedStyle(document.documentElement).scrollbarWidth, getComputedStyle(document.documentElement, "::-webkit-scrollbar").display]);
  ok(bar[0] === "auto" && bar[1] !== "none", `reading, the page has its scrollbar (${bar.join(", ")})`);
  ok(errs.length === 0, `reading: no errors${errs.length ? ": " + errs[0] : ""}`);
  await browser.close();

  const html = await (await fetch(`${B}/story/`)).text();
  const h3 = (html.match(/<h3/g) || []).length;
  ok(h3 >= 12, `the transcript is in the HTML (${h3} chapter headings)`);
  ok(html.includes("blog.google/products/admanager/the-need-for-mobile-speed"), "the cited source is in the HTML");
  ok(!/\u2014/.test(html.replace(/<script[\s\S]*?<\/script>/g, "")), "no em dashes in what a reader sees");
}

/** The line on the bar: where P is on it, and what it says. */
const LEN = 29.6;
const lineOf = (page) => page.$eval(".st-prog", (e) => (({ x, y, width, height }) => ({ x, y: y + height / 2, w: width }))(e.getBoundingClientRect()));
const slider = (page) => page.$eval(".st-seek", (e) => ({ value: Number(e.value), says: e.getAttribute("aria-valuetext"), label: e.getAttribute("aria-label"), role: e.computedRole ?? e.type }));
const landed = (page, P, ms = 8000) =>
  page.waitForFunction((P) => (({ Ps, kind, fading }) => Math.abs(Ps - P) < 0.012 && kind === "film" && !fading)(window.__story.state()), { timeout: ms, polling: 50 }, P).then(() => true, () => false);

// 4. The film has the whole window: no bar to scroll by, no place kept for one. The line on the film's own bar does what that did.
if (!only || only === "4") {
  // (As a visitor's browser has it: the tests' own habit is to hide every scrollbar.)
  const browser = await launch(GL, { ignoreDefaultArgs: ["--hide-scrollbars"] });
  for (const [w, h] of win ? [[1440, 900], [1920, 1080]] : [[960, 600]]) {
    const page = await browser.newPage();
    const errs = [];
    watch(page, errs);
    await page.setViewport({ width: w, height: h });
    const st = () => page.evaluate(() => window.__story.state());
    await page.goto(`${B}/story/`, { waitUntil: "domcontentloaded" });
    await page.waitForFunction(() => window.__story?.state().kind !== undefined && document.documentElement.hasAttribute("data-st-lit"), { timeout: 120000 });
    const seen = {};
    const look = async (where) => {
      seen[where] = await page.evaluate(() => {
        const box = (q) => ((r) => r && [r.left, r.right].map((v) => +v.toFixed(2)))(document.querySelector(q)?.getBoundingClientRect());
        return { room: document.documentElement.clientWidth, needs: document.documentElement.scrollWidth, picture: box(".st-film canvas"), name: box(".st-brand"), back: box(".st-back"), words: box(".st-end-in") };
      });
    };
    await look("the door");
    // (The keys find what can be seen, and nothing behind it.)
    const met = [];
    for (let i = 0; i < 12; i++) {
      await page.keyboard.press("Tab");
      met.push(
        await page.evaluate(() => {
          const e = document.activeElement;
          if (!e || e === document.body) return "none";
          const place = e.closest(".st-door, .st-bar, .st-hud, .st-end, #transcript, .site-foot");
          return place ? place.className.split(" ")[0] || place.id : e.className || e.tagName;
        })
      );
    }
    ok(met.includes("st-door") && !met.some((m) => ["st-hud", "st-end", "st-tr", "site-foot"].includes(m)), `${w} x ${h}: at the door the keys find what is seen there, and nothing behind it (${[...new Set(met)].join(", ")})`);
    await page.click(".st-btn:not(.st-btn-pri)");
    await page.waitForFunction(() => window.__story.way() === null, { timeout: 40000 });
    await sleep(1500);
    await look("the film");
    await page.evaluate((P) => window.__story.jump(P), LEN);
    await sleep(1800);
    await look("the end");
    await page.evaluate(() => document.getElementById("transcript").scrollIntoView());
    await sleep(700);
    await look("the written version");
    await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
    await sleep(700);
    await look("the foot of the page");
    const all = Object.entries(seen);
    const bad = all.filter(([, s]) => s.room !== w || s.needs > w || (s.picture && (s.picture[0] !== 0 || s.picture[1] !== w)));
    ok(!bad.length, `${w} x ${h}: the picture reaches both edges of the window, and nothing is wider${bad.length ? ": " + JSON.stringify(bad) : ""}`);
    const still = ["name", "back", "words"].every((k) => new Set(all.map(([, s]) => JSON.stringify(s[k]))).size === 1);
    ok(still, `${w} x ${h}: nothing moves sideways from the door to the foot of the page${still ? "" : ": " + JSON.stringify(seen)}`);

    // Taken by its head, pulled along, held, let go of.
    await page.evaluate(() => window.__story.jump(2.06));
    await sleep(1500);
    const line = await lineOf(page);
    const px = (P) => line.x + (P / LEN) * line.w;
    await page.mouse.move(px(2.06) + 4, line.y);
    await page.mouse.down();
    await sleep(300);
    ok(Math.abs((await st()).P - 2.06) < 0.02, `${w} x ${h}: taken hold of, it stays where it is`);
    await page.mouse.move(px(9.2) + 4, line.y + 30, { steps: 12 });
    await sleep(60);
    const pulled = await st();
    ok(Math.abs(pulled.P - 9.2) < 0.06, `${w} x ${h}: it goes where the hand goes (P ${pulled.P.toFixed(2)} for 9.20; the film is at ${pulled.Ps.toFixed(2)}, on its way)`);
    ok(await landed(page, pulled.P), `${w} x ${h}: and the film comes to it, sharp, while it is held there`);
    await sleep(1600);
    ok(Math.abs((await st()).P - pulled.P) < 0.002, `${w} x ${h}: held, it doesn't settle`);
    await page.mouse.move(px(9.55) + 4, line.y, { steps: 6 });
    await page.mouse.up();
    const { rests } = await st();
    const near = rests.find((r) => r > 9.55);
    ok(await landed(page, near), `${w} x ${h}: let go of, it settles on the next composed frame (P ${(await st()).P.toFixed(3)} of ${near})`);

    // A press on one of its points is the way to that chapter; a pull that begins on one is a pull.
    const point = (n) => page.$eval(`.st-ticks li:nth-child(${n}) button`, (e) => (({ x, y, width, height }) => [x + width / 2, y + height / 2])(e.getBoundingClientRect()));
    await page.mouse.click(...(await point(5)));
    ok(await landed(page, 11.6), `${w} x ${h}: a press on a point goes to its chapter (P ${(await st()).P.toFixed(2)})`);
    const [x5, y5] = await point(5);
    await page.mouse.move(x5, y5);
    await page.mouse.down();
    await page.mouse.move(x5 + 60, y5, { steps: 5 });
    await sleep(100);
    const from5 = await st();
    await page.mouse.up();
    await sleep(120);
    ok(Math.abs(from5.P - (10.6 + (60 / line.w) * LEN)) < 0.3 && Math.abs((await st()).P - from5.P) < 0.1, `${w} x ${h}: a pull that begins on a point is a pull (P ${from5.P.toFixed(2)})`);
    // Pressed far away, it is there at once.
    await page.mouse.move(px(26.68), line.y);
    await page.mouse.down();
    const t0 = Date.now();
    const there = await landed(page, 26.68, 4000);
    await page.mouse.up();
    ok(there, `${w} x ${h}: pressed far away, the film is there at once (${Date.now() - t0} ms)`);

    // The keys, once it has the focus; and what it says.
    await page.evaluate(() => window.__story.jump(5.34));
    await sleep(900);
    await page.focus(".st-seek");
    const says = [await slider(page)];
    const press = async (key, P) => {
      await page.keyboard.press(key);
      const yes = await landed(page, P, 9000);
      says.push(await slider(page));
      ok(yes, `${w} x ${h}: ${key} goes to P ${P} ("${says.at(-1).says}")`);
    };
    for (const [key, P] of w === 1440 || !win ? [["ArrowRight", 5.98], ["ArrowDown", 5.34], ["PageUp", 8.48], ["PageDown", 5.34], ["Home", 0]] : [["ArrowUp", 5.98], ["ArrowLeft", 5.34]]) await press(key, P);
    // At the end the bar makes room for the page's last words, but not from under the keys that have brought the film there.
    const bar = () => page.$eval(".st-hud", (e) => (({ opacity, visibility }) => visibility === "visible" && Number(opacity) > 0.99)(getComputedStyle(e)));
    await page.keyboard.press("End");
    await sleep(3500);
    ok((await bar()) && (await page.evaluate(() => document.activeElement?.className === "st-seek")), `${w} x ${h}: End takes it to the end, and the bar stays under the keys ("${(await slider(page)).says}")`);
    await page.evaluate(() => document.activeElement.blur());
    await sleep(1200);
    ok(!(await bar()), `${w} x ${h}: left alone, it goes`);
    ok(says.every((s) => /^.+, (\d+ minutes? )?(\d+ seconds?)? ?of (4 minutes \d+ seconds|5 minutes)$/.test(s.says)) && says[0].says.startsWith("Your inbox,"), `${w} x ${h}: it says the chapter and the time ("${says[0].says}")`);
    ok(says[0].label && Math.abs(says[0].value - 5.34) < 0.06, `${w} x ${h}: it is a slider by the name of "${says[0].label}", at ${says[0].value} of ${LEN}`);
    ok(errs.length === 0, `${w} x ${h}: no errors${errs.length ? ": " + errs.slice(0, 3).join(" | ") : ""}`);
    await page.close();
  }
  await browser.close();
}

// 5. Under a finger: along the line it is pulled; up from it the page is scrolled, as anywhere else.
if (!only || only === "5") {
  const browser = await launch(GL);
  const page = await browser.newPage();
  const errs = [];
  watch(page, errs);
  await page.setViewport({ width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
  await page.goto(`${B}/story/?at=2.06`, { waitUntil: "domcontentloaded" });
  await page.waitForFunction(() => window.__story?.state().kind === "film", { timeout: 120000 });
  await sleep(1500);
  const st = () => page.evaluate(() => window.__story.state());
  const line = await lineOf(page);
  const px = (P) => line.x + (P / LEN) * line.w;
  const finger = async (...at) => {
    await page.touchscreen.touchStart(...at[0]);
    for (const [x, y] of at.slice(1)) {
      await page.touchscreen.touchMove(x, y);
      await sleep(16);
    }
  };
  const way = (a, b, n = 14) => Array.from({ length: n + 1 }, (_, i) => [a[0] + ((b[0] - a[0]) * i) / n, a[1] + ((b[1] - a[1]) * i) / n]);
  await finger(...way([px(2.06), line.y], [px(12), line.y]));
  await sleep(80);
  const held = await st();
  ok(Math.abs(held.P - 12) < 0.4 && held.scrub, `a finger along the line pulls the film along (P ${held.P.toFixed(2)})`);
  await page.touchscreen.touchEnd();
  const near = held.rests.find((r) => r > held.P);
  ok(await landed(page, near, 9000), `lifted, it settles (P ${(await st()).P.toFixed(3)} of ${near})`);
  await page.touchscreen.tap(px(20.6), line.y);
  await sleep(500);
  ok(Math.abs((await st()).P - 20.6) < 0.4, `a tap on the line goes there (P ${(await st()).P.toFixed(2)})`);
  await page.evaluate(() => window.__story.jump(5.34));
  await sleep(1200);
  await finger(...way([px(8.9), line.y], [px(8.9) + 6, line.y - 260]));
  await page.touchscreen.touchEnd();
  await sleep(400);
  const up = await st();
  ok(up.P > 5.4 && up.P < 7, `a finger that goes up the page from it scrolls the film, no more (P ${up.P.toFixed(2)})`);

  // What is written in the picture is there from its first letter to its last (the board; the phone's headline; where each is in it).
  for (const [P, from, to, what] of [[1.44, 0.268, 0.742, "the board"], [19.01, 0.198, 0.625, "the headline on the phone"]]) {
    await page.evaluate((P) => window.__story.jump(P), P);
    await landed(page, P);
    await sleep(500);
    const { seen: [l, r, t, b], tall } = await st();
    const shape = await page.$eval(".st-film canvas", (e) => (({ width, height }) => width / height)(e.getBoundingClientRect()));
    ok(l < from && r > to, `${what} is seen whole at P ${P} (${l.toFixed(3)} to ${r.toFixed(3)} of the width, ${from} to ${to} of it words; ${Math.round(tall * 100)}% as tall)`);
    ok(Math.abs(((r - l) * 16) / ((b - t) * 9) / shape - 1) < 0.01, "and nothing in it is squeezed");
  }
  await page.evaluate(() => window.__story.jump(5.34));
  await sleep(1200);
  ok((await st()).tall === 1 && (await page.$eval(".st-film", (e) => e.style.transform)) === "", "elsewhere the picture has all of its place");
  ok(errs.length === 0, `under a finger: no errors${errs.length ? ": " + errs.slice(0, 3).join(" | ") : ""}`);
  await browser.close();
}

// 6. The start screen: at its usual sizes all of it is in the window, and nothing scrolls. In a window too small for that (as one
// is at 400% zoom) it scrolls, and every one of its buttons can be brought into the window, clear of the bar, and pressed.
if (!only || only === "6") {
  const browser = await launch(GL, { ignoreDefaultArgs: ["--hide-scrollbars"] });
  const page = await browser.newPage();
  const errs = [];
  watch(page, errs);
  for (const [w, h, small] of [[1920, 1080], [1440, 900], [1366, 768], [1280, 720], [1024, 768], [820, 1180], [844, 390], [390, 844], [375, 553], [360, 640], [360, 560], [320, 568], [480, 270, 1], [360, 202, 1], [320, 256, 1], [320, 200, 1]]) {
    await page.setViewport({ width: w, height: h });
    await page.goto(`${B}/story/`, { waitUntil: "domcontentloaded" });
    await page.waitForFunction(() => document.documentElement.getAttribute("data-st") === "door" && document.fonts.status === "loaded", { timeout: 60000 });
    await sleep(700);
    const bar = await page.$eval(".st-bar", (e) => e.getBoundingClientRect().bottom);
    const room = await page.evaluate(() => (({ scrollHeight, clientHeight, scrollWidth, clientWidth }) => [scrollHeight - clientHeight, scrollWidth - clientWidth])(document.querySelector(".st-door")));
    // What there is to see and to press: is it in the window, or does the wheel (never a script) bring it there?
    const all = ["h1", ".st-door .st-btn:nth-child(1)", ".st-door .st-btn:nth-child(2)", ".st-door-read"];
    const inside = (sel) => page.$eval(sel, (e, bar) => (({ top, bottom, left, right }) => {
      const at = document.elementFromPoint((left + right) / 2, (top + bottom) / 2);
      return { top, whole: top >= bar - 8 && bottom <= innerHeight + 0.5 && left >= 0 && right <= innerWidth, free: !!at && (e.contains(at) || at.contains(e)) };
    })(e.getBoundingClientRect()), bar);
    const seen = [];
    await page.mouse.move(w / 2, h * 0.6);
    for (const sel of all) {
      let v = await inside(sel);
      for (let i = 0; i < 40 && !(v.whole && v.free); i++) {
        await page.mouse.wheel({ deltaY: v.top < bar ? -24 : 24 });
        await sleep(30);
        v = await inside(sel);
      }
      seen.push([sel, v.whole && v.free]);
    }
    const missing = seen.filter(([, yes]) => !yes).map(([sel]) => sel);
    ok(!missing.length && room[1] <= 0 && (small ? true : room[0] <= 0), `${w} x ${h}: ${small ? `it scrolls (${room[0]} points), and ` : "nothing scrolls, and "}all of the start screen can be seen and pressed${missing.length ? `, but not ${missing.join(", ")}` : ""}${!small && room[0] > 0 ? ` (it scrolls by ${room[0]})` : ""}`);
    if (!small || h !== 200) continue;
    // In the smallest, by the keys, and all the way into the film.
    await page.focus(".st-door .st-btn:nth-child(2)");
    await sleep(300);
    const v = await inside(".st-door .st-btn:nth-child(2)");
    ok(v.whole && v.free, "   ...the focus brings a button into the window too");
    await page.keyboard.press("Enter");
    const went = await page.waitForFunction(() => document.documentElement.getAttribute("data-st") === "film", { timeout: 60000 }).then(() => true, () => false);
    ok(went, "   ...and it starts the film");
  }
  ok(errs.length === 0, `the start screen: no errors${errs.length ? ": " + errs.slice(0, 3).join(" | ") : ""}`);
  await browser.close();
}

console.log(fails ? `${fails} FAILED` : "all passed");
process.exit(fails ? 1 : 0);
