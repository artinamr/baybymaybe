// Drives the built page the way a visitor would, in a real browser.
//
//   npm run build && npm run test:browser          (needs Playwright with Chromium)
//   BASE=http://localhost:4400/ npm run test:browser   to test a server that is already up
//   … -- --part=1/3                                    a third of it (run the parts side by side)
//   … -- --only=price                                  the tests with that in their name
import assert from "node:assert/strict";
import { createRequire } from "node:module";

let playwright;
try { playwright = createRequire(import.meta.url)("playwright"); } catch { try { playwright = await import("playwright"); } catch { console.log("Playwright isn’t installed here, so the browser tests were skipped."); process.exit(0); } }
const only = process.argv.find((a) => a.startsWith("--only="))?.slice(7);
const [part, parts] = (process.argv.find((a) => a.startsWith("--part="))?.slice(7) ?? "1/1").split("/").map(Number);
// A server of its own for the site as it was built. (Importing build.mjs would build it again.)
let server;
if (!process.env.BASE) {
  const port = 4416 + part;
  const { spawn } = await import("node:child_process");
  server = spawn(process.execPath, [new URL("serve.mjs", import.meta.url).pathname, String(port)], { stdio: ["ignore", "pipe", "inherit"] });
  await new Promise((r) => server.stdout.once("data", r));
  process.env.BASE = `http://localhost:${port}/`;
}
const BASE = process.env.BASE;
const browser = await playwright.chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });

let failed = 0, passed = 0, count = 0;
async function test(name, options, fn) {
  if ((only && !name.includes(only)) || count++ % parts !== part - 1) return;
  const { hash = "", soft = false, ...ctx } = options;
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, ...ctx });
  if (!soft) await context.addInitScript(() => { window.drawAnyway = true; });   // there is no graphics chip on a test machine
  const page = await context.newPage(), errors = [], outside = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  page.on("request", (r) => { const u = new URL(r.url()); if (/^https?:$/.test(u.protocol) && u.origin !== new URL(BASE).origin) outside.push(r.url()); });
  try {
    await page.goto(BASE + hash, { waitUntil: "load" });
    await page.waitForTimeout(700);
    await fn(page, context);
    assert.deepEqual(errors, [], "no errors in the console");
    assert.deepEqual(outside, [], "no request leaves the site");
    passed++; console.log(`ok    ${name}`);
  } catch (e) { failed++; console.log(`FAIL  ${name}\n      ${String(e.message).split("\n").slice(0, 12).join("\n      ")}`); }
  await context.close();
}

const phone = { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 };
const SIZES = [[320, 568], [360, 740], [375, 667], [390, 844], [430, 932], [600, 900], [768, 1024], [844, 390], [900, 700], [1024, 768], [1280, 720], [1440, 900], [1920, 1080], [2560, 1300]];
const WHOLE = "top style ask kinds editor price privacy people questions end";
const TRIES = ["Make it punchier", "Make the captions bigger", "Cut the pauses", "Put the price first", "Cut it to 15 seconds"];

const said = (p) => p.locator("[data-result] .said").innerText();
const hash = (p) => p.evaluate(() => decodeURIComponent(location.hash));
const order = (p) => p.evaluate(() => [...document.querySelectorAll("#main > :not([hidden]):not([data-pause])")].map((e) => e.id || "?").join(" "));
/** The page as words and order, for comparing one cut with another. */
const cutOf = (p) => p.evaluate(() => JSON.stringify([...document.querySelectorAll("#main [data-clip], #main [data-pause]")].map((e) => [e.id || e.dataset.clip || "pause", e.closest("[hidden]") !== null, e.dataset.clip ? [...e.querySelectorAll("[data-short]")].map((x) => x.textContent) : 0])) + ["caps", "lower", "words", "logo", "punchy", "pauses", "still", "theme", "pop", "fifteen"].map((k) => `${k}=${document.documentElement.dataset[k]}`) + getComputedStyle(document.documentElement).getPropertyValue("--cap"));
const settled = (p) => p.waitForFunction(() => !document.documentElement.dataset.wipe);
const ask = async (p, text) => {
  await p.evaluate((t) => { const i = document.querySelector("#q"); i.readOnly = false; i.value = t; document.querySelector("[data-form]").requestSubmit(); }, text);
  await p.waitForTimeout(60);
  await settled(p);
  await p.waitForTimeout(90);
};
const go = async (p, sel, more = -64) => { await p.evaluate(([s, more]) => scrollTo({ top: document.querySelector(s).getBoundingClientRect().top + scrollY + more, behavior: "instant" }), [sel, more]); await p.waitForTimeout(120); };
const seconds = (p) => p.evaluate(() => { const [m, s] = document.querySelector("[data-total]").textContent.split(":").map(Number); return m * 60 + s; });
const up = (p) => p.waitForSelector("html.up", { state: "attached", timeout: 20000 });

// ---- asking for edits ------------------------------------------------------------------------------------

await test("every suggestion makes its cut, says so, and undoes back to the same page", {}, async (p) => {
  const before = await cutOf(p);
  assert.deepEqual(await p.locator("[data-ask] span").allInnerTexts(), TRIES);
  for (const [text, token, words] of [
    [TRIES[0], "#punchy", /^Cut \d+ words\. This page is now [\d.]+ s, down from [\d.]+ s\.$/],
    [TRIES[1], "#bigger", /^Made the headlines up to 18% bigger\.$/],
    [TRIES[2], "#no-pauses", /^Cut 9 pauses, 10\.80 s in total\. This page is now [\d.]+ s, down from [\d.]+ s\.$/],
    [TRIES[3], "#price-first", /^Moved Price to the front\.$/],
    [TRIES[4], "#15s", /^Cut it to 1[345]\.\d\d s, down from [\d.]+ s\./],
  ]) {
    await p.locator(`#ask [data-ask="${text}"]`).evaluate((b) => b.click());     // the button on the page, not the box
    await settled(p);
    await p.waitForTimeout(120);
    assert.match(await said(p), words);
    assert.equal(await hash(p), token);
    assert.notEqual(await cutOf(p), before);
    await ask(p, "undo");
    assert.equal(await hash(p), "");
    assert.equal(await cutOf(p), before, `${text}, undone`);
  }
});

await test("“make it pop” finds the words, wherever you are", {}, async (p) => {
  for (const id of ["top", "style", "ask", "kinds", "editor", "price", "privacy", "people", "questions", "end"]) {
    if (id !== "top") await go(p, `#${id}`);
    await ask(p, "make it pop");
    assert.match(await said(p), /^Highlighted “.+”\.$/, id);
    assert.ok(await p.evaluate((id) => { const r = (id === "top" ? document.querySelector("#h1") : document.getElementById(id)).querySelector(".pop")?.getBoundingClientRect(); return r && r.top > 0 && r.bottom < innerHeight; }, id), `${id}: where you can see it`);
    await ask(p, "undo");
  }
  await ask(p, "highlight unicorns");
  assert.match(await said(p), /can’t find “unicorns”/);
  for (const chip of await p.locator("[data-chips] button").allInnerTexts()) { await ask(p, `highlight ${chip}`); assert.match(await said(p), /^Highlighted/, chip); }
});

await test("a cut is a link: opening it gives the same page", {}, async (p, context) => {
  for (const t of ["cut the pauses", "bigger", "price first", "highlight 29 seconds", "cut sid and peter", "all caps"]) await ask(p, t);
  const list = await hash(p), here = await cutOf(p);
  assert.equal(list, "#no-pauses,bigger,price-first,pop:29+seconds,no-people,caps");
  const other = await context.newPage();
  await other.goto(BASE + (await p.evaluate(() => location.hash)), { waitUntil: "load" });
  await other.waitForTimeout(700);
  assert.equal(await cutOf(other), here);
  assert.equal(await other.evaluate(() => document.querySelector("#main > :not([hidden])").id), "price");
  await other.locator("[data-undo]").click();
  await other.waitForTimeout(1200);
  assert.equal(await hash(other), "", "undo on a shared cut goes back to the whole page");
});

await test("the numbers it gives are the numbers on its clock, and they add up", {}, async (p) => {
  await go(p, "#style");
  await p.locator('[data-pick="pace"]').click();      // two more words on the page
  await go(p, "#price");
  await p.locator("#n").fill("40");                   // and a longer answer
  await p.waitForTimeout(200);
  await ask(p, "cut the pauses");
  const [cut, now, was] = (await said(p)).match(/[\d.]+(?= s\b)/g).map(Number);
  assert.equal(cut, 10.8);
  assert.ok(Math.abs(was - now - cut) < 0.015, `${was} - ${now} is not ${cut}`);
  assert.equal(await seconds(p), Math.floor(now));
});

await test("it says when it can’t, and never makes things up", {}, async (p) => {
  for (const [text, words] of [["make me a sandwich", /I only know this page/], ["add b-roll of cats", /needs your clips/], ["does it work on android", /iPhone/i], ["how much is it", /\$19\.99/], ["make it go viral", /Nobody can promise that/], ["who made this website", /Nerodyn/]]) {
    await ask(p, text);
    assert.match(await p.locator("[data-panel]").innerText(), words, text);
  }
  assert.equal(await hash(p), "");
});

