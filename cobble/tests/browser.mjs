// Drives the built page the way a visitor would, in a real browser.
//
//   npm run build && npm run test:browser          (needs Playwright with Chromium)
//   BASE=http://localhost:4400/ npm run test:browser   to test a server that is already up
//   … -- --part=1/3                                    a third of it (run the parts side by side)
import assert from "node:assert/strict";
import { createRequire } from "node:module";

let playwright;
try { playwright = createRequire(import.meta.url)("playwright"); } catch { try { playwright = await import("playwright"); } catch { console.log("Playwright isn’t installed here, so the browser tests were skipped."); process.exit(0); } }
let server;
if (!process.env.BASE) { process.env.PORT = "4417"; process.argv.push("--quiet"); const m = await import("../build.mjs"); server = m.serve(undefined, 4417); }
const BASE = process.env.BASE ?? "http://localhost:4417/";
const browser = await playwright.chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
const only = process.argv.find((a) => a.startsWith("--only="))?.slice(7);
const [part, parts] = (process.argv.find((a) => a.startsWith("--part="))?.slice(7) ?? "1/1").split("/").map(Number);

let failed = 0, passed = 0, count = 0;
async function test(name, options, fn) {
  if ((only && !name.includes(only)) || count++ % parts !== part - 1) return;
  const { hash = "", ...ctx } = options;
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, ...ctx });
  await context.addInitScript(() => { window.drawAnyway = true; });   // there is no graphics chip on a test machine
  const page = await context.newPage(), errors = [], outside = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  page.on("request", (r) => { const u = new URL(r.url()); if (/^https?:$/.test(u.protocol) && u.origin !== new URL(BASE).origin) outside.push(r.url()); });
  try {
    await page.goto(BASE + hash, { waitUntil: "load" });
    await page.waitForTimeout(900);
    await fn(page, context);
    assert.deepEqual(errors, [], "no errors in the console");
    assert.deepEqual(outside, [], "no request leaves the site");
    passed++; console.log(`ok    ${name}`);
  } catch (e) { failed++; console.log(`FAIL  ${name}\n      ${String(e.message).split("\n").slice(0, 12).join("\n      ")}`); }
  await context.close();
}

const phone = { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 };
const said = (p) => p.locator("[data-result] .said").innerText();
/** The page as words and order, for comparing one cut with another. */
const cutOf = (p) => p.evaluate(() => JSON.stringify([...document.querySelectorAll("#main [data-clip], #main [data-pause]")].map((e) => [e.id || e.dataset.clip || "pause", e.closest("[hidden]") !== null, e.dataset.clip ? [...e.querySelectorAll("[data-short]")].map((x) => x.textContent) : 0])) + document.documentElement.getAttributeNames().filter((a) => a !== "style").sort().map((a) => `${a}=${document.documentElement.getAttribute(a)}`).filter((a) => !/^(class|data-dock-get|data-wipe|data-panel-get|data-grab)=/.test(a)));
const ask = async (p, text) => { await p.locator("#q").fill(text); await p.locator("#q").press("Enter"); await p.waitForFunction(() => !document.documentElement.dataset.wipe && !document.querySelector(".fly")); await p.waitForTimeout(250); };
const hash = (p) => p.evaluate(() => decodeURIComponent(location.hash));
const top = (p, sel) => p.evaluate((s) => { const e = document.querySelector(s); scrollTo({ top: e.getBoundingClientRect().top + scrollY - 80, behavior: "instant" }); }, sel);

await test("every suggestion makes its cut, says so, and undoes back to the same page", {}, async (p) => {
  const before = await cutOf(p);
  for (const [text, token, words] of [
    ["Cut the pauses", "#no-pauses", /^Cut 7 pauses, 8\.40 s in total\. This page is now [\d.]+ s, down from [\d.]+ s\.$/],
    ["Make the captions bigger", "#bigger", /^Made the headlines up to 18% bigger\.$/],
    ["Make it punchier", "#punchy", /^Cut \d+ words\. This page is now/],
    ["Put the price first", "#price-first", /^Moved Price to the front\.$/],
    ["Cut it to 15 seconds", "#15s", /^Cut it to 1[45]\.\d\d s, down from/],
  ]) {
    await ask(p, text);
    assert.match(await said(p), words);
    assert.equal(await hash(p), token);
    assert.notEqual(await cutOf(p) + (await p.evaluate(() => document.documentElement.style.cssText)), before);
    await ask(p, "undo");
    assert.equal(await hash(p), "");
    assert.equal(await cutOf(p), before, `${text}, undone`);
  }
});

await test("a cut is a link: opening it gives the same page", {}, async (p, context) => {
  for (const t of ["cut the pauses", "bigger", "price first", "highlight 5 minutes", "cut sid and peter", "all caps"]) await ask(p, t);
  const list = await hash(p), here = await cutOf(p);
  assert.equal(list, "#no-pauses,bigger,price-first,pop:5+minutes,no-people,caps");
  const other = await context.newPage();
  await other.goto(BASE + (await p.evaluate(() => location.hash)), { waitUntil: "load" });
  await other.waitForTimeout(700);
  assert.equal(await cutOf(other), here);
  assert.equal(await other.evaluate(() => document.querySelector("#main > :not([hidden])").id), "price");
  await other.locator("[data-undo]").click();
  await other.waitForTimeout(1200);
  assert.equal(await hash(other), "", "undo on a shared cut goes back to the whole page");
});

await test("the numbers it gives are the numbers on its clock", {}, async (p) => {
  await ask(p, "cut the pauses");
  const [, now] = (await said(p)).match(/now ([\d.]+) s/), total = await p.locator("[data-total]").textContent();
  const [m, s] = total.split(":").map(Number);
  assert.equal(m * 60 + s, Math.floor(Number(now)));
});

await test("one pause at a time, from the page", {}, async (p) => {
  for (let i = 0; i < 7; i++) {
    const snip = p.locator("[data-pause]:not([hidden]):not([data-cut]) [data-snip]").first();
    await snip.scrollIntoViewIfNeeded();
    await snip.click();
    await p.waitForFunction(() => !document.documentElement.dataset.wipe);
    await p.waitForTimeout(150);
    if (i < 6) assert.match(await said(p), /^Cut a pause, 1\.20 s\./);
  }
  assert.equal(await hash(p), "#no-pauses");
});

await test("it says when it can’t, and never makes things up", {}, async (p) => {
  for (const [text, words] of [["make me a sandwich", /I only know this page/], ["add b-roll of cats", /needs your clips/], ["does it work on android", /iPhone/i], ["how much is it", /\$19\.99/], ["make it go viral", /Nobody can promise that/]]) {
    await ask(p, text);
    assert.match(await p.locator("[data-panel]").innerText(), words, text);
  }
  assert.equal(await hash(p), "");
});

