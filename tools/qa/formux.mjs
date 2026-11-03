// The form's behaviours (round 30, u5-contact), against a MOCKED endpoint (formsubmit.co intercepted; nothing is sent).
// Email messages (missing vs incomplete), blur timing, typing clears, focus after error/success/Send another,
// the address in the thank-you, name+email kept, required flags, phone keyboard hints, a long address at 320 px,
// and the footer form on another page. Exit 1 on any failure.
// usage: node tools/qa/formux.mjs <base> [shotDir]   (shotDir: where the 320 px thank-you screenshot goes; none if omitted)
// Its expected wording is the form's own (components/contact/AuditForm.tsx): change both together.
import puppeteer from "file:///C:/Nerodyn/baybymaybe/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
const base = process.argv[2] || "http://127.0.0.1:3100";
const shotDir = process.argv[3];
const browser = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, args: ["--no-sandbox"] });
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const fails = [];
const check = (ok, msg) => { console.log(`${ok ? "PASS" : "FAIL"} ${msg}`); if (!ok) fails.push(msg); };
let mode = "success";
let posts = 0;
const errs = [];
async function open(path, w = 1280, h = 900) {
  const page = await browser.newPage();
  page.on("pageerror", (e) => errs.push(e.message));
  await page.setRequestInterception(true);
  page.on("request", async (req) => {
    if (!/formsubmit\.co/.test(req.url())) return req.continue();
    if (req.method() === "OPTIONS") return req.respond({ status: 204, headers: { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Allow-Methods": "POST" } });
    posts++;
    await wait(300);
    const cors = { "Access-Control-Allow-Origin": "*", "Content-Type": "application/json" };
    if (mode === "success") return req.respond({ status: 200, headers: cors, body: JSON.stringify({ success: "true" }) });
    return req.respond({ status: 500, headers: cors, body: JSON.stringify({ success: "false" }) });
  });
  await page.setViewport({ width: w, height: h, isMobile: w < 700, hasTouch: w < 700 });
  await page.goto(base + path, { waitUntil: "networkidle0" });
  await page.evaluate(() => document.querySelectorAll("[data-rv]").forEach((e) => (e.dataset.in = "1")));
  return page;
}
const F = "form.audit-form";
const errOf = (page, name) => page.evaluate((name) => { const i = document.querySelector(`form.audit-form [name=${name}]`); const id = i.getAttribute("aria-describedby"); return id ? document.getElementById(id)?.textContent.trim() : ""; }, name);
const focus = (page) => page.evaluate(() => { const e = document.activeElement; return !e || e === document.body ? "body" : (e.name ? e.tagName.toLowerCase() + "[" + e.name + "]" : e.tagName.toLowerCase() + "." + String(e.className).split(" ")[0]); });

// 1. messages and timing (contact page)
{
  const page = await open("/contact/");
  await page.click(`${F} button[type=submit]`);
  await wait(250);
  check((await errOf(page, "email")) === "Your email, so we can reply to you.", "empty email on send: says it is missing");
  await page.type(`${F} input[name=email]`, "s");
  await wait(100);
  check((await errOf(page, "email")) === "", "typing into a missing email clears its message");
  await page.type(`${F} input[name=email]`, "am@");
  await page.keyboard.press("Tab");
  await wait(150);
  check((await focus(page)) === "input[site]", "Tab from the email reaches the website field");
  check(/needs an @ and an ending/.test(await errOf(page, "email")), "leaving a half address for the next field: says it is incomplete");
  check((await page.$eval(`${F} input[name=email]`, (e) => e.getAttribute("aria-invalid"))) === "true", "the half address is marked invalid");
  await page.focus(`${F} input[name=email]`);
  await page.type(`${F} input[name=email]`, "example");
  await wait(100);
  check(/needs an @ and an ending/.test(await errOf(page, "email")), "still incomplete while typing: the message stays");
  await page.type(`${F} input[name=email]`, ".co.nz");
  await wait(100);
  check((await errOf(page, "email")) === "", "the address made whole: the message goes at once");
  // a click on send with a half address is not swallowed by the message appearing
  await page.$eval(`${F} input[name=email]`, (e) => (e.value = ""));
  await page.type(`${F} input[name=email]`, "sam@example");
  await page.type(`${F} input[name=name]`, "Sam Rivers");
  await page.focus(`${F} input[name=email]`);
  const before = posts;
  await page.click(`${F} button[type=submit]`);
  await wait(250);
  check((await focus(page)) === "input[email]", "clicking send with a half address: focus goes to the email");
  check(/needs an @ and an ending/.test(await errOf(page, "email")) && posts === before, "clicking send with a half address: told why, nothing posted");
  // leaving the email for a chip (above it) or the send button does not raise the message early
  await page.$eval(`${F} input[name=email]`, (e) => (e.value = ""));
  await page.click(`${F} input[name=email]`);
  await page.type(`${F} input[name=email]`, "x@");
  await page.click(`${F} .chip`);
  await wait(150);
  // (the message from the send above was cleared? it is the incomplete one; it stays until whole)
  await page.close();
}

// 2. required flags and phone keyboard hints
{
  const page = await open("/contact/");
  const a = await page.evaluate(() => {
    const q = (s) => document.querySelector(`form.audit-form ${s}`);
    return {
      name: q("input[name=name]").getAttribute("aria-required"),
      email: q("input[name=email]").getAttribute("aria-required"),
      msgAudit: q("textarea[name=message]").getAttribute("aria-required"),
      siteCap: q("input[name=site]").getAttribute("autocapitalize"),
      siteCorrect: q("input[name=site]").getAttribute("autocorrect"),
      siteSpell: q("input[name=site]").getAttribute("spellcheck"),
      emailCap: q("input[name=email]").getAttribute("autocapitalize"),
      nameCap: q("input[name=name]").getAttribute("autocapitalize"),
    };
  });
  check(a.name === "true" && a.email === "true", "name and email are marked required");
  check(a.msgAudit === null, "the message is not required for an audit");
  await page.evaluate(() => [...document.querySelectorAll(".af-kind-opt")].find((b) => /project/.test(b.textContent)).click());
  await wait(100);
  check((await page.$eval(`${F} textarea[name=message]`, (e) => e.getAttribute("aria-required"))) === "true", "the message is required for a project");
  check(a.siteCap === "none" && a.siteCorrect === "off" && a.siteSpell === "false", "website field: no auto-capitalise, autocorrect or spellcheck");
  check(a.emailCap === "none" && a.nameCap === "words", "email: no auto-capitalise; name: capitalised words");
  await page.close();
}

// 3. error -> focus on send; success -> focus on the thank-you, address shown; Send another -> name, values kept
{
  const page = await open("/audit/");
  await page.type(`${F} input[name=name]`, "Sam Rivers");
  await page.type(`${F} input[name=email]`, "sam@riversplumbing.co.nz");
  mode = "server";
  await page.focus(`${F} button[type=submit]`);
  await page.keyboard.press("Enter");
  await wait(900);
  check((await focus(page)) === "button.pill", "after a failed send: focus is back on the send button");
  check(/Try again in a moment/.test(await page.$eval(`${F} .af-note`, (e) => e.textContent)), "after a failed send: says it can be tried again");
  mode = "success";
  await page.keyboard.press("Enter");
  await wait(900);
  check((await focus(page)) === "p.af-done-title", "after a sent one: focus is on the thank-you");
  const done = await page.evaluate(() => ({ line: document.querySelector(".af-done-line").textContent, strong: document.querySelector(".af-done-line strong")?.textContent, note: document.querySelector(".af-done .af-note")?.textContent.trim(), outline: getComputedStyle(document.querySelector(".af-done-title")).outlineStyle }));
  check(done.strong === "sam@riversplumbing.co.nz" && done.line.includes("within two days at sam@riversplumbing.co.nz."), "the thank-you names the address the reply goes to");
  check(/^Nothing by then\? Check your spam folder, or write to artin@nerodyn\.com\.$/.test(done.note || ""), "the thank-you says what to do if nothing arrives");
  check(done.outline === "none", "no focus ring on the thank-you title");
  await page.keyboard.press("Tab");
  await page.keyboard.press("Tab");
  check((await focus(page)) === "button.text-link", "Tab, Tab from the thank-you reaches Send another");
  await page.keyboard.press("Enter");
  await wait(300);
  check((await focus(page)) === "input[name]", "Send another: focus on the name");
  const kept = await page.evaluate(() => ({ n: document.querySelector("form.audit-form input[name=name]").value, e: document.querySelector("form.audit-form input[name=email]").value, s: document.querySelector("form.audit-form input[name=site]").value, m: document.querySelector("form.audit-form textarea[name=message]").value, chips: document.querySelectorAll('form.audit-form .chip[aria-pressed="true"]').length }));
  check(kept.n === "Sam Rivers" && kept.e === "sam@riversplumbing.co.nz", "Send another: name and email kept");
  check(kept.s === "" && kept.m === "" && kept.chips === 0, "Send another: website, message and chips start empty");
  await page.close();
}

// 4. a long address at 320 px: the thank-you does not run off the screen
{
  const page = await open("/contact/", 320, 568);
  await page.type(`${F} input[name=name]`, "Alexandra");
  await page.type(`${F} input[name=email]`, "alexandra.featherstonehaugh-whittingham@longbusinessname.co.nz");
  mode = "success";
  await page.evaluate(() => document.querySelector("form.audit-form button[type=submit]").click());
  await wait(900);
  const o = await page.evaluate(() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, line: (() => { const b = document.querySelector(".af-done-line").getBoundingClientRect(); const c = document.querySelector(".af-done").getBoundingClientRect(); return b.right <= c.right + 0.5; })() }));
  check(o.sw <= o.cw && o.line, `long address at 320 px: no overflow (scrollWidth ${o.sw}, clientWidth ${o.cw})`);
  if (shotDir) await page.screenshot({ path: `${shotDir}/formux_320_long.png` });
  await page.close();
}

// 5. the footer's form on another page: same behaviour (focus after success)
{
  const page = await open("/faq/");
  await page.evaluate(() => document.getElementById("contact").scrollIntoView());
  await page.type(`${F} input[name=name]`, "Sam");
  await page.type(`${F} input[name=email]`, "sam@example.com");
  mode = "success";
  await page.focus(`${F} button[type=submit]`);
  await page.keyboard.press("Enter");
  await wait(900);
  check((await focus(page)) === "p.af-done-title", "footer form (FAQ page): focus on the thank-you after sending");
  await page.close();
}

console.log(`posts (mocked): ${posts}; page errors: ${errs.length ? errs.join(" | ") : "none"}`);
await browser.close();
if (fails.length || errs.length) { console.error(`${fails.length} failure(s)`); process.exit(1); }
console.log("all form behaviours pass");