await test("parts go where you put them", {}, async (p) => {
  assert.equal(await order(p), WHOLE);
  for (const [text, words, want] of [
    ["put the questions before the price", /^Moved “Questions” to just before “Price”\.$/, "top style ask kinds editor questions price privacy people end"],
    ["swap your style and the price", /^Swapped “Your style” and “Price”\.$/, "top price ask kinds editor style privacy people questions end"],
    ["move sid and peter up", /^Moved “Sid and Peter” to just before “Privacy”\.$/, "top style ask kinds editor price people privacy questions end"],
    ["cut everything after the price", /^Cut 3 parts, [\d.]+ s in total\./, "top style ask kinds editor price end"],
    ["cut everything before the questions", /^Cut 9 parts, [\d.]+ s in total\./, "questions end"],
  ]) {
    await ask(p, text);
    assert.match(await said(p), words);
    assert.equal(await order(p), want, text);
    const link = await hash(p);
    await ask(p, "undo");
    assert.equal(await order(p), WHOLE, `${text}, undone`);
    await p.evaluate((h) => { location.hash = h; }, link);
    await p.reload({ waitUntil: "load" });
    await p.waitForTimeout(400);
    assert.equal(await order(p), want, `${text}, as a link`);
    await ask(p, "undo everything");
  }
  await ask(p, "price first"); await ask(p, "sid and peter first"); await ask(p, "price first");
  assert.equal(await order(p), "price people top style ask kinds editor privacy questions end", "asked again, it goes in front again");
  await ask(p, "price first");
  assert.equal(await said(p), "“Price” is already first.");
});