await test("parts go where you put them", {}, async (p) => {
  const order = () => p.evaluate(() => [...document.querySelectorAll("#main > :not([hidden]):not([data-pause])")].map((e) => e.id || "?").join(" "));
  const whole = "top style ask wont price people questions end";
  assert.equal(await order(), whole);
  for (const [text, words, want] of [
    ["put the questions before the price", /^Moved “Questions” to just before “Price”\.$/, "top style ask wont questions price people end"],
    ["swap your style and the price", /^Swapped “Your style” and “Price”\.$/, "top price ask wont style people questions end"],
    ["move sid and peter up", /^Moved “Sid and Peter” to just before “Price”\.$/, "top style ask wont people price questions end"],
    ["cut everything after the price", /^Cut “Sid and Peter”, [\d.]+ s\. Cut “Questions”, [\d.]+ s\./, "top style ask wont price end"],
    ["cut everything before the questions", /^Cut 7 parts, [\d.]+ s in total\./, "questions end"],
  ]) {
    await ask(p, text);
    assert.match(await said(p), words);
    assert.equal(await order(), want, text);
    assert.equal(await p.evaluate(() => document.activeElement.id), "q", "you can keep typing");
    const link = await hash(p);
    await ask(p, "undo");
    assert.equal(await order(), whole, `${text}, undone`);
    await p.evaluate((h) => { location.hash = h; }, link);
    await p.reload({ waitUntil: "load" });
    await p.waitForTimeout(500);
    assert.equal(await order(), want, `${text}, as a link`);
    await ask(p, "undo everything");
  }
  await ask(p, "price first"); await ask(p, "sid and peter first"); await ask(p, "price first");
  assert.equal(await order(), "price people top style ask wont questions end", "asked again, it goes in front again");
  await ask(p, "price first");
  assert.equal(await said(p), "“Price” is already first.");
});

await test("a length you ask for is a length you get", {}, async (p) => {
  const length = () => p.evaluate(() => { const [m, s] = document.querySelector("[data-total]").textContent.split(":").map(Number); return m * 60 + s; });
  const whole = await length();
  for (const [text, least, most] of [["make it a minute", 45, 60], ["make it 30 seconds", 20, 30], ["cut it to 15 seconds", 13, 15], ["cut this in half", whole / 3, whole / 2], ["cut 10 seconds", whole - 20, whole - 10], ["2x", whole / 2 - 1, whole / 2 + 1]]) {
    await ask(p, text);
    const is = await length();
    assert.ok(is >= least - 1 && is <= most, `${text}: ${is} s, from ${whole} s`);
    await ask(p, "undo");
    assert.equal(await length(), whole);
  }
});

await test("a button that goes to a part puts it back if you had cut it", { hash: "#no-style" }, async (p) => {
  await ask(p, "how does it choose the clips");
  await p.locator("[data-result] button", { hasText: "See the style card" }).click();
  await p.waitForFunction(() => !document.querySelector("#style").hidden && !document.documentElement.dataset.wipe);
  await p.waitForTimeout(300);
  assert.ok(await p.evaluate(() => Math.abs(document.querySelector("#style").getBoundingClientRect().top) < 160));
  assert.equal(await hash(p), "");
});

await test("cutting a part out, keeping only one, and going forwards again", {}, async (p) => {
  const shown = () => p.evaluate(() => [...document.querySelectorAll("#main [data-clip]")].filter((e) => !e.closest("[hidden]")).map((e) => e.id || "top"));
  await ask(p, "cut how it works");
  assert.match(await said(p), /^Cut “How it works”, [\d.]+ s\. This page is now/);
  assert.ok(!(await shown()).includes("how"));
  await ask(p, "undo");
  await ask(p, "cut everything except the price");
  assert.match(await said(p), /^Kept the price, and the end, which has the download button\./);
  assert.deepEqual(await shown(), ["price", "end"]);
  await ask(p, "undo");
  assert.equal((await shown()).length, 9);
  await p.locator("[data-result] .x").click();
  await p.keyboard.press("Control+Shift+z");
  await p.waitForTimeout(1400);
  assert.deepEqual(await shown(), ["price", "end"], "redo");
  await ask(p, "make it longer");
  assert.match(await p.locator("[data-chips]").innerText(), /Put the intro back/);
  await p.locator("[data-chips] button", { hasText: "Put the intro back" }).click();
  await p.waitForTimeout(1400);
  assert.deepEqual(await shown(), ["top", "price", "end"]);
});

await test("captions, one word at a time, the first one too", {}, async (p) => {
  const lines = () => p.evaluate(() => { const h = document.querySelector("#h1"), r = document.createRange(), ys = new Set(), w = document.createTreeWalker(h, 4); while (w.nextNode()) for (const m of w.currentNode.data.matchAll(/\S+/g)) { r.setStart(w.currentNode, m.index); r.setEnd(w.currentNode, m.index + m[0].length); ys.add(Math.round(r.getBoundingClientRect().top)); } return ys.size; });
  assert.equal(await lines(), 3);
  await ask(p, "one word at a time");
  assert.equal(await lines(), 9);
  assert.ok(await p.evaluate(() => document.querySelector(".intro .btn").getBoundingClientRect().bottom < document.querySelector("[data-dock]").getBoundingClientRect().top), "the button is still there");
});

await test("asking for less motion stops the page, and the link keeps it still", {}, async (p, context) => {
  assert.ok(await p.evaluate(() => document.documentElement.classList.contains("live")));
  await p.waitForFunction(() => !document.querySelector(".live-reel").paused, null, { timeout: 15000 });
  await ask(p, "too much motion");
  assert.match(await said(p), /^Turned the motion off\./);
  await p.waitForTimeout(400);
  assert.equal(await p.evaluate(() => [...document.querySelectorAll("video")].filter((v) => !v.paused).length), 0, "the reel in the phone stops too");
  assert.equal(await hash(p), "#still");
  assert.ok(!(await p.evaluate(() => document.documentElement.classList.contains("live"))));
  const other = await context.newPage();
  await other.goto(BASE + "#still", { waitUntil: "load" });
  await other.waitForTimeout(500);
  assert.ok(!(await other.evaluate(() => document.documentElement.classList.contains("live"))));
  await ask(p, "turn the motion back on");
  assert.match(await said(p), /^Motion is back on\./);
  assert.ok(await p.evaluate(() => document.documentElement.classList.contains("live")));
});

await test("the style card: change it, and cut this page the same way", {}, async (p) => {
  await top(p, "#style");
  await p.locator('[data-pick="pace"]').click();
  assert.equal(await p.locator('[data-pick="pace"]').innerText(), "quick pace");
  assert.equal(await p.locator('[data-out="pace"]').innerText(), "second and a half");
  assert.equal(await p.locator(".sv-run b").count(), 4, "more cuts at a quicker pace");
  await p.locator('[data-pick="words"]').focus();
  await p.keyboard.press("Enter");
  await p.locator('[data-pick="case"]').focus();
  await p.keyboard.press("Space");
  await p.waitForTimeout(7500);
  assert.equal(await p.locator(".sv-cap").innerText(), "most", "one word, in lowercase");
  await p.locator("[data-style-same]").click();
  await p.waitForTimeout(1500);
  assert.equal(await hash(p), "#faster,one-word,lower");
  await p.locator("[data-style-same]").click();
  assert.match(await said(p), /already cut the way the card says/);
});

await test("the numbers add up, whatever you changed first", {}, async (p) => {
  await top(p, "#style");
  await p.locator('[data-pick="pace"]').click();      // two more words on the page
  await top(p, "#price");
  await p.locator("#n").fill("40");                   // and a longer answer
  await p.waitForTimeout(200);
  await ask(p, "cut the pauses");
  const [cut, now, was] = (await said(p)).match(/[\d.]+(?= s\b)/g).map(Number);
  assert.equal(cut, 8.4);
  assert.ok(Math.abs(was - now - cut) < 0.015, `${was} - ${now} is not ${cut}`);
});

await test("this is what is on the screen, and it is what we were talking about", {}, async (p) => {
  await top(p, "#price");
  await ask(p, "cut this part");
  assert.match(await said(p), /^Cut “Price”, /);
  await ask(p, "show me the questions");
  await ask(p, "actually, hide it");
  assert.equal(await hash(p), "#no-price,no-questions");
  await top(p, "#style");
  await ask(p, "cut it");                             // nothing was being talked about: it asks
  assert.equal(await said(p), "Cut what?");
  assert.match(await p.locator("[data-chips]").innerText(), /^Cut your style\n/);
  await ask(p, "cut it to 15 seconds");               // no parts in there to point at
  await ask(p, "cut this part");
  assert.equal(await said(p), "This is as short as it goes.");
});

await test("the price answers any number", {}, async (p) => {
  await top(p, "#price");
  const at = async (n) => { await p.locator("#n").fill(String(n)); return [await p.locator("[data-answer]").innerText(), await p.locator(".plan[data-on]").getAttribute("data-plan"), await p.locator(".stones i[data-on]").count()]; };
  assert.deepEqual(await at(1), ["Free covers that. You pay nothing.", "free", 1]);
  assert.deepEqual(await at(3), ["Free covers that. You pay nothing.", "free", 3]);
  assert.deepEqual(await at(4), ["That’s Pro, $19.99 a month. About $5 a video.", "pro", 4]);
  assert.deepEqual(await at(20), ["That’s Pro, $19.99 a month. About $1 a video.", "pro", 20]);
  assert.deepEqual(await at(50), ["That’s Pro, $19.99 a month. About 40 cents a video.", "pro", 50]);
  assert.deepEqual(await at(51), ["Pro stops at 50 AI videos a month. Editing by hand has no limit.", "pro", 51]);
});

await test("play plays the page in the time it says, and scrolling stops it", {}, async (p) => {
  await p.locator("[data-play]").click();
  const read = () => p.evaluate(() => { const [m, s] = document.querySelector("[data-now]").textContent.split(":").map(Number); return m * 60 + s; });
  const a = await read(), t = Date.now();
  await p.waitForTimeout(6000);
  const b = await read(), took = (Date.now() - t) / 1000;
  assert.ok(b - a > took * 0.45 && b - a < took * 1.3, `${b - a} s of page in ${took} s`);
  await p.mouse.move(600, 400); await p.mouse.wheel(0, 200);
  await p.waitForTimeout(300);
  assert.equal(await p.locator("[data-play]").getAttribute("aria-pressed"), "false");
});

const reel = (p) => p.evaluate(() => { const v = document.querySelector(".reel-v"); return { on: !v.paused, at: v.currentTime, says: document.querySelector("[data-again]").textContent, shown: document.querySelector("[data-again]").checkVisibility({ opacityProperty: true }), controls: v.controls }; });

await test("the reel plays by itself at the end of the film, and a press stops it", {}, async (p) => {
  await p.evaluate(() => { const h = document.querySelector("#how"); scrollTo({ top: h.getBoundingClientRect().top + scrollY + (h.offsetHeight - innerHeight) * 0.99, behavior: "instant" }); });
  await p.waitForFunction(() => !document.querySelector(".reel-v").paused && document.querySelector(".reel-v").currentTime > 0.3, null, { timeout: 20000 });
  assert.deepEqual([(await reel(p)).shown, (await reel(p)).controls], [false, false], "nothing covers it while it plays");
  await p.locator("[data-again]").focus();
  await p.keyboard.press("Enter");
  await p.waitForTimeout(300);
  assert.deepEqual([(await reel(p)).on, (await reel(p)).says, (await reel(p)).shown], [false, "Play the reel", true]);
  await p.mouse.wheel(0, 3); await p.waitForTimeout(500);
  assert.equal((await reel(p)).on, false, "it stays stopped");
  await p.locator(".gate").click({ position: { x: 60, y: 120 } });
  await p.waitForTimeout(400);
  assert.equal((await reel(p)).on, true);
  await p.evaluate(() => scrollTo({ top: 0, behavior: "instant" }));
  await p.waitForTimeout(700);
  assert.deepEqual([(await reel(p)).on, (await reel(p)).at], [false, 0], "leaving it puts it back to the start");
});

await test("the timeline: a click or a drag goes there, and the clips are links", {}, async (p) => {
  const track = await p.locator("[data-track]").boundingBox();
  await p.mouse.click(track.x + track.width * 0.62, track.y + 18);
  await p.waitForTimeout(300);
  const y = await p.evaluate(() => scrollY);
  assert.ok(y > 3000, `scrolled to ${y}`);
  const faq = p.locator('[data-clips] a[href="#questions"]');
  assert.match(await faq.getAttribute("aria-label"), /questions/i, "its whole name, however little of it fits");
  await faq.focus();
  await p.keyboard.press("Enter");
  await p.waitForTimeout(300);
  assert.ok(await p.evaluate(() => Math.abs(document.querySelector("#questions").getBoundingClientRect().top) < 120));
});

await test("keys: / asks, Escape closes, Ctrl+Z undoes", {}, async (p) => {
  await p.keyboard.press("/");
  assert.equal(await p.evaluate(() => document.activeElement.id), "q");
  assert.ok(await p.locator("[data-chips] button").count() >= 4, "it suggests edits");
  await p.keyboard.type("dark mode"); await p.keyboard.press("Enter");
  await p.waitForTimeout(1400);
  assert.equal(await p.evaluate(() => getComputedStyle(document.body).backgroundColor), "rgb(18, 17, 16)");
  await p.keyboard.press("Escape");
  assert.ok(await p.locator("[data-panel]").isHidden());
  await p.keyboard.press("Control+z");
  await p.waitForTimeout(1400);
  assert.equal(await p.evaluate(() => getComputedStyle(document.body).backgroundColor), "rgb(245, 244, 241)");
  assert.equal(await p.evaluate(() => localStorage.length), 0, "nothing is stored");
});