await test("a length you ask for is a length you get", {}, async (p) => {
  const whole = await seconds(p);
  for (const [text, least, most] of [["make it a minute", 45, 60], ["make it 30 seconds", 20, 30], ["cut it to 15 seconds", 13, 15], ["cut this in half", whole / 3, whole / 2], ["cut 10 seconds", whole - 20, whole - 10], ["2x", whole / 2 - 1, whole / 2 + 1]]) {
    await ask(p, text);
    const is = await seconds(p);
    assert.ok(is >= least - 1 && is <= most, `${text}: ${is} s, from ${whole} s`);
    await ask(p, "undo");
    assert.equal(await seconds(p), whole);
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
  assert.equal((await shown()).length, 11);
  await p.locator("[data-result] .x").click();
  await p.keyboard.press("Control+Shift+z");
  await p.waitForTimeout(1200);
  assert.deepEqual(await shown(), ["price", "end"], "redo");
  await ask(p, "make it longer");
  assert.match(await p.locator("[data-chips]").innerText(), /Put the intro back/);
  await p.locator("[data-chips] button", { hasText: "Put the intro back" }).click();
  await p.waitForTimeout(1200);
  assert.deepEqual(await shown(), ["top", "price", "end"]);
});

await test("this is what is on the screen, and it is what we were talking about", {}, async (p) => {
  await go(p, "#price");
  await ask(p, "cut this part");
  assert.match(await said(p), /^Cut “Price”, /);
  await ask(p, "show me the questions");
  await ask(p, "actually, hide it");
  assert.equal(await hash(p), "#no-price,no-questions");
  await go(p, "#style");
  await ask(p, "cut it");                             // nothing was being talked about: it asks
  assert.equal(await said(p), "Cut what?");
  assert.match(await p.locator("[data-chips]").innerText(), /^Cut your style\n/);
  await ask(p, "cut it to 15 seconds");               // no parts in there to point at
  await ask(p, "cut this part");
  assert.equal(await said(p), "This is as short as it goes.");
});

await test("headlines one word a line, and three", {}, async (p) => {
  const lines = (sel) => p.evaluate((sel) => { const h = document.querySelector(sel), r = document.createRange(), ys = new Set(), w = document.createTreeWalker(h, 4); while (w.nextNode()) for (const m of w.currentNode.data.matchAll(/[^\s\u00a0]+/g)) { r.setStart(w.currentNode, m.index); r.setEnd(w.currentNode, m.index + m[0].length); ys.add(Math.round(r.getBoundingClientRect().top)); } return ys.size; }, sel);
  await ask(p, "one word at a time");
  assert.equal(await lines("#ask-h"), 5);             // Want it different? Just ask.
  assert.equal(await lines("#q-h"), 1);
  await ask(p, "three words per line");
  assert.equal(await lines("#ask-h"), 2);
});

await test("one word at a time: that is how the film says it", { hash: "#one-word" }, async (p) => {
  await up(p);
  const got = await p.evaluate(async () => {
    const y0 = document.querySelector("#how").getBoundingClientRect().top + scrollY, out = [];
    for (let f = -0.28; f < 2; f += 0.03) {
      scrollTo({ top: y0 + f * innerHeight, behavior: "instant" });
      for (let i = 0; i < 9; i++) await new Promise(requestAnimationFrame);
      const on = [...document.querySelectorAll(".beat .w")].filter((e) => e.checkVisibility({ visibilityProperty: true }));
      if (on.length > 1) out.push(`${on.length} at once`);
      if (on.length) out.push(on[0].textContent);
    }
    return out.filter((w, i) => w !== out[i - 1]).join(" ");
  });
  assert.equal(got, "Put it all in. Fluff a line? Say it again. Dead air, gone.");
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

await test("while the line crosses, the bars stay where they are and the page is never half a page", {}, async (p) => {
  await go(p, "#style");
  await p.waitForTimeout(500);
  const r = await p.evaluate(async () => {
    const at = (s) => { const b = document.querySelector(s).getBoundingClientRect(); return [b.left, b.top, b.width, b.height].map(Math.round).join(); }, was = [at("[data-top]"), at("[data-dock]")], xs = [], y = scrollY;
    document.querySelector('[data-ask="Make the captions bigger"]').click();
    const t0 = performance.now();
    while (performance.now() - t0 < 1500) {
      await new Promise(requestAnimationFrame);
      const line = document.getAnimations().find((a) => a.effect?.pseudoElement === "::view-transition-new(sweep)");
      if (line) xs.push(line.effect.getComputedTiming().progress ?? 1);
    }
    return { moved: was.join("|") !== [at("[data-top]"), at("[data-dock]")].join("|"), xs, steady: xs.every((x, i) => !i || x >= xs[i - 1] - 1e-6), after: Math.abs(scrollY - y), bars: document.querySelector("html").dataset.wipe ?? "" };
  });
  assert.ok(r.xs.length > 2, "the line was there");
  assert.ok(r.steady, "it only goes one way");
  assert.equal(r.moved, false);
  assert.equal(r.bars, "", "and it is gone afterwards");
});

// ---- the parts of the page -----------------------------------------------------------------------------------

await test("the style card: change it, and cut this page the same way", {}, async (p) => {
  await go(p, "#style");
  await p.locator('[data-pick="pace"]').click();
  assert.equal(await p.locator('[data-pick="pace"]').innerText(), "quick pace");
  assert.equal(await p.locator('[data-out="pace"]').innerText(), "second and a half");
  assert.equal(await p.locator(".look-run b").count(), 4, "more cuts at a quicker pace");
  await p.locator('[data-pick="words"]').focus();
  await p.keyboard.press("Enter");
  await p.locator('[data-pick="case"]').focus();
  await p.keyboard.press("Space");
  await p.waitForTimeout(7300);
  assert.equal(await p.locator(".look-c span").innerText(), "this", "one word, in lowercase");
  await p.locator("[data-style-same]").click();
  await p.waitForTimeout(1200);
  assert.equal(await hash(p), "#faster,one-word,lower");
  await p.locator("[data-style-same]").click();
  assert.match(await said(p), /already cut the way the card says/);
});

await test("the price answers any number, and never one Cobble can’t make", {}, async (p) => {
  await go(p, "#price");
  assert.equal(await p.locator("#n").getAttribute("max"), "50", "Pro makes 50 a month, so nobody can ask for more");
  const at = async (n, m = 60) => {
    await p.locator("#n").evaluate((e, v) => { e.value = v; e.dispatchEvent(new Event("input")); }, n);
    await p.locator("#m").evaluate((e, v) => { e.value = v; e.dispatchEvent(new Event("input")); }, m);
    return [await p.locator("[data-back]").innerText(), await p.locator(".plan[data-on]").getAttribute("data-plan"), await p.locator(".plan[data-on] .this").innerText()];
  };
  assert.deepEqual(await at(1), ["55 min", "free", "Your 1 a month, for nothing."]);
  assert.deepEqual(await at(3), ["2 h 45 min", "free", "Your 3 a month, for nothing."]);
  assert.deepEqual(await at(4), ["3 h 40 min", "pro", "Your 4 a month, at about $5 each."]);
  assert.deepEqual(await at(20, 180), ["58 h 20 min", "pro", "Your 20 a month, at about $1 each."]);
  assert.deepEqual(await at(50, 30), ["20 h 50 min", "pro", "Your 50 a month, at about 40 cents each."]);
  assert.deepEqual(await at(400), await at(50), "past the end is the end");
  assert.equal(await p.locator("#n").getAttribute("aria-valuetext"), "50 videos a month");
  assert.equal(await p.locator(".plan[data-on]").count(), 1);
});

await test("the editor: four things to do, one screen each", {}, async (p) => {
  await go(p, "#editor");
  const now = () => p.evaluate(() => [[...document.querySelectorAll("[data-screens] img")].map((e) => getComputedStyle(e).visibility === "visible"), [...document.querySelectorAll("[data-tab]")].map((e) => e.getAttribute("aria-current") === "true")]);
  const h = await p.evaluate(() => document.querySelector("#editor").offsetHeight);
  for (let i = 0; i < 4; i++) {
    await p.locator(`[data-tab="${i}"]`).click();
    await p.waitForTimeout(350);
    const want = [0, 1, 2, 3].map((k) => k === i);
    assert.deepEqual(await now(), [want, want]);
    assert.equal(await p.evaluate(() => document.querySelector("#editor").offsetHeight), h, "nothing below it moves");
  }
});

const kindsOn = (p) => p.evaluate(() => [...document.querySelectorAll(".kind-v")].map((e) => "on" in e.dataset && !e.querySelector("video").paused));
const allKinds = (p, on) => p.waitForFunction((on) => [...document.querySelectorAll(".kind-v")].every((e) => "on" in e.dataset === on), on, { timeout: 15000 });

await test("three kinds of video, each cut once when you get there", {}, async (p) => {
  assert.deepEqual(await kindsOn(p), [false, false, false]);
  await go(p, "#kinds");
  await allKinds(p, true);
  await go(p, "#questions");
  await allKinds(p, false);
  await go(p, "#kinds");
  await allKinds(p, true);                   // you left before the end, so they start again
  // The line under each is where its film is: in the clip that is on.
  await p.waitForFunction(() => document.querySelector('[data-kind="talk"] video').currentTime > 1.4, null, { timeout: 15000 });
  const line = await p.evaluate(() => { const k = document.querySelector('[data-kind="talk"]'), v = k.querySelector("video"), bits = [...k.querySelector(".k-row").children], on = bits.findIndex((b) => b.hasAttribute("data-on")), h = k.querySelector(".kind-h").getBoundingClientRect(), b = bits[on].getBoundingClientRect(); return { on, t: v.currentTime, in: h.left >= b.left - 2 && h.left <= b.right + 2, says: k.querySelector(".kind-c").textContent }; });
  assert.ok(line.on === 1 && line.in, `the line is in its clip: ${JSON.stringify(line)}`);
  assert.ok(["building", "a startup", "together."].includes(line.says), `it says what they say then: ${line.says}`);
  await allKinds(p, false);
  await p.waitForTimeout(400);
  assert.deepEqual(await kindsOn(p), [false, false, false], "they play once and stop");
  assert.deepEqual(await p.evaluate(() => [...document.querySelectorAll(".kind-h")].map((e) => new DOMMatrix(getComputedStyle(e).transform).m41)), [0, 0, 0], "and the line is back at the start");
  await p.locator('[data-kind="song"] .kind-v').hover();
  await p.waitForFunction(() => "on" in document.querySelector('[data-kind="song"] .kind-v').dataset, null, { timeout: 5000 });
  assert.deepEqual(await kindsOn(p), [false, false, true], "point at one and it plays again");
});

await test("on a phone they are a row, and each starts when you swipe to it", phone, async (p) => {
  await go(p, "#kinds", 40);
  await p.waitForFunction(() => "on" in document.querySelector(".kind-v").dataset, null, { timeout: 15000 });
  for (const [i, id] of [[1, "voice"], [2, "song"]]) {
    assert.equal((await kindsOn(p))[i], false, `${id} hasn’t started`);
    await p.evaluate((i) => { const r = document.querySelector(".kinds"), k = r.children[i]; r.scrollTo({ left: k.offsetLeft - r.children[0].offsetLeft, behavior: "instant" }); }, i);
    await p.waitForFunction((i) => "on" in document.querySelectorAll(".kind-v")[i].dataset, i, { timeout: 8000 });
    assert.equal((await kindsOn(p))[i], true, `${id} starts`);
    await p.waitForFunction((i) => !("on" in document.querySelectorAll(".kind-v")[i - 1].dataset), i, { timeout: 8000 });
  }
  assert.ok(await p.evaluate(() => { const b = document.querySelectorAll(".kind")[2].getBoundingClientRect(); return b.left >= 0 && b.right <= innerWidth; }), "the last one is all there");
});

await test("their teaser plays once when you get there, stops when you press, and goes back to its picture", {}, async (p) => {
  const at = () => p.evaluate(() => { const e = document.querySelector("[data-us]"), v = e.querySelector("video"); return { on: "on" in e.dataset, runs: !v.paused, t: v.currentTime, says: e.querySelector("button").innerText.trim() || e.querySelector("button span").textContent }; });
  assert.equal(await p.evaluate(() => document.querySelector("[data-us] video").hasAttribute("src")), false, "nobody has asked for it yet");
  assert.equal((await at()).says, "Play our teaser");
  await go(p, "#people");
  await p.waitForFunction(() => document.querySelector("[data-us] video").currentTime > 0.4, null, { timeout: 15000 });
  assert.deepEqual([(await at()).on, (await at()).runs, (await at()).says], [true, true, "Pause"]);
  await p.locator("[data-us] button").focus();
  await p.keyboard.press("Enter");
  await p.waitForTimeout(250);
  const held = await at();
  assert.deepEqual([held.on, held.runs, held.says], [true, false, "Play our teaser"], "it stops where it is");
  await p.locator("[data-us]").click({ position: { x: 40, y: 40 } });
  await p.waitForTimeout(400);
  assert.ok((await at()).runs && (await at()).t >= held.t, "and goes on from there");
  await p.evaluate(() => { document.querySelector("[data-us] video").currentTime = 12.6; });
  await p.waitForFunction(() => !("on" in document.querySelector("[data-us]").dataset), null, { timeout: 8000 });
  assert.equal((await at()).says, "Watch it again");
  await p.locator("[data-us] button").click();
  await p.waitForFunction(() => { const v = document.querySelector("[data-us] video"); return !v.paused && v.currentTime < 3; }, null, { timeout: 5000 });
  await go(p, "#price");
  await p.waitForTimeout(400);
  assert.deepEqual([(await at()).on, (await at()).runs], [false, false], "leaving it stops it");
  await go(p, "#people");
  await p.waitForTimeout(700);
  assert.equal((await at()).runs, false, "you have seen it, so it waits to be asked");
});

await test("the questions open one at a time, and the page’s length follows", {}, async (p) => {
  await go(p, "#questions");
  const was = await seconds(p);
  await p.locator("#q-what summary").click();
  await p.waitForTimeout(300);
  assert.ok(await p.locator("#q-what .p").isVisible());
  assert.ok(await seconds(p) > was, "an open answer takes longer to read");
  await p.locator("#q-how summary").click();
  await p.waitForTimeout(300);
  assert.deepEqual(await p.evaluate(() => [...document.querySelectorAll("details[open]")].map((d) => d.id)), ["q-how"]);
  // Something else? The box opens with questions the list doesn't have, and it knows them all.
  await p.locator("[data-ask-here]").click();
  await p.waitForTimeout(200);
  assert.equal(await p.evaluate(() => document.activeElement.id), "q");
  const more = await p.locator("[data-chips] button").allInnerTexts(), listed = await p.locator(".faq summary").allInnerTexts();
  assert.ok(more.length === 4 && !more.some((t) => listed.includes(t)), more.join());
  for (const t of more) {
    await p.locator("[data-ask-here]").click();
    await p.locator(`[data-chips] button:text-is("${t}")`).click();
    await p.waitForTimeout(120);
    assert.doesNotMatch(await said(p), /I don’t know that one/, t);
  }
});

// ---- the film ------------------------------------------------------------------------------------------------

const reel = (p) => p.evaluate(() => { const v = document.querySelector(".reel-v"); return { on: !v.paused, at: v.currentTime, says: document.querySelector("[data-again]").textContent, shown: document.querySelector("[data-again]").checkVisibility({ opacityProperty: true }), controls: v.controls }; });
const film = (p, screens) => p.evaluate((f) => { const h = document.querySelector("#how"); scrollTo({ top: h.getBoundingClientRect().top + scrollY + f * innerHeight, behavior: "instant" }); }, screens);

await test("the reel plays by itself at the end of the film, and a press stops it", {}, async (p) => {
  await up(p);
  await film(p, 3.8);
  await p.waitForFunction(() => !document.querySelector(".reel-v").paused && document.querySelector(".reel-v").currentTime > 0.3, null, { timeout: 20000 });
  assert.deepEqual([(await reel(p)).shown, (await reel(p)).controls], [false, false], "nothing covers it while it plays");
  await p.locator("[data-again]").focus();
  await p.keyboard.press("Enter");
  await p.waitForTimeout(300);
  assert.deepEqual([(await reel(p)).on, (await reel(p)).says, (await reel(p)).shown], [false, "Play the reel", true]);
  await p.evaluate(() => scrollBy(0, 3)); await p.waitForTimeout(500);
  assert.equal((await reel(p)).on, false, "it stays stopped");
  await p.locator(".gate").click({ position: { x: 60, y: 120 } });
  await p.waitForTimeout(400);
  assert.equal((await reel(p)).on, true);
  await p.evaluate(() => scrollTo({ top: 0, behavior: "instant" }));
  await p.waitForTimeout(700);
  assert.deepEqual([(await reel(p)).on, (await reel(p)).at], [false, 0], "leaving it puts it back to the start");
});

/** The wall's two players, and the reel in the phone they follow. */
const bin = (p) => p.evaluate(() => ({ all: [...document.querySelectorAll("video.bin")].map((v) => ({ runs: !v.paused, t: v.currentTime })), reel: (({ paused, currentTime }) => ({ runs: !paused, t: currentTime }))(document.querySelector(".live-reel")) }));
const binUp = (p) => p.waitForFunction(() => { const v = [...document.querySelectorAll("video.bin")], r = document.querySelector(".live-reel"); return v.length === 2 && !r.paused && v.some((x) => !x.paused && x.currentTime > 0.2); }, null, { timeout: 25000 });

await test("the wall plays with the reel in the phone, and cuts when it cuts", {}, async (p) => {
  const asked = []; p.on("request", (r) => { if (/wall/.test(r.url())) asked.push(r.url()); });
  await up(p);
  await binUp(p);
  // Watch it for the first few cuts: each time, the other player takes over from its first frame.
  const turns = await p.evaluate(async (CUTS) => {
    const v = [...document.querySelectorAll("video.bin")], r = document.querySelector(".live-reel"), out = [];
    let ran = v.map((x) => !x.paused);
    for (const end = performance.now() + 11000; performance.now() < end && out.length < 3; await new Promise(requestAnimationFrame)) {
      const runs = v.map((x) => !x.paused), next = runs.findIndex((on, i) => on && !ran[i]);
      if (next >= 0) out.push({ reel: r.currentTime, from: v[next].currentTime, due: CUTS.reduce((a, c) => (Math.abs(c - r.currentTime) < Math.abs(a - r.currentTime) ? c : a)) });
      ran = runs;
    }
    return out;
  }, [0.97, 2.57, 4.1, 5.03, 6.4, 7.8, 10, 11.63, 13.13, 14.5]);
  assert.ok(turns.length >= 2, `it cut ${turns.length} times`);
  for (const t of turns) assert.ok(t.reel - t.due > -0.02 && t.reel - t.due < 0.5 && t.from < 0.5, `a cut due at ${t.due} s came at ${t.reel.toFixed(2)} s, from ${t.from.toFixed(2)}`);
  // Stop the reel and the wall stops with it; start it and it goes on.
  await p.locator("[data-dev-play]").click();
  await p.waitForTimeout(500);
  const held = await bin(p);
  assert.deepEqual([held.reel.runs, ...held.all.map((v) => v.runs)], [false, false, false]);
  await p.locator("[data-dev-play]").click();
  await binUp(p);
  // Down into the film it stops too, and the page asked for its video once.
  await film(p, 0.6);
  await p.waitForTimeout(600);
  assert.deepEqual((await bin(p)).all.map((v) => v.runs), [false, false]);
  assert.ok(asked.length <= 1, `${asked.length} requests for it`);
});

await test("the phone at the top works: play, drag its clips, and its box is the box here", {}, async (_, context) => {
  for (const [w, h] of [[1440, 900], [1024, 700], [390, 844]]) {
    const q = await context.newPage(), reelAt = () => q.evaluate(() => { const v = document.querySelector(".live-reel"); return [!v.paused, v.currentTime]; });
    await q.setViewportSize({ width: w, height: h });
    await q.goto(BASE, { waitUntil: "load" });
    await up(q);
    if (w < 900) { await q.evaluate(() => scrollTo({ top: 120, behavior: "instant" })); await q.waitForTimeout(300); }
    // Whatever lies over it lets you through to it.
    for (const s of ["[data-dev-play]", "[data-tl]"]) assert.ok(await q.evaluate((s) => { const b = document.querySelector(s).getBoundingClientRect(); return Boolean(document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2)?.closest(s)); }, s), `${s} can be pressed at ${w} by ${h}`);
    const play = q.locator("[data-dev-play]");
    const runs = () => q.waitForFunction(() => { const v = document.querySelector(".live-reel"); return !v.paused && v.currentTime > 0.2; }, null, { timeout: 25000 });
    await runs();                      // it starts by itself, once
    for (const again of [true, false]) {
      await play.click();
      await q.waitForTimeout(250);
      assert.equal((await reelAt())[0], false, "a press stops it");
      if (again) { await play.click(); await runs(); }
    }
    const [, t] = await reelAt();
    // Drag its clips to the left, and the reel goes forward.
    const b = await q.locator("[data-tl]").boundingBox(), x = b.x + b.width * 0.8, y = b.y + b.height / 2;
    await q.mouse.move(x, y); await q.mouse.down(); await q.mouse.move(x - b.width * 0.5, y, { steps: 6 }); await q.mouse.up();
    await q.waitForTimeout(300);
    assert.ok((await reelAt())[1] > t + 1, `dragged from ${t.toFixed(1)} s to ${(await reelAt())[1].toFixed(1)} s`);
    assert.equal((await reelAt())[0], false, "it was standing still, so it stays where you put it");
    if (w >= 900) { await q.locator("[data-dev-ask]").click(); assert.equal(await q.evaluate(() => document.activeElement.id), "q"); }
    await q.close();
  }
});

await test("come back to the top and its reel carries on, unless you stopped it", {}, async (_, context) => {
  for (const [width, height] of [[1440, 900], [390, 844]]) {
    const p = await context.newPage();
    await p.setViewportSize({ width, height });
    await p.goto(BASE, { waitUntil: "load" });
    const at = () => p.evaluate(() => document.querySelector(".live-reel").currentTime);
    const runs = (on) => p.waitForFunction((on) => document.querySelector(".live-reel").paused !== on, on, { timeout: 20000 });
    const to = (f) => p.evaluate((f) => scrollTo({ top: f * innerHeight, behavior: "instant" }), f);
    await runs(true);
    await p.waitForTimeout(900);
    await to(1.2); await runs(false);
    const t = await at();
    assert.ok(t > 0.4, `it had played ${t} s`);
    await p.waitForTimeout(500);
    assert.equal(await at(), t, "it stands still while you are away");
    await to(0); await runs(true);
    const now = await at();
    assert.ok(now >= t - 0.05 && now < t + 1.5, `it stopped at ${t} and went on from ${now}`);
    await p.locator("[data-dev-play]").click(); await runs(false);
    await to(1.2); await p.waitForTimeout(600);
    await to(0); await p.waitForTimeout(1000);
    assert.equal(await p.evaluate(() => document.querySelector(".live-reel").paused), true, "you stopped it, so it stays stopped");
    await p.close();
  }
});

await test("point at a clip on the wall while the reel stands still, and it plays", {}, async (p) => {
  await up(p);
  await binUp(p);
  await p.locator("[data-dev-play]").click();
  await p.waitForTimeout(700);
  // Somewhere on the wall there is one that plays: go over it until one does.
  let found = null;
  for (const [x, y] of [[820, 300], [760, 480], [880, 620], [1330, 260], [1360, 480], [1300, 700], [780, 160], [860, 760]]) {
    await p.mouse.move(x, y, { steps: 3 });
    await p.waitForTimeout(450);
    if ((await bin(p)).all.some((v) => v.runs)) { found = [x, y]; break; }
  }
  assert.ok(found, "none of them plays");
  assert.equal((await bin(p)).reel.runs, false, "and only that one");
  await p.mouse.move(300, 700, { steps: 3 });
  await p.waitForTimeout(400);
  assert.ok(!(await bin(p)).all.some((v) => v.runs), "it stops when you leave");
});

await test("without the wall’s video its stills still cut with the reel", {}, async (_, context) => {
  const q = await context.newPage(), clip = { x: 1290, y: 120, width: 150, height: 640 };
  await q.route(/\/video\/wall/, (r) => r.fulfill({ status: 200, contentType: "video/mp4", body: "" }));
  await q.goto(BASE, { waitUntil: "load" });
  await up(q);
  await q.waitForFunction(() => document.querySelector(".live-reel").currentTime > 8.4, null, { timeout: 30000 });
  // It stands still between two cuts, and has changed after the next.
  const a = await q.screenshot({ clip }); await q.waitForTimeout(200);
  const b = await q.screenshot({ clip });
  assert.ok(await q.evaluate(() => document.querySelector(".live-reel").currentTime) < 9.95, "this machine is too slow for this test");
  assert.ok(a.equals(b), "nothing moves between two cuts");
  await q.waitForFunction(() => document.querySelector(".live-reel").currentTime > 10.7, null, { timeout: 20000 });
  assert.ok(!(await q.screenshot({ clip })).equals(b), "and the cut changed it");
});

await test("the film counts down twenty clips and ends on the reel’s own length", {}, async (p) => {
  await up(p);
  const at = async (f) => { await film(p, f); await p.waitForTimeout(450); return p.evaluate(() => [document.querySelector("[data-work-n]").textContent, document.querySelector("[data-work-t]").textContent, document.querySelector(".beat[data-on]")?.dataset.beat, document.querySelector(".work-n").hasAttribute("data-done")]); };
  assert.deepEqual(await at(0.1), ["20", "0:00", "0", false]);
  const [n, , beat] = await at(1.2);
  assert.ok(n < 20 && n > 8, `${n} to go`);
  assert.equal(beat, "1");
  const [, t, last, done] = await at(3.04);
  assert.deepEqual([t, last, done], ["0:28", "3", true]);
  assert.deepEqual((await at(0.1)).slice(0, 2), ["20", "0:00"], "and back again");
});

await test("the film’s words keep clear of the phone and the footage, at any size you ask for", {}, async (_, context) => {
  for (const [w, h] of [[960, 600], [1366, 650], [1440, 900], [375, 553], [390, 664]]) for (const cut of ["", "#three-words,biggest,caps", "#one-word,biggest", "#no-top"]) {
    const q = await context.newPage();
    await q.setViewportSize({ width: w, height: h });
    await q.goto(BASE + cut, { waitUntil: "load" });
    await up(q);
    await q.waitForTimeout(150);
    const bad = await q.evaluate(async (cut) => {
      const how = document.querySelector("#how"), y0 = how.getBoundingClientRect().top + scrollY, out = [], big = innerWidth >= 900;
      const lines = (el) => { const r = document.createRange(), walk = document.createTreeWalker(el, 4), all = []; while (walk.nextNode()) if (walk.currentNode.data.trim()) { r.selectNodeContents(walk.currentNode); for (const b of r.getClientRects()) if (b.width > 1) all.push({ left: b.left, right: b.right, top: b.top + b.height * 0.14, bottom: b.bottom - b.height * 0.14 }); } return all; };
      for (const [n, f] of [...(big || cut ? [] : [[0, -0.02]]), [0, 0.1], [1, 1.2], [2, 2], [3, 2.74], [4, 3.8]]) {     // on a phone the first words come up while the phone still moves
        scrollTo({ top: y0 + f * innerHeight, behavior: "instant" });
        for (let i = 0; i < 90 && document.querySelector(".beat[data-on]")?.dataset.beat !== String(n); i++) await new Promise(requestAnimationFrame);   // the film runs a few frames behind the scroll
        for (let i = 0; i < 3; i++) await new Promise(requestAnimationFrame);
        const beat = document.querySelector(".beat[data-on]"), box = document.querySelector("[data-bezel]").getBoundingClientRect(), lane = document.querySelector(".lane").getBoundingClientRect(), bar = document.querySelector("[data-top]").getBoundingClientRect().bottom, dock = document.querySelector("[data-dock]").getBoundingClientRect().top;
        if (!beat) { if (f > 0) out.push(`${f}: no words`); continue; }
        for (const l of lines(beat)) {
          if (l.top < bar || l.bottom > dock || l.left < 0 || l.right > innerWidth) out.push(`${f}: off the screen`);
          if (l.right > box.left && l.left < box.right && l.bottom > box.top && l.top < box.bottom) out.push(`${f}: over the phone`);
          if (big && l.bottom > lane.top + 20 && l.top < lane.bottom - 14) out.push(`${f}: over the timeline`);
        }
      }
      return [...new Set(out)];
    }, cut);
    assert.deepEqual(bad, [], `${w} by ${h} ${cut}`);
    await q.close();
  }
});

await test("in the film no stone gets in the way of the words", {}, async (_, context) => {
  for (const [width, height] of [[390, 844], [600, 960], [768, 1024], [820, 1180], [1024, 700]]) {
    const p = await context.newPage();
    await p.setViewportSize({ width, height });
    await p.goto(BASE, { waitUntil: "load" });
    await up(p);
    await p.waitForFunction(() => document.querySelector("[data-gl]").classList.contains("on") || getComputedStyle(document.querySelector("[data-gl]")).opacity === "1");
    for (const f of [0.02, 0.6, 1.2]) {
      await p.evaluate((f) => scrollTo({ top: document.querySelector("#how").getBoundingClientRect().top + scrollY + f * innerHeight, behavior: "instant" }), f);
      await p.waitForTimeout(500);
      let still = await p.screenshot();
      for (let i = 0; i < 30; i++) { await p.waitForTimeout(150); const next = await p.screenshot(); if (next.equals(still)) break; still = next; }      // until nothing moves any more
      const boxes = await p.evaluate(() => [...document.querySelectorAll(".beat[data-on] > *")].map((b) => {
        const r = document.createRange();
        r.selectNodeContents(b);
        const all = [...r.getClientRects()], l = Math.max(0, Math.min(...all.map((x) => x.left))), t = Math.max(65, Math.min(...all.map((x) => x.top)));
        return { clip: { x: l, y: t, width: Math.min(innerWidth, Math.max(...all.map((x) => x.right))) - l, height: Math.max(...all.map((x) => x.bottom)) - t }, words: b.innerText.replace(/\s+/g, " ") };
      }));
      assert.ok(boxes.length, `${width} × ${height}, ${f} screens in: no words`);
      const look = (v) => p.evaluate((v) => { document.querySelector("[data-gl]").style.visibility = v; }, v);
      for (const { clip, words } of boxes) {
        const seen = await p.screenshot({ clip });
        await look("hidden");
        const bare = await p.screenshot({ clip });
        await look("");
        assert.ok(seen.equals(bare), `${width} × ${height}, ${f} screens in: something is drawn behind “${words}”`);
      }
    }
    await p.close();
  }
});

await test("whichever part comes first, it starts under the bar", {}, async (_, context) => {
  for (const [w, h] of [[390, 844], [1440, 900], [1366, 650]]) {
    const q = await context.newPage();
    await q.setViewportSize({ width: w, height: h });
    for (const cut of ["style-first", "ask-first", "kinds-first", "editor-first", "price-first", "privacy-first", "people-first", "questions-first", "no-top,no-how"]) {
      await q.goto("about:blank");
      await q.goto(BASE + "#" + cut, { waitUntil: "load" });
      await q.waitForFunction(() => document.querySelector("[data-lead]"));
      // To the top of its capitals: some headlines are pulled up to stand level with what is beside them.
      const room = await q.evaluate(() => { const h2 = document.querySelector("[data-lead] h2"); return Math.round(h2.getBoundingClientRect().top + 0.114 * parseFloat(getComputedStyle(h2).fontSize) - document.querySelector("[data-top]").getBoundingClientRect().bottom); });
      assert.ok(room >= 16, `${cut} at ${w} by ${h}: ${room}px under the bar`);
    }
    await q.close();
  }
});

await test("with the motion off and the opening cut, its phone goes too", { hash: "#no-top,still" }, async (p) => {
  await p.waitForTimeout(300);
  assert.equal(await p.evaluate(() => document.querySelector("[data-stage]").checkVisibility()), false);
  await ask(p, "bring the opening back");
  await p.waitForTimeout(300);
  assert.equal(await p.evaluate(() => document.querySelector("[data-stage]").checkVisibility()), true);
});

await test("the line and the page behind it cross the screen as one, whatever else is going on", {}, async (p) => {
  await up(p);
  const moving = async (say) => {
    await p.evaluate((say) => {
      window.seen = null;
      const look = () => { const all = document.getAnimations().filter((a) => a.effect.pseudoElement?.startsWith("::view-transition")); if (all.length > 2) window.seen = all.map((a) => ({ what: a.effect.pseudoElement, moves: [...new Set(a.effect.getKeyframes().flatMap((k) => Object.keys(k)))].filter((k) => !["offset", "computedOffset", "easing", "composite"].includes(k)), long: a.effect.getTiming().duration, ease: a.effect.getTiming().easing + a.effect.getKeyframes()[0].easing, at: a.startTime })); else requestAnimationFrame(look); };
      look();
      if (say === "undo") [...document.querySelectorAll("[data-panel] button")].find((b) => b.textContent === "Undo").click();
      else { const i = document.querySelector("#q"); i.value = say; i.form.requestSubmit(); }
    }, say);
    await p.waitForFunction(() => window.seen, null, { timeout: 5000 });
    return p.evaluate(() => window.seen);
  };
  for (const [say, on] of [["make it dark", "now"], ["undo", "was"]]) {
    const all = await moving(say);
    assert.deepEqual(all.map((a) => a.what).sort(), [`::view-transition-image-pair(${on})`, `::view-transition-${on === "now" ? "new" : "old"}(${on})`, "::view-transition-new(sweep)"].sort(), say);
    assert.deepEqual([...new Set(all.flatMap((a) => a.moves))], ["transform"], `${say}: only things the page can't hold up`);
    assert.equal(new Set(all.map((a) => [a.long, a.ease].join())).size, 1, `${say}: at one pace`);
    await p.waitForFunction(() => !document.documentElement.dataset.wipe, null, { timeout: 5000 });
    assert.equal(await p.evaluate(() => document.documentElement.style.viewTransitionName), "", "nothing is left behind");
  }
});

await test("under the film's screen the app's own is gone, and it's back when you go back", {}, async (p) => {
  await up(p);
  const seen = () => p.evaluate(() => [...document.querySelectorAll("[data-phone] .screen > *")].filter((e) => e.checkVisibility({ visibilityProperty: true })).map((e) => e.classList[0] ?? e.tagName).sort());
  const before = await seen();
  assert.ok(before.includes("live-reel") && before.includes("tl"));
  await p.evaluate(() => scrollTo(0, document.querySelector("#how").getBoundingClientRect().top + scrollY + innerHeight));
  await p.waitForFunction(() => document.querySelector("[data-phone]").hasAttribute("data-work"));
  await p.waitForTimeout(600);
  assert.deepEqual(await seen(), ["work"]);
  await p.evaluate(() => scrollTo(0, 0));
  await p.waitForFunction(() => !document.querySelector("[data-phone]").hasAttribute("data-work"));
  assert.deepEqual(await seen(), before);
});

await test("asking for bigger words never makes the film's smaller", {}, async (_, context) => {
  for (const [w, h] of [[390, 844], [1024, 700], [1440, 900], [1920, 1080]]) {
    const q = await context.newPage(), sizes = [];
    await q.setViewportSize({ width: w, height: h });
    for (const cut of ["", "#bigger", "#biggest"]) {
      await q.goto("about:blank");
      await q.goto(BASE + cut, { waitUntil: "load" });
      await up(q);
      sizes.push(await q.evaluate(() => parseFloat(getComputedStyle(document.querySelector(".beat .h2")).fontSize)));
    }
    assert.ok(sizes[1] >= sizes[0] - 0.7 && sizes[2] >= sizes[1] - 0.7, `${w} by ${h}: ${sizes.map((s) => s.toFixed(1)).join(", ")}`);
    await q.close();
  }
});

await test("a highlight is as tall as its line, and never covers the next", {}, async (_, context) => {
  for (const [w, h] of [[390, 844], [1440, 900]]) for (const words of ["edits it", "film it", "want it", "not a template"]) {
    const q = await context.newPage();
    await q.setViewportSize({ width: w, height: h });
    await q.goto(`${BASE}#pop:${words.replace(/ /g, "+")}`, { waitUntil: "load" });
    const got = await q.evaluate(() => [...document.querySelectorAll(".pop")].filter((e) => e.checkVisibility()).map((e) => { const h = e.closest("[data-h]"), s = parseFloat(getComputedStyle(h).fontSize); return e.getBoundingClientRect().height / s; }));
    assert.ok(got.length, `${words} is there`);
    for (const tall of got) assert.ok(tall < 0.95, `${words} at ${w}: ${tall.toFixed(2)} of its size`);
    await q.close();
  }
});

await test("“Skip to the page” goes to the first headline", {}, async (p) => {
  await p.keyboard.press("Tab");
  assert.equal(await p.evaluate(() => document.activeElement.className), "skip");
  await p.keyboard.press("Enter");
  assert.equal(await p.evaluate(() => document.activeElement.tagName), "H1");
});

await test("on a phone the film starts as soon as the opening’s words have gone by", { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true }, async (p) => {
  await up(p);
  const at = async (share) => {
    await p.evaluate((s) => { const how = document.querySelector("#how"); scrollTo({ top: (how.getBoundingClientRect().top + scrollY) * s, behavior: "instant" }); }, share);
    await p.waitForTimeout(700);
    return p.evaluate(() => { const box = (s) => { const r = document.querySelector(s).getBoundingClientRect(); return { top: Math.round(r.top), bottom: Math.round(r.bottom) }; }; return { phone: box("[data-phone]").top, words: box(".intro-t").bottom, bar: box("[data-top]").bottom, beat: document.querySelector(".beat[data-on]")?.dataset.beat ?? null, work: document.querySelector("[data-phone]").hasAttribute("data-work"), lane: document.querySelector(".lane").hasAttribute("data-on") }; });
  };
  const start = await at(0), some = await at(0.3), there = await at(1);
  assert.equal(start.phone - some.phone, start.words - some.words, "the phone goes up with the page");
  assert.deepEqual([some.work, some.lane, some.beat], [false, false, null], "and nothing of the film shows yet");
  assert.ok(there.words <= there.bar, "the opening's words are gone");
  assert.deepEqual([there.beat, there.work, there.lane], ["0", true, true]);
  assert.ok(there.phone < start.phone, "the phone is up, under the film's words");
});

// ---- scrolling ------------------------------------------------------------------------------------------------

await test("a wheel comes to rest on a finished picture, in the direction you were going", {}, async (p) => {
  await up(p);
  const rest = async () => { for (let y = -1, same = 0; same < 5;) { await p.waitForTimeout(120); const now = await p.evaluate(() => scrollY); same = now === y ? same + 1 : 0; y = now; } return p.evaluate(() => ({ y: Math.round(scrollY), at: [...document.querySelectorAll("#main > .sec:not([hidden])")].map((e) => [e.id, Math.round(e.getBoundingClientRect().top + scrollY - document.querySelector("[data-top]").offsetHeight)]) })); };
  await p.mouse.move(700, 400);
  const tops = Object.fromEntries((await rest()).at);
  await p.evaluate((y) => scrollTo({ top: y, behavior: "instant" }), tops.kinds);
  await p.waitForTimeout(200);
  for (let i = 0; i < 2; i++) { await p.mouse.wheel(0, 120); await p.waitForTimeout(40); }
  assert.ok(Math.abs((await rest()).y - tops.editor) < 4, "two notches down: the next part");
  await p.mouse.wheel(0, -120);
  assert.ok(Math.abs((await rest()).y - tops.kinds) < 4, "one back up: the one before");
  await p.evaluate((y) => scrollTo({ top: y + 260, behavior: "instant" }), tops.questions);
  await p.waitForTimeout(200);
  await p.mouse.wheel(0, 120);
  const { y } = await rest();
  assert.ok(y > tops.questions + 300, "inside the questions, which are taller than the screen, it leaves you be");
});

await test("a trackpad, the keys and a finger are left alone", {}, async (p) => {
  await up(p);
  await p.evaluate(() => scrollTo({ top: document.querySelector("#price").offsetTop - 300, behavior: "instant" }));
  await p.waitForTimeout(700);
  const y = await p.evaluate(() => scrollY);
  await p.evaluate(() => { for (let i = 0; i < 4; i++) dispatchEvent(new WheelEvent("wheel", { deltaY: 7, wheelDeltaY: -21, cancelable: true, bubbles: true })); });
  assert.equal(await p.evaluate(() => { const e = new WheelEvent("wheel", { deltaY: 9, cancelable: true, bubbles: true }); document.body.dispatchEvent(e); return e.defaultPrevented; }), false, "a trackpad scrolls by itself");
  await p.keyboard.press("PageDown");
  await p.waitForTimeout(1600);
  assert.ok(await p.evaluate((y) => scrollY > y + 300, y));
});

await test("every part stands in one picture on the usual screens", {}, async (p) => {
  for (const [w, h] of [[1440, 900], [1536, 730], [1920, 1080], [1280, 720]]) {
    await p.setViewportSize({ width: w, height: h });
    await p.waitForTimeout(400);
    const tall = await p.evaluate(() => {
      const see = document.querySelector("[data-dock]").getBoundingClientRect().top - document.querySelector("[data-top]").offsetHeight;
      return [...document.querySelectorAll("#main > .sec:not([hidden])")].filter((e) => e.id !== "questions" && e.offsetHeight > see + 14).map((e) => `${e.id} by ${Math.round(e.offsetHeight - see)}`);
    });
    assert.deepEqual(tall, [], `${w} by ${h}`);
  }
});

await test("one line down the left of the page, and one down the right", {}, async (p) => {
  for (const [w, h] of [[390, 844], [768, 1024], [1024, 768], [1440, 900], [1920, 1080]]) {
    await p.setViewportSize({ width: w, height: h });
    await p.waitForTimeout(350);
    const r = await p.evaluate(() => {
      const edge = parseFloat(getComputedStyle(document.querySelector(".foot .wrap")).paddingLeft), W = document.documentElement.clientWidth;
      const off = [...document.querySelectorAll("#main > .sec:not([hidden]) > .wrap, #main .slab > .wrap, .foot > .wrap, .top")].flatMap((e) => { const b = e.getBoundingClientRect(), s = getComputedStyle(e), l = b.left + parseFloat(s.paddingLeft), r = W - b.right + parseFloat(s.paddingRight); return Math.abs(l - edge) > 1 || Math.abs(r - edge) > 1 ? [`${e.closest("[id]")?.id || e.className}: ${l.toFixed(1)}, ${r.toFixed(1)}`] : []; });
      const heads = [...document.querySelectorAll("#main > .sec:not([hidden]) .h2")].filter((e) => !e.closest(".two-l") && !(innerWidth >= 900 && e.closest(".duo"))).map((e) => { const s = parseFloat(getComputedStyle(e).fontSize); return [e.id, e.getBoundingClientRect().left + s * 0.042 - edge]; }).filter(([, x]) => Math.abs(x) > 1);
      return { off, heads };
    });
    assert.deepEqual(r, { off: [], heads: [] }, `${w} wide`);
  }
});

await test("one orange button at a time", {}, async (p) => {
  const colour = () => p.evaluate(() => getComputedStyle(document.querySelector(".top .btn")).backgroundColor);
  const quiet = () => p.evaluate(() => document.querySelector("[data-top]").hasAttribute("data-quiet"));
  assert.ok(await quiet(), "the first screen has a big one of its own");
  const soft = await colour();
  await go(p, "#kinds");
  await p.waitForTimeout(300);
  assert.ok(!(await quiet()));
  assert.equal(await colour(), "rgb(246, 90, 36)");
  assert.notEqual(soft, "rgb(246, 90, 36)");
});

// ---- the dock ---------------------------------------------------------------------------------------------------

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

await test("the timeline: a click or a drag goes there, and the clips are links", {}, async (p) => {
  const track = await p.locator("[data-track]").boundingBox();
  await p.mouse.click(track.x + track.width * 0.62, track.y + 18);
  await p.waitForTimeout(300);
  const y = await p.evaluate(() => scrollY);
  assert.ok(y > 3000, `scrolled to ${y}`);
  const faq = p.locator('[data-clips] a[href="#questions"]');
  assert.match(await faq.getAttribute("aria-label"), /^Questions, \d+ seconds$/);
  await faq.focus();
  await p.keyboard.press("Enter");
  await p.waitForTimeout(300);
  assert.ok(await p.evaluate(() => Math.abs(document.querySelector("#questions").getBoundingClientRect().top - 64) < 60));
  const a = await p.locator('.clips a[href="#kinds"]').boundingBox();
  await p.mouse.move(a.x + a.width / 2, a.y + a.height / 2);
  assert.match(await p.locator("[data-tip]").innerText(), /^What it makes\s*\d:\d\d$/);
  await p.mouse.down();
  await p.mouse.move(a.x + a.width / 2 + 160, a.y + a.height / 2, { steps: 6 });
  assert.equal(await p.evaluate(() => String(getSelection())), "", "dragging it selects nothing");
  await p.mouse.up();
  await p.mouse.move(300, 300);
  assert.ok(await p.locator("[data-tip]").isHidden());
});

await test("the links at the top land on their part, right under the bar", {}, async (p) => {
  for (const id of ["how", "kinds", "price", "questions"]) {
    await p.locator(`.top nav a[href$="#${id}"]`).click();
    await p.waitForTimeout(450);
    assert.ok(await p.evaluate((id) => { const top = document.getElementById(id).getBoundingClientRect().top; return id === "how" ? top < 200 : Math.abs(top - 64) < 6; }, id), id);
    if (id !== "how") assert.equal(await p.locator(".top nav [aria-current]").getAttribute("href").then((h) => h.split("#")[1]), id);
  }
});

await test("keys: / asks, Escape closes, Ctrl+Z undoes", {}, async (p) => {
  await p.keyboard.press("/");
  assert.equal(await p.evaluate(() => document.activeElement.id), "q");
  assert.ok(await p.locator("[data-chips] button").count() >= 4, "it suggests edits");
  await p.keyboard.type("dark mode"); await p.keyboard.press("Enter");
  await p.waitForTimeout(1200);
  assert.equal(await p.evaluate(() => getComputedStyle(document.body).backgroundColor), "rgb(18, 17, 16)");
  await p.keyboard.press("Escape");
  assert.ok(await p.locator("[data-panel]").isHidden());
  await p.keyboard.press("Control+z");
  await p.waitForTimeout(1200);
  assert.equal(await p.evaluate(() => getComputedStyle(document.body).backgroundColor), "rgb(245, 244, 241)");
  assert.equal(await p.evaluate(() => localStorage.length), 0, "nothing is stored");
});

await test("he rides the playhead: always on the dock, never off the screen", phone, async (p) => {
  for (const [w, h] of [[390, 844], [1440, 900]]) {
    await p.setViewportSize({ width: w, height: h });
    await p.waitForTimeout(400);
    const bad = await p.evaluate(async () => {
      const max = document.documentElement.scrollHeight - innerHeight, out = [];
      for (const k of [0, 0.02, 0.3, 0.55, 0.8, 1]) {
        scrollTo({ top: max * k, behavior: "instant" });
        for (let i = 0; i < 3; i++) await new Promise(requestAnimationFrame);
        const him = document.querySelector("[data-rider]").getBoundingClientRect(), head = document.querySelector("[data-head]").getBoundingClientRect(), dock = document.querySelector("[data-dock]").getBoundingClientRect();
        if (him.left < 0 || him.right > innerWidth) out.push(`${k}: off the side`);
        if (Math.abs(him.left + him.width / 2 - head.left - head.width / 2) > 24) out.push(`${k}: not on the playhead`);
        if (him.bottom < dock.top - 8 || him.bottom > dock.bottom) out.push(`${k}: not on the dock`);
      }
      return out;
    });
    assert.deepEqual(bad, [], `${w} wide`);
  }
});

await test("a phone: ask with a tap, cut, undo", phone, async (p) => {
  await p.locator("#q").tap();
  await p.waitForTimeout(400);
  assert.ok(await p.locator("[data-panel]").isVisible());
  await p.locator("[data-chips] button", { hasText: "Cut the pauses" }).tap();
  await p.waitForTimeout(1300);
  assert.match(await said(p), /^Cut 9 pauses/);
  // The next tap offers what is left to try, the one after that brings the keyboard
  const chips = () => p.locator("[data-chips] button").allInnerTexts();
  await p.locator("#q").tap();
  await p.waitForTimeout(300);
  assert.equal(await p.evaluate(() => document.querySelector("#q").readOnly), true);
  assert.ok((await chips()).includes("Put the price first") && !(await chips()).includes("Cut the pauses"), "what you have done isn’t offered again");
  await p.locator("#q").tap();
  assert.equal(await p.evaluate(() => document.querySelector("#q").readOnly), false);
  await p.locator("[data-undo]").tap();
  await p.waitForTimeout(1300);
  assert.equal(await hash(p), "");
});

await test("everything you can press on a phone is big enough for a finger", phone, async (p) => {
  await p.locator("#q").tap();
  await p.waitForTimeout(300);
  const small = await p.evaluate(() => [...document.querySelectorAll("a, button, input, summary")].filter((e) => e.checkVisibility() && !e.closest("p, figcaption, .track, .tl, .skip") && !e.matches(".skip, .dev-ask")).map((e) => [e, e.getBoundingClientRect()]).filter(([e, b]) => b.height < 43.5 || (b.width < 43.5 && !e.textContent.trim())).map(([e, b]) => `${e.className || e.textContent.trim().slice(0, 20)}: ${Math.round(b.width)} by ${Math.round(b.height)}`));
  assert.deepEqual(small, []);
});

// ---- the plain version ----------------------------------------------------------------------------------------------

const wallDrawn = (p) => p.waitForFunction(() => { const c = document.querySelector(".flat"); if (!c?.width) return false; const x = c.getContext("2d"); let n = 0; for (let i = 0; i < 40; i++) n += x.getImageData(Math.floor(c.width * (0.03 + 0.94 * (i / 40))), Math.floor(c.height * 0.7), 1, 1).data[3] > 200 ? 1 : 0; return n > 6; }, null, { timeout: 15000 });

await test("less motion: the whole page, nothing pinned, nothing moving by itself", { reducedMotion: "reduce" }, async (p) => {
  assert.ok(!(await p.evaluate(() => document.documentElement.classList.contains("live"))));
  await wallDrawn(p);
  assert.equal(await p.locator(".beat .h2").evaluateAll((els) => els.filter((e) => e.checkVisibility({ visibilityProperty: true })).length), 5);
  await ask(p, "make it punchier");
  assert.match(await said(p), /^Cut \d+ words/);
  await p.waitForTimeout(2300);
  assert.equal(await p.evaluate(() => [...document.querySelectorAll("video")].filter((v) => !v.paused).length), 0);
  assert.equal(await p.locator("video.bin").count(), 0, "the wall is stills");
  for (const id of ["kinds", "people"]) {
    await go(p, `#${id}`);
    await p.waitForTimeout(700);
    assert.equal(await p.evaluate(() => [...document.querySelectorAll("video")].filter((v) => !v.paused).length), 0, `${id} waits to be asked`);
  }
  await p.locator("[data-us] button").click();
  await p.waitForFunction(() => document.querySelector("[data-us] video").currentTime > 0.1, null, { timeout: 8000 });
  await go(p, "#price");
  await p.waitForTimeout(300);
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

await test("no WebGL: the plain version, with the wall, and everything still answers", { soft: true }, async (_, context) => {
  const q = await context.newPage();
  await q.addInitScript(() => { HTMLCanvasElement.prototype.getContext = new Proxy(HTMLCanvasElement.prototype.getContext, { apply: (f, t, a) => (a[0] === "webgl2" ? null : Reflect.apply(f, t, a)) }); });
  await q.goto(BASE, { waitUntil: "load" });
  await wallDrawn(q);
  assert.ok(!(await q.evaluate(() => document.documentElement.classList.contains("live"))));
  assert.equal(await q.locator(".beat .h2").evaluateAll((els) => els.filter((e) => e.checkVisibility({ visibilityProperty: true })).length), 5);
  await ask(q, "cut the pauses");
  assert.match(await said(q), /^Cut 9 pauses/);
});

await test("the page comes up without a jolt, with a graphics chip and without one", { soft: true }, async (_, context) => {
  // The fourth is how slow the machine is: on a slow one the page is painted before its script has run.
  for (const [w, h, chip, slow] of [[390, 664, false, 1], [412, 823, false, 4], [390, 844, true, 1], [390, 844, true, 4], [1440, 900, true, 1], [1280, 720, false, 4]]) {
    const c = await browser.newContext({ viewport: { width: w, height: h }, isMobile: w < 900, hasTouch: w < 900 }), q = await c.newPage();
    if (slow > 1) await (await c.newCDPSession(q)).send("Emulation.setCPUThrottlingRate", { rate: slow });
    await q.addInitScript((chip) => { if (chip) window.drawAnyway = true; window.jolts = []; new PerformanceObserver((l) => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.jolts.push([e.value, e.sources?.map((s) => s.node?.className || s.node?.nodeName).join()]); }).observe({ type: "layout-shift", buffered: true }); }, chip);
    await q.goto(BASE, { waitUntil: "load" });
    await q.waitForTimeout(2300);
    if (slow > 1) await (await c.newCDPSession(q)).send("Emulation.setCPUThrottlingRate", { rate: 1 });
    if (!chip && !process.env.BASE.includes(":4400")) assert.ok(await q.evaluate(() => !document.documentElement.classList.contains("live")), "drawn by the processor, so it is the plain version");
    const jolts = await q.evaluate(() => window.jolts);
    assert.ok(jolts.reduce((n, [v]) => n + v, 0) < 0.01, `${w} wide: ${JSON.stringify(jolts)}`);
    await c.close();
  }
  await context.pages()[0].waitForTimeout(1);
});

await test("the graphics give out halfway: the plain version, in the same place", {}, async (p) => {
  await up(p);
  await go(p, "#price");
  await p.waitForTimeout(400);
  await p.evaluate(() => document.querySelector("[data-gl]").getContext("webgl2").getExtension("WEBGL_lose_context").loseContext());
  await p.waitForTimeout(900);
  assert.ok(!(await p.evaluate(() => document.documentElement.classList.contains("live"))));
  assert.ok(await p.locator("#price-h").evaluate((e) => { const r = e.getBoundingClientRect(); return r.top > 0 && r.bottom < innerHeight; }), "still at the price");
  await ask(p, "cut the pauses");
  assert.match(await said(p), /^Cut 9 pauses/);
});

await test("no JavaScript: every word, the price, and the way to the App Store", { javaScriptEnabled: false }, async (p) => {
  const text = await p.locator("body").innerText();
  for (const s of ["Film it.", "Dead air, gone.", "Your style, not a template.", "steady pace", "Talk, voiceover or montage.", "Open your first cut", "$19.99", "50 AI videos a month", "Your videos stay on your phone.", "We’re Sid and Peter", "How does it know my style?", "Engineered by"]) assert.ok(text.replaceAll("\u00a0", " ").includes(s), s);
  assert.ok(await p.locator('a[href*="apps.apple.com"]').first().isVisible());
  assert.ok(await p.locator("[data-dock]").isHidden());
  assert.ok(await p.locator("[data-calc]").isHidden(), "nothing that needs a script to work");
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

// ---- every width -------------------------------------------------------------------------------------------------------

await test("nothing sticks out sideways, at any width", {}, async (p) => {
  for (const [w, h] of SIZES) {
    await p.setViewportSize({ width: w, height: h });
    await p.waitForTimeout(450);
    const over = await p.evaluate(() => { const W = document.documentElement.clientWidth; return Math.max(0, document.documentElement.scrollWidth - W); });
    assert.equal(over, 0, `${w} wide sticks out by ${over}`);
  }
});

await test("nor in the cuts that change its size, and the button stays in view", {}, async (p) => {
  await p.waitForTimeout(900);
  for (const cut of ["biggest", "biggest,caps", "biggest,punchy", "one-word,biggest", "three-words,caps,biggest", "big-logo,biggest", "15s,biggest,caps", "pop:29+seconds,biggest", "no-top,biggest"]) for (const [w, h] of [[320, 568], [390, 664], [900, 700], [1440, 900]]) {
    await p.setViewportSize({ width: w, height: h });
    await p.evaluate((c) => { location.hash = c; }, cut);
    await p.waitForTimeout(260);
    const r = await p.evaluate(() => { const W = document.documentElement.clientWidth, g = document.querySelector(".intro .btn"), d = document.querySelector("[data-dock]").getBoundingClientRect(); return { over: document.documentElement.scrollWidth - W, button: !g.checkVisibility() || g.getBoundingClientRect().bottom <= d.top }; });
    assert.ok(r.over <= 0 && r.button, `${cut} at ${w}x${h}: ${JSON.stringify(r)}`);
  }
});

await test("the name at the bottom is filled with their videos, and says who built it", {}, async (p) => {
  await p.evaluate(() => scrollTo({ top: 1e6, behavior: "instant" }));
  await p.waitForFunction(() => document.querySelectorAll(".giant b[data-on]").length === 6, null, { timeout: 10000 });
  const r = await p.evaluate(() => { const g = document.querySelector("[data-giant]").getBoundingClientRect(), b = [...document.querySelectorAll(".giant b")], a = document.querySelector(".made a"); return { word: b.map((e) => e.textContent).join(""), fits: b[0].getBoundingClientRect().left > g.left - 30 && b.at(-1).getBoundingClientRect().right < g.right + 30, by: document.querySelector(".made").textContent.trim(), href: a.href, seen: a.getBoundingClientRect().bottom < document.querySelector("[data-dock]").getBoundingClientRect().top }; });
  assert.deepEqual(r, { word: "cobble", fits: true, by: "Engineered by Nerodyn", href: "https://nerodyn.com/", seen: true });
});

// ---- the other pages, and what the outside sees ---------------------------------------------------------------------------

await test("privacy, terms, support, delete my data, and a page that isn’t there", {}, async (p) => {
  for (const [slug, h1] of [["privacy/", "Privacy"], ["terms/", /Terms/], ["support/", "Support"], ["delete-data/", "Delete my data"]]) {
    const r = await p.goto(BASE + slug, { waitUntil: "load" });
    assert.equal(r.status(), 200, slug);
    assert.match(await p.locator("h1").innerText(), new RegExp(h1));
    assert.ok(await p.locator(".made a").count(), slug);
    assert.equal(await p.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth), 0, slug);
  }
  await p.locator(".top .mark").click();
  await p.waitForTimeout(400);
  assert.equal(await p.locator("#h1").count(), 1, "the name goes home");
});

await test("what search engines, chat apps and assistants read", {}, async (p) => {
  const get = (path) => p.evaluate(async (u) => { const r = await fetch(u); return [r.status, r.headers.get("content-type"), await r.text()]; }, BASE + path);
  const head = await p.evaluate(() => ({ title: document.title, text: document.querySelector('meta[name="description"]').content, image: document.querySelector('meta[property="og:image"]').content, data: [...document.querySelectorAll('script[type="application/ld+json"]')].map((s) => JSON.parse(s.textContent)), faq: [...document.querySelectorAll(".faq summary span")].map((e) => e.textContent), h1: document.querySelectorAll("h1").length }));
  assert.ok(head.title.length <= 60 && head.text.length <= 160, `${head.title.length}, ${head.text.length}`);
  assert.equal(head.h1, 1);
  const all = head.data.flatMap((d) => d["@graph"] ?? [d]);
  assert.deepEqual(all.find((d) => d["@type"] === "FAQPage").mainEntity.map((q) => q.name), head.faq, "the questions in the data are the ones on the page");
  const [status, type] = await get(new URL(head.image).pathname.slice(1));
  assert.deepEqual([status, type], [200, "image/jpeg"]);
  for (const f of ["llms.txt", "robots.txt", "sitemap.xml", "favicon.ico", "apple-icon.png"]) assert.equal((await get(f))[0], 200, f);
  const words = (await get("llms.txt"))[2];
  for (const s of ["$19.99", "50 AI videos a month", "iOS 26", "Voiceover", "Anthropic"]) assert.ok(words.includes(s), s);
});

await browser.close();
server?.kill();
console.log(`\n${passed} passed, ${failed} failed`);
process.exit(failed ? 1 : 0);