await test("a phone: ask with a tap, cut, undo", phone, async (p) => {
  await p.locator("#q").tap();
  await p.waitForTimeout(400);
  assert.ok(await p.locator("[data-panel]").isVisible());
  await p.locator("[data-chips] button", { hasText: "Cut the pauses" }).tap();
  await p.waitForTimeout(1600);
  assert.match(await said(p), /^Cut 7 pauses/);
  assert.match(await p.locator("[data-dock] .btn-s").innerText(), /^Get\s+Cobble on the App Store$/, "a shorter button makes room for Undo");
  // The next tap offers what is left to try, the one after that brings the keyboard
  const chips = () => p.locator("[data-chips] button").allInnerTexts();
  await p.locator("#q").tap();
  await p.waitForTimeout(300);
  assert.equal(await p.evaluate(() => document.querySelector("#q").readOnly), true);
  assert.ok((await chips()).includes("Put the price first") && !(await chips()).includes("Cut the pauses"), "what you have done isn't offered again");
  await p.locator("#q").tap();
  assert.equal(await p.evaluate(() => document.querySelector("#q").readOnly), false);
  await p.locator("[data-undo]").tap();
  await p.waitForTimeout(1600);
  assert.equal(await hash(p), "");
});

await test("less motion: the whole page, nothing pinned, nothing moving by itself", { reducedMotion: "reduce" }, async (p) => {
  assert.ok(!(await p.evaluate(() => document.documentElement.classList.contains("live"))));
  assert.equal(await p.locator(".beat .h2").evaluateAll((els) => els.filter((e) => e.checkVisibility()).length), 5);
  await ask(p, "make it punchier");
  assert.match(await said(p), /^Cut \d+ words/);
  await p.waitForTimeout(2500);
  assert.equal(await p.evaluate(() => [...document.querySelectorAll("video")].filter((v) => !v.paused).length), 0);
  const button = p.locator("[data-again]");
  await button.scrollIntoViewIfNeeded();
  assert.equal(await button.innerText(), "Play the reel");
  await button.click();
  await p.waitForTimeout(900);
  assert.ok((await reel(p)).on && (await reel(p)).at > 0.1, "but it plays when you ask");
  await p.evaluate(() => scrollTo({ top: 0, behavior: "instant" }));
  await p.waitForTimeout(500);
  assert.equal((await reel(p)).on, false);
});

await test("dark in a link is that link’s, and the switch in the footer is yours", { hash: "#dark,caps" }, async (p, context) => {
  const kept = (q) => q.evaluate(() => [document.documentElement.dataset.theme ?? "", localStorage.getItem("v-theme") ?? ""].join());
  assert.equal(await kept(p), "dark,", "the link is dark, and nothing is remembered");
  const other = await context.newPage();
  await other.goto(BASE, { waitUntil: "load" });
  await other.waitForTimeout(400);
  assert.equal(await kept(other), ",", "the page itself is still the way your device likes it");
  await p.evaluate(() => document.querySelector('[data-theme-pick="light"]').click());
  await ask(p, "cut the pauses");
  assert.equal(await kept(p), ",", "the switch wins over the link, and the next edit leaves it alone");
  assert.equal(await hash(p), "#caps,no-pauses");
  await p.evaluate(() => document.querySelector('[data-theme-pick="dark"]').click());
  assert.equal(await kept(p), "dark,dark", "and it is remembered");
});

const words = `(el) => { const r = document.createRange(), walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), out = []; while (walk.nextNode()) { const t = walk.currentNode; if (!t.data.trim() || t.parentElement.closest(".sr,.dock,svg,script,style,noscript,[hidden]") || !t.parentElement.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue; r.selectNodeContents(t); for (const b of r.getClientRects()) if (b.width > 1) out.push({ t: t.data.trim().slice(0, 30), left: b.left, right: b.right, top: b.top + b.height * 0.15, bottom: b.bottom - b.height * 0.15 }); } return out; }`;

await test("the film’s words keep clear of its footage, at any size you ask for", {}, async (p, context) => {
  for (const [w, h] of [[960, 600], [1366, 650], [1440, 900], [375, 553], [390, 664]]) for (const cut of ["", "#bigger", "#three-words,biggest,caps", "#one-word,biggest"]) {
    const q = await context.newPage();
    await q.setViewportSize({ width: w, height: h });
    await q.goto(BASE + cut, { waitUntil: "load" });
    await q.waitForSelector("canvas[data-ready]", { state: "attached" });
    await q.waitForTimeout(300);
    const near = await q.evaluate(async (words) => {
      const lines = eval(words), how = document.querySelector("#how"), pin = document.querySelector(".pin"), css = pin.style, wait = (n) => new Promise((r) => { const f = () => (n-- ? requestAnimationFrame(f) : r()); f(); });
      const y0 = how.getBoundingClientRect().top + scrollY, run = how.offsetHeight - pin.offsetHeight, bad = [];
      for (const k of [0.04, 0.2, 0.42, 0.68, 0.96]) {
        scrollTo({ top: y0 + run * k, behavior: "instant" });
        await wait(6);
        const beat = document.querySelector(".beat[data-on]"), strip = pin.getBoundingClientRect().top + parseFloat(css.getPropertyValue("--row-y")) - parseFloat(css.getPropertyValue("--row-h")) / 2;
        const foot = Math.max(...lines(beat).map((l) => l.bottom));
        if (foot > strip - 4) bad.push(`${k}: ${Math.round(foot - strip)} px into the footage`);
      }
      return bad;
    }, words);
    assert.deepEqual(near, [], `${w} by ${h} ${cut}`);
    await q.close();
  }
});

await test("what he says on one clip never runs into the next", {}, async (p) => {
  for (const [w, h] of [[1440, 900], [1280, 600], [375, 553]]) {
    await p.setViewportSize({ width: w, height: h });
    await p.waitForTimeout(500);
    const r = await p.evaluate(async () => {
      const box = document.querySelector(".how").getBoundingClientRect(), top = box.top + scrollY, far = box.height - innerHeight, touching = new Set(), said = new Set();
      const frame = () => new Promise((next) => requestAnimationFrame(() => requestAnimationFrame(next)));
      for (let i = 0; i <= 90; i++) {
        scrollTo({ top: top + (far * i) / 90, behavior: "instant" });
        await frame(); await frame();
        const on = [...document.querySelectorAll(".says span")].filter((e) => getComputedStyle(e).opacity === "1" && e.textContent);
        for (const e of on) { const b = e.getBoundingClientRect(); if (e.matches(".good") && (b.right > innerWidth || b.bottom > document.querySelector("[data-dock]").getBoundingClientRect().top)) touching.add("the edge"); said.add(e.textContent); }
        on.forEach((a, n) => on.slice(n + 1).forEach((b) => { if (a.getBoundingClientRect().right > b.getBoundingClientRect().left) touching.add(`${a.textContent} / ${b.textContent}`); }));
      }
      return { touching: [...touching], said: [...said].filter((t) => t.startsWith("“")).length };
    });
    assert.deepEqual(r.touching, [], `${w} × ${h}`);
    assert.equal(r.said, 6, "all six tries are heard");
  }
});

await test("one word at a time: that is how the film says it", { hash: "#one-word" }, async (p) => {
  await p.waitForSelector("canvas[data-ready]", { state: "attached" });
  const got = await p.evaluate(async () => {
    const how = document.querySelector("#how"), pin = document.querySelector(".pin"), wait = (n) => new Promise((r) => { const f = () => (n-- ? requestAnimationFrame(f) : r()); f(); }), out = [];
    const y0 = how.getBoundingClientRect().top + scrollY, run = how.offsetHeight - pin.offsetHeight;
    for (let k = 0.27; k < 0.56; k += 0.01) { scrollTo({ top: y0 + run * k, behavior: "instant" }); await wait(5); const on = [...document.querySelectorAll(".beat[data-on] .w")].filter((e) => getComputedStyle(e).opacity === "1"); out.push(on.map((e) => e.textContent).join("+")); }
    return out.filter((w, i) => w !== out[i - 1]);
  });
  assert.ok(got.join(" ").includes("It keeps the best try of each line."), got.join(" "));
});

await test("he never stands in front of a word, a picture or a button", {}, async (p) => {
  const small = await browser.newContext({ ...phone, viewport: { width: 390, height: 664 } });
  await small.addInitScript(() => { window.drawAnyway = true; });
  const pages = [p, await small.newPage()];
  await pages[1].goto(BASE, { waitUntil: "load" });
  await pages[1].waitForTimeout(900);
  for (const q of pages) for (const [id, off, text] of [["style", 60, "is it free?"], ["ask", 40, "cut the pauses"], ["price", 200, "make the captions bigger"], ["questions", 40, "blah"], ["questions", 120, "put the questions before the price"]]) {
    await q.evaluate(([id, off]) => scrollTo({ top: document.getElementById(id).getBoundingClientRect().top + scrollY + off, behavior: "instant" }), [id, off]);
    await q.evaluate((t) => { const i = document.querySelector("#q"); i.readOnly = false; i.value = t; document.querySelector("[data-form]").requestSubmit(); }, text);
    await q.waitForFunction(() => !document.documentElement.dataset.wipe && !document.querySelector(".fly") && !document.querySelector("[data-panel]").hidden);
    await q.waitForTimeout(1300);
    const on = await q.evaluate((words) => {
      const el = document.querySelector("[data-rider]"), r = el.getBoundingClientRect(), k = r.width / 214, card = document.querySelector("[data-panel]").getBoundingClientRect();
      const him = { left: r.left + 14 * k, right: r.left + 200 * k, top: r.top + 33 * k, bottom: Math.min(r.top + 186 * k, r.top < card.top ? card.top : innerHeight) };
      if (him.top >= him.bottom) return [];   // right down behind the card
      const over = (b) => b.left < him.right && b.right > him.left && b.top < him.bottom && b.bottom > him.top;
      return [...eval(words)(document.querySelector("#main")).filter(over).map((b) => b.t), ...[...document.querySelectorAll("#main :is(img, video, input, .btn, summary svg, .tryit i, :not(.tryit li) > button)")].filter((e) => e.checkVisibility() && !e.closest(".pin") && over(e.getBoundingClientRect())).map((e) => e.className?.baseVal ?? (e.className || e.alt || e.localName))];
    }, words);
    assert.deepEqual(on, [], `after “${text}” at ${id}`);
  }
  await small.close();
});

await test("he hops up onto the pile under the words, not across them", {}, async () => {
  for (const [w, h] of [[360, 640], [390, 664], [390, 693], [430, 760], [1280, 720], [1366, 650], [1440, 900]]) {
    const c = await browser.newContext({ viewport: { width: w, height: h }, isMobile: w < 900, hasTouch: w < 900 });
    await c.addInitScript(() => {
      window.drawAnyway = true;
      window.seen = { frames: 0, over: [] };
      const look = () => {
        requestAnimationFrame(look);
        const rider = document.querySelector("[data-rider]");
        if (!rider || rider.hidden) return;
        const r = rider.getBoundingClientRect(), k = r.width / 214, him = [r.left + 26 * k, r.top + 40 * k, r.left + 188 * k, r.top + 180 * k], walk = document.createRange();
        seen.frames++;
        for (const el of document.querySelectorAll(".intro :is(.lede, .get > *)")) {
          walk.selectNodeContents(el);
          for (const b of el.matches(".btn,.qr") ? [el.getBoundingClientRect()] : walk.getClientRects()) {
            const x = Math.min(him[2], b.right) - Math.max(him[0], b.left), y = Math.min(him[3], b.bottom - b.height * 0.16) - Math.max(him[1], b.top + b.height * 0.2);
            if (b.width > 1 && x > 2 && y > 2) seen.over.push(`${el.textContent.trim().slice(0, 20)} (${Math.round(y)}px)`);
          }
        }
      };
      requestAnimationFrame(look);
    });
    const q = await c.newPage();
    await q.goto(BASE, { waitUntil: "load" });
    await q.waitForSelector("canvas[data-ready]", { state: "attached" });
    await q.waitForTimeout(3300);
    const { frames, over } = await q.evaluate(() => window.seen);
    assert.ok(frames > 20, `he was only there for ${frames} frames at ${w} by ${h}`);
    assert.ok(await q.evaluate(() => document.querySelector("[data-rider]").getBoundingClientRect().bottom < document.querySelector("[data-dock]").getBoundingClientRect().top - 40), `he never got up there at ${w} by ${h}`);
    assert.deepEqual([...new Set(over)], [], `at ${w} by ${h}`);
    await c.close();
  }
});

await test("on the pile he leaves the reel on the app’s screen alone, on any phone, tablet or desk", {}, async () => {
  for (const [w, h, small] of [[390, 664, true], [390, 844, true], [412, 915, true], [440, 870, true], [600, 900, true], [768, 1024, true], [1440, 900, false], [2560, 1300, false]]) {
    const c = await browser.newContext({ viewport: { width: w, height: h }, isMobile: small, hasTouch: small });
    await c.addInitScript(() => { window.drawAnyway = true; });
    const q = await c.newPage();
    await q.goto(BASE, { waitUntil: "load" });
    await q.waitForSelector("canvas[data-ready]", { state: "attached" });
    await q.waitForTimeout(3300);
    const on = await q.evaluate(() => {
      const rider = document.querySelector("[data-rider]"), r = rider.getBoundingClientRect(), k = r.width / 214, v = document.querySelector(".live-reel").getBoundingClientRect();
      const x = Math.min(r.left + 200 * k, v.right) - Math.max(r.left + 14 * k, v.left), y = Math.min(r.top + 186 * k, v.top + v.height * 0.66) - Math.max(r.top + 33 * k, v.top + v.height * 0.26);
      return rider.hidden ? 0 : x > 0 && y > 0 ? Math.round(Math.min(x, y)) : 0;
    });
    assert.ok(on <= 2, `${on}px over the reel at ${w} by ${h}`);
    await c.close();
  }
});

await test("an answer over the pile doesn’t bury him, and nothing you do half way loses him", {}, async () => {
  for (const [w, h, small] of [[390, 664, true], [820, 1180, true], [1280, 720, false]]) {
    const c = await browser.newContext({ viewport: { width: w, height: h }, isMobile: small, hasTouch: small });
    await c.addInitScript(() => { window.drawAnyway = true; });
    const q = await c.newPage();
    await q.goto(BASE, { waitUntil: "load" });
    await q.waitForSelector("canvas[data-ready]", { state: "attached" });
    await q.waitForTimeout(2600);
    const send = (t) => q.evaluate((t) => { const i = document.querySelector("#q"); i.readOnly = false; i.value = t; document.querySelector("[data-form]").requestSubmit(); }, t);
    const him = () => q.evaluate(() => {
      const el = document.querySelector("[data-rider]"), r = el.getBoundingClientRect(), k = r.width / 214, panel = document.querySelector("[data-panel]"), b = panel.hidden ? null : panel.getBoundingClientRect(), dock = document.querySelector("[data-dock]").getBoundingClientRect().top;
      const cut = Number(/\+ ([\d.]+)px/.exec(el.style.clipPath)?.[1] ?? 0) * (r.width / el.offsetWidth), beside = !b || r.left + 14 * k >= b.right || r.left + 200 * k <= b.left;
      return el.hidden ? 0 : Math.round(Math.min(r.top + 184 * k - cut, dock, beside ? 1e9 : b.top) - (r.top + 40 * k));
    });
    assert.ok(await him() > 25, `he isn’t on the pile at ${w} by ${h}`);
    await send("is it free?");
    await q.waitForTimeout(1500);
    assert.ok(await him() > 25, `the answer hides him at ${w} by ${h}: ${await him()}px of him shows`);
    // Less motion half way through a move, then a jump half way through another.
    await q.evaluate(() => document.querySelector("[data-panel] .x").click());
    await q.waitForTimeout(40);
    await q.emulateMedia({ reducedMotion: "reduce" });
    await q.waitForTimeout(500);
    await q.emulateMedia({ reducedMotion: "no-preference" });
    await q.evaluate(() => scrollTo({ top: document.querySelector("#end").getBoundingClientRect().top + scrollY - 100, behavior: "instant" }));
    await q.waitForTimeout(500);
    await send("who made this?");
    await q.waitForTimeout(50);
    await q.evaluate(() => scrollTo({ top: 0, behavior: "instant" }));
    await q.waitForTimeout(40);
    await q.evaluate(() => document.querySelector("[data-panel] .x")?.click());      // the jump may have closed it already
    await q.waitForTimeout(1600);
    assert.ok(await him() > 25, `he never came back at ${w} by ${h}: ${await him()}px of him shows`);
    await c.close();
  }
});

await test("he leaves with what he sits on, and never comes back across the page", {}, async () => {
  for (const [w, h, small] of [[390, 664, true], [1366, 650, false]]) {
    const c = await browser.newContext({ viewport: { width: w, height: h }, isMobile: small, hasTouch: small });
    await c.addInitScript(() => { window.drawAnyway = true; });
    const q = await c.newPage();
    await q.goto(BASE, { waitUntil: "load" });
    await q.waitForSelector("canvas[data-ready]", { state: "attached" });
    await q.waitForTimeout(900);
    const { seen, over } = await q.evaluate(async (words) => {
      const lines = eval(words), main = document.querySelector("#main"), rider = document.querySelector("[data-rider]"), dock = document.querySelector("[data-dock]"), over = {};
      const frame = () => new Promise(requestAnimationFrame), wait = (ms) => new Promise((r) => setTimeout(r, ms)), foot = (s) => document.querySelector(s).getBoundingClientRect().bottom + scrollY - innerHeight, end = document.documentElement.scrollHeight - innerHeight;
      let seen = 0;
      // Past the phone at the end of the film, and past the end of the page: down, and back up.
      for (const [a, b] of [[foot("#how") - 150, foot("#how") + 1100], [document.querySelector("#end").getBoundingClientRect().top + scrollY - innerHeight - 50, end]]) for (const [from, to] of [[a, b], [b, a]]) {
        let y = from, last;
        scrollTo({ top: from, behavior: "instant" });
        await wait(700);
        last = performance.now();
        while (y !== to) {
          await frame();
          const now = performance.now(), dt = Math.min(60, now - last), step = dt * 1.1;
          last = now;
          y = to > from ? Math.min(to, y + step) : Math.max(to, y - step);
          scrollTo({ top: y, behavior: "instant" });
          if (rider.hidden) continue;
          const r = rider.getBoundingClientRect(), k = r.width / 214, cut = Number(/\+ ([\d.]+)px/.exec(rider.style.clipPath)?.[1] ?? 0) * (r.width / rider.offsetWidth);
          const him = { left: r.left + 22 * k, right: r.left + 192 * k, top: Math.max(0, r.top + 42 * k), bottom: Math.min(r.top + 184 * k - cut, dock.getBoundingClientRect().top) };
          if (him.bottom - him.top < 4) continue;
          seen++;
          const on = (n) => Math.min(n.right, him.right) - Math.max(n.left, him.left) > 3 && Math.min(n.bottom - (n.t ? n.height * 0.16 : 0), him.bottom) - Math.max(n.top + (n.t ? n.height * 0.2 : 0), him.top) > 3;
          const what = [...[...main.querySelectorAll("img, video, .sv")].filter((e) => e.checkVisibility() && on(e.getBoundingClientRect())).map((e) => e.className || e.alt), ...lines(document.body).map((l) => ({ ...l, height: l.bottom - l.top })).filter(on).map((l) => l.t)];
          for (const it of what) over[it] = (over[it] ?? 0) + dt;
        }
      }
      return { seen, over: Object.entries(over).map(([it, ms]) => [it, Math.round(ms)]).filter(([, ms]) => ms > 90) };
    }, words);
    assert.ok(seen > 25, `you saw him in ${seen} frames at ${w} by ${h}`);
    assert.deepEqual(over, [], `at ${w} by ${h}`);
    await c.close();
  }
});

await test("the film’s first words wait until the stones on their way to the queue are clear of them", {}, async (_, context) => {
  const eye = await context.newPage();                          // looks at the pictures
  for (const [w, h, small] of [[375, 553, true], [390, 664, true], [1440, 900, false], [1536, 730, false]]) {
    const c = await browser.newContext({ viewport: { width: w, height: h }, isMobile: small, hasTouch: small });
    await c.addInitScript(() => { window.drawAnyway = true; });
    const q = await c.newPage();
    await q.goto(BASE, { waitUntil: "load" });
    await q.waitForSelector("canvas[data-ready]", { state: "attached" });
    await q.waitForTimeout(3000);
    await q.addStyleTag({ content: ".beats{visibility:hidden!important}" });
    let y = await q.evaluate(() => document.querySelector("#how").getBoundingClientRect().top + scrollY - innerHeight * 0.7), at = 0;
    for (let i = 0; i < 90 && at < 7; i++, y += 7) {
      const rows = await q.evaluate(async (y) => {
        scrollTo({ top: y, behavior: "instant" });
        for (let i = 0; i < 3; i++) await new Promise(requestAnimationFrame);
        const beat = document.querySelector('.beat[data-beat="0"][data-on]'), r = document.createRange();
        if (!beat) return null;
        const walk = document.createTreeWalker(beat, NodeFilter.SHOW_TEXT), out = [];
        while (walk.nextNode()) if (walk.currentNode.data.trim()) { r.selectNodeContents(walk.currentNode); for (const b of r.getClientRects()) if (b.width > 1) out.push({ x: b.left, y: b.top + b.height * 0.2, width: b.width, height: b.height * 0.6 }); }
        return out;
      }, y);
      if (!rows) continue;
      at++;
      for (const clip of rows) {
        if (clip.y + clip.height > h - 90) continue;             // still behind the timeline
        const shot = (await q.screenshot({ clip })).toString("base64");
        const dark = await eye.evaluate(async (src) => {
          const img = new Image(); img.src = `data:image/png;base64,${src}`; await img.decode();
          const v = Object.assign(document.createElement("canvas"), { width: img.width, height: img.height }), x = v.getContext("2d"); x.drawImage(img, 0, 0);
          const d = x.getImageData(0, 0, v.width, v.height).data; let n = 0;
          for (let i = 0; i < d.length; i += 4) if (d[i] < 215) n++;                // paper and orange dots have more red in them
          return (100 * n) / (d.length / 4);
        }, shot);
        assert.ok(dark < 1, `a stone covers ${Math.round(dark)}% of a line, ${at} steps after the words come in at ${w} by ${h}`);
      }
    }
    assert.ok(at === 7, `the words never came at ${w} by ${h}`);
    await c.close();
  }
});

await test("while the line sweeps, he keeps off the old page and the new one", {}, async (p) => {
  const small = await browser.newContext({ ...phone, viewport: { width: 390, height: 664 } });
  await small.addInitScript(() => { window.drawAnyway = true; });
  const pages = [p, await small.newPage()];
  await p.setViewportSize({ width: 1366, height: 650 });
  await pages[1].goto(BASE, { waitUntil: "load" });
  await pages[1].waitForTimeout(900);
  for (const q of pages) for (const [id, text] of [["style", "put the price first"], ["style", "cut it to 15 seconds"], ["questions", "put the price first"], ["ask", "cut the questions"]]) {
    await q.evaluate((id) => scrollTo({ top: document.getElementById(id).getBoundingClientRect().top + scrollY - 70, behavior: "instant" }), id);
    await q.waitForTimeout(400);
    for (const again of [false, true]) {
      const on = await q.evaluate(async ([words, text, again]) => {
        const lines = () => eval(words)(document.querySelector("#main")), was = lines(), root = document.documentElement, met = {};
        const rider = document.querySelector("[data-rider]"), card = document.querySelector("[data-panel]"), i = document.querySelector("#q");
        if (again) document.querySelector("[data-undo]").click();
        else { i.readOnly = false; i.value = text; document.querySelector("[data-form]").requestSubmit(); }
        let last = performance.now(), swept = false;
        for (const t0 = last; last - t0 < 6000 && !(swept && !root.dataset.wipe); ) {
          const now = await new Promise(requestAnimationFrame), line = document.getAnimations().find((a) => a.effect?.pseudoElement === "::view-transition-new(sweep)");
          if (root.dataset.wipe && line && !rider.hidden) {
            swept = true;
            const r = rider.getBoundingClientRect(), k = r.width / 214, floor = card.hidden ? innerHeight : card.getBoundingClientRect().top;
            const him = { left: r.left + 14 * k, right: r.left + 200 * k, top: r.top + 33 * k, bottom: Math.min(r.top + 186 * k, floor) };
            const x = -4 + (innerWidth + 126) * (line.effect.getComputedTiming().progress ?? 1), ahead = root.dataset.wipe === "back" ? him.right < x : him.left > x;
            const hit = him.top < him.bottom && (ahead ? was : lines()).find((b) => b.left < him.right && b.right > him.left && b.top < him.bottom && b.bottom > him.top);
            if (hit) met[hit.t] = (met[hit.t] ?? 0) + now - last;
          }
          last = now;
        }
        return swept ? Object.entries(met).filter(([, ms]) => ms > 150).map(([t, ms]) => `${t}: ${Math.round(ms)} ms`) : ["the line never swept"];
      }, [words, text, again]);
      assert.deepEqual(on, [], `“${again ? "undo of " : ""}${text}” at ${id}, ${(await q.viewportSize()).width} wide`);
      await q.waitForTimeout(500);
    }
  }
  await small.close();
});

await test("he gets out of the way of the pieces on the cutting floor, while they fall and when they lie there", {}, async (p) => {
  const small = await browser.newContext({ ...phone, viewport: { width: 390, height: 664 } });
  await small.addInitScript(() => { window.drawAnyway = true; });
  const pages = [p, await small.newPage()];
  await p.setViewportSize({ width: 1366, height: 650 });
  await pages[1].goto(BASE, { waitUntil: "load" });
  await pages[1].waitForTimeout(900);
  for (const q of pages) {
    const [fell, lies, pieces] = await q.evaluate(async () => {
      const floor = document.querySelector("[data-floor]"), rider = document.querySelector("[data-rider]"), dock = document.querySelector(".dock");
      const go = (into) => scrollTo({ top: floor.getBoundingClientRect().top + scrollY - dock.getBoundingClientRect().top + into, behavior: "instant" });
      const over = () => {
        const r = rider.getBoundingClientRect(), k = r.width / 214, him = { left: r.left + 14 * k, right: r.left + 200 * k, top: r.top + 33 * k, bottom: Math.min(r.top + 186 * k, dock.getBoundingClientRect().top) };
        return !rider.hidden && him.bottom - him.top > 3 && [...floor.querySelectorAll("b")].some((e) => { const b = e.getBoundingClientRect(); return b.left < him.right - 3 && b.right > him.left + 3 && b.top < him.bottom - 3 && b.bottom > him.top + 3; });
      };
      go(floor.offsetHeight * 0.8);
      let ms = 0, last = performance.now();
      for (const t0 = last; last - t0 < 4000; ) { const now = await new Promise(requestAnimationFrame); if (over()) ms += now - last; last = now; }
      const still = [];
      for (const into of [0.5, 0.65, 0.8, 0.95]) { go(floor.offsetHeight * into); await new Promise((r) => setTimeout(r, 700)); if (over()) still.push(into); }
      return [ms, still, floor.querySelectorAll("b").length];
    });
    assert.ok(pieces >= 7, `${pieces} pieces`);
    assert.ok(fell < 450, `in front of a falling piece for ${Math.round(fell)} ms`);
    assert.deepEqual(lies, [], "in front of one that lies there");
  }
  await small.close();
});

await test("the timeline’s names fit their clips, and pointing at one says the whole name", {}, async (p) => {
  for (const w of [900, 1024, 1280, 1440, 1920]) {
    await p.setViewportSize({ width: w, height: 800 });
    await p.waitForTimeout(700);
    const cutOff = await p.evaluate(() => [...document.querySelectorAll(".clips a[data-on]")].filter((a) => { const r = document.createRange(); r.selectNodeContents(a.firstChild); const t = r.getBoundingClientRect(), b = a.getBoundingClientRect(); return a.textContent && (t.left < b.left + 2 || t.right > b.right - 2); }).map((a) => a.textContent));
    assert.deepEqual(cutOff, [], `${w} wide`);
  }
  const a = await p.locator('.clips a[href="#wont"]').boundingBox();
  await p.mouse.move(a.x + a.width / 2, a.y + a.height / 2);
  assert.match(await p.locator("[data-tip]").innerText(), /^What it won’t do\s*\d:\d\d$/);
  await p.mouse.down();
  await p.mouse.move(a.x + a.width / 2 + 160, a.y + a.height / 2, { steps: 6 });
  assert.equal(await p.evaluate(() => String(getSelection())), "", "dragging it selects nothing");
  await p.mouse.up();
  await p.mouse.move(300, 300);
  assert.ok(await p.locator("[data-tip]").isHidden());
});

await test("no WebGL: the plain version, and everything still answers", {}, async (p, context) => {
  const q = await context.newPage();
  await q.addInitScript(() => { HTMLCanvasElement.prototype.getContext = new Proxy(HTMLCanvasElement.prototype.getContext, { apply: (f, t, a) => (a[0] === "webgl2" ? null : Reflect.apply(f, t, a)) }); });
  await q.goto(BASE, { waitUntil: "load" });
  await q.waitForTimeout(1500);
  assert.ok(!(await q.evaluate(() => document.documentElement.classList.contains("live"))));
  assert.equal(await q.locator(".beat .h2").evaluateAll((els) => els.filter((e) => e.checkVisibility()).length), 5);
  await ask(q, "cut the pauses");
  assert.match(await said(q), /^Cut 7 pauses/);
});

await test("no graphics chip: the plain version, without a jolt", {}, async () => {
  const context = await browser.newContext({ viewport: { width: 390, height: 664 } }), q = await context.newPage();
  await q.addInitScript(() => { window.jolts = 0; new PerformanceObserver((l) => { for (const e of l.getEntries()) window.jolts += e.value; }).observe({ type: "layout-shift", buffered: true }); });
  await q.goto(BASE, { waitUntil: "load" });
  await q.waitForTimeout(2500);
  const soft = await q.evaluate(() => !document.documentElement.classList.contains("live"));
  if (process.env.BASE) return context.close();                       // a development build always draws
  assert.ok(soft, "drawn by the processor, so it is the plain version");
  assert.ok((await q.evaluate(() => window.jolts)) < 0.01, "nothing moved");
  await context.close();
});

await test("the graphics give out halfway: the plain version, in the same place", {}, async (p) => {
  await p.evaluate(() => scrollTo({ top: document.querySelector("#price").offsetTop - 80, behavior: "instant" }));
  await p.waitForTimeout(600);
  await p.evaluate(() => document.querySelector("[data-gl]").getContext("webgl2").getExtension("WEBGL_lose_context").loseContext());
  await p.waitForTimeout(900);
  assert.ok(!(await p.evaluate(() => document.documentElement.classList.contains("live"))));
  assert.ok(await p.locator("#price-h").evaluate((e) => { const r = e.getBoundingClientRect(); return r.top > 0 && r.bottom < innerHeight; }), "still at the price");
  await ask(p, "cut the pauses");
  assert.match(await said(p), /^Cut 7 pauses/);
});

await test("no JavaScript: every word, the price, and the way to the App Store", { javaScriptEnabled: false }, async (p) => {
  const text = await p.locator("body").innerText();
  for (const s of ["Edit a video", "It cuts the pauses.", "It keeps the best", "steady pace", "Add stock footage", "$19.99", "We’re Sid and Peter", "How does it know my style?", "Engineered by Nerodyn"]) assert.ok(text.includes(s), s);
  assert.ok(await p.locator('a[href*="apps.apple.com"]').first().isVisible());
  assert.ok(await p.locator("[data-dock]").isHidden());
});

await test("nothing sticks out sideways, at any width", {}, async (p) => {
  for (const [w, h] of [[320, 568], [360, 740], [375, 667], [390, 844], [430, 932], [600, 900], [768, 1024], [844, 390], [900, 700], [1024, 768], [1280, 720], [1440, 900], [1920, 1080], [2560, 1300]]) {
    await p.setViewportSize({ width: w, height: h });
    await p.waitForTimeout(700);
    const over = await p.evaluate(() => { const W = document.documentElement.clientWidth; return document.documentElement.scrollWidth > W ? document.documentElement.scrollWidth - W : 0; });
    assert.equal(over, 0, `${w} wide sticks out by ${over}`);
  }
});

await test("nor in the cuts that change its size", {}, async (p) => {
  await p.waitForTimeout(1500); // the opening cut is over: its words slide in from the side
  for (const cut of ["biggest", "biggest,caps", "biggest,punchy", "one-word,biggest", "three-words,caps,biggest", "big-logo,biggest", "15s,biggest,caps", "pop:5+minutes,biggest", "no-top,biggest"]) for (const [w, h] of [[320, 568], [390, 664], [900, 700], [1440, 900]]) {
    await p.setViewportSize({ width: w, height: h });
    await p.evaluate((c) => { location.hash = c; }, cut);
    await p.waitForTimeout(350);
    const r = await p.evaluate(() => { const W = document.documentElement.clientWidth, g = document.querySelector(".intro .btn"), d = document.querySelector("[data-dock]").getBoundingClientRect(); return { over: document.documentElement.scrollWidth - W, button: !g.checkVisibility() || g.getBoundingClientRect().bottom <= d.top }; });
    assert.ok(r.over <= 0 && r.button, `${cut} at ${w}x${h}: ${JSON.stringify(r)}`);
  }
});

await browser.close();
server?.close();
console.log(`\n${passed} passed, ${failed} failed`);
process.exit(failed ? 1 : 0);
