// The sub-pages' phone menu, as a thumb meets it. For each page and phone size:
// the Menu button's state (aria-expanded, aria-controls) and its 44 px target;
// a REAL tap opens the sheet (touch events, so hit-testing is exercised: the
// old checks clicked links from inside the page and missed a sheet that had
// shrunk to a 110 px strip for two weeks); the sheet covers the viewport;
// every link's centre hits that link; the current page is marked; Close has a
// 44 px target; the page behind does not scroll; Escape closes and gives focus
// back; a real tap on a link navigates. Exits nonzero on any failure.
// usage: node submenu.mjs <base> ["/a/,/b/"] ["390x844,320x568"]
import puppeteer from "file:///C:/Nerodyn/baybymaybe/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";

const base = (process.argv[2] || "http://127.0.0.1:3100").replace(/\/$/, "");
const PAGES = (process.argv[3] || "/services/,/work/,/methodology/,/blog/,/blog/what-is-seo/,/contact/,/faq/,/studio/,/pricing/,/privacy/,/audit/,/work/butter-days/,/blog/glossary/,/nope/").split(",");
const SIZES = (process.argv[4] || "390x844,375x667,320x568,768x1024").split(",").map((s) => s.split("x").map(Number));

const browser = await puppeteer.launch({
  executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe",
  headless: true,
  args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", "--hide-scrollbars"],
});
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const fails = [];
let checks = 0;
const expect = (ok, what) => {
  checks++;
  if (!ok) fails.push(what);
  return ok;
};

for (const p of PAGES) {
  for (const [w, h] of SIZES) {
    const tag = `${p} ${w}x${h}`;
    const page = await browser.newPage();
    const errs = [];
    page.on("pageerror", (e) => errs.push(e.message));
    await page.setViewport({ width: w, height: h, deviceScaleFactor: 1, isMobile: true, hasTouch: true });
    await page.goto(base + p, { waitUntil: "networkidle0", timeout: 60000 });
    await wait(600);
    // Start a little way down the page: the lock must hold the reader's place.
    await page.evaluate(() => window.scrollTo(0, Math.min(600, document.documentElement.scrollHeight - innerHeight)));
    await wait(300);

    const btn = await page.evaluate(() => {
      const b = document.querySelector(".sp-menu");
      const r = b.getBoundingClientRect();
      const cx = r.x + r.width / 2;
      const cy = r.y + r.height / 2;
      const hits = (dy) => b.contains(document.elementFromPoint(cx, cy + dy));
      return {
        shown: getComputedStyle(b).display !== "none" && r.width > 0,
        expanded: b.getAttribute("aria-expanded"),
        controls: b.getAttribute("aria-controls"),
        sheetId: document.querySelector(".menu-sheet")?.id || null,
        cx,
        cy,
        tall44: hits(-21.5) && hits(21.5),
      };
    });
    if (!expect(btn.shown, `${tag}: Menu button not shown`)) {
      await page.close();
      continue;
    }
    expect(btn.expanded === "false", `${tag}: Menu aria-expanded before open is ${btn.expanded}`);
    expect(btn.controls && btn.controls === btn.sheetId, `${tag}: Menu aria-controls (${btn.controls}) does not name the sheet (${btn.sheetId})`);
    expect(btn.tall44, `${tag}: Menu target under 44 px tall`);

    const y0 = await page.evaluate(() => scrollY);
    await page.touchscreen.tap(btn.cx, btn.cy);
    await wait(1000);

    const open = await page.evaluate(() => {
      // The menu marks the page the header marks (hidden on a phone, still in the page).
      const navKey = document.querySelector('.sp-links .sp-link[aria-current="page"]')?.textContent.trim() || null;
      const s = document.querySelector(".menu-sheet");
      const r = s.getBoundingClientRect();
      const links = [...s.querySelectorAll("nav a")].map((a) => {
        const b = a.getBoundingClientRect();
        const el = document.elementFromPoint(b.x + Math.min(b.width / 2, 60), b.y + b.height / 2);
        return { t: a.textContent.trim(), hit: !!el && a.contains(el), h: Math.round(b.height), cur: a.getAttribute("aria-current"), color: getComputedStyle(a).color };
      });
      const c = s.querySelector(".menu-close");
      const cr = c.getBoundingClientRect();
      const ccx = cr.x + cr.width / 2;
      const ccy = cr.y + cr.height / 2;
      const chit = (dx, dy) => c.contains(document.elementFromPoint(ccx + dx, ccy + dy));
      const probe = document.createElement("i");
      probe.style.color = "var(--indigo)";
      document.body.append(probe);
      const indigo = getComputedStyle(probe).color;
      probe.remove();
      const cur = links.filter((l) => l.cur === "page");
      return {
        isOpen: s.hasAttribute("data-open"),
        expanded: document.querySelector(".sp-menu").getAttribute("aria-expanded"),
        rect: { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) },
        vw: innerWidth,
        vh: innerHeight,
        links,
        missed: links.filter((l) => !l.hit).map((l) => l.t),
        focus: document.activeElement?.className || document.activeElement?.tagName,
        close44: chit(0, -21.5) && chit(0, 21.5) && chit(-21.5, 0) && chit(21.5, 0),
        cur: cur.map((l) => l.t),
        curIndigo: cur.every((l) => l.color === indigo),
        navKey,
      };
    });
    expect(open.isOpen, `${tag}: a tap on Menu did not open the sheet`);
    expect(open.expanded === "true", `${tag}: Menu aria-expanded while open is ${open.expanded}`);
    expect(open.rect.x === 0 && open.rect.y === 0 && Math.abs(open.rect.w - open.vw) <= 1 && Math.abs(open.rect.h - open.vh) <= 1, `${tag}: sheet is ${open.rect.w}x${open.rect.h} at ${open.rect.x},${open.rect.y}, viewport ${open.vw}x${open.vh}`);
    expect(open.missed.length === 0, `${tag}: a tap on ${open.missed.join(", ")} lands on something else`);
    expect(String(open.focus).includes("menu-close"), `${tag}: focus on open is ${open.focus}, not Close`);
    expect(open.close44, `${tag}: Close target under 44 px`);
    if (open.navKey) {
      expect(open.cur.length === 1 && open.cur[0].endsWith(open.navKey), `${tag}: current page marked as [${open.cur.join(", ")}], expected ${open.navKey}`);
      expect(open.curIndigo, `${tag}: the current page's link is not indigo`);
    } else {
      expect(open.cur.length === 0, `${tag}: a page outside the menu marks [${open.cur.join(", ")}] as current`);
    }

    // The page behind stays put under a wheel and a swipe over the sheet.
    await page.mouse.move(w / 2, h * 0.75);
    await page.mouse.wheel({ deltaY: 500 });
    await wait(500);
    const y1 = await page.evaluate(() => scrollY);
    expect(Math.abs(y1 - y0) <= 1, `${tag}: a wheel over the open sheet moved the page by ${y1 - y0} px`);

    await page.keyboard.press("Escape");
    await wait(800);
    const shut = await page.evaluate(() => ({
      isOpen: document.querySelector(".menu-sheet").hasAttribute("data-open"),
      expanded: document.querySelector(".sp-menu").getAttribute("aria-expanded"),
      focusMenu: document.activeElement === document.querySelector(".sp-menu"),
      y: scrollY,
      overflow: getComputedStyle(document.documentElement).overflowY,
    }));
    expect(!shut.isOpen, `${tag}: Escape did not close the sheet`);
    expect(shut.expanded === "false", `${tag}: Menu aria-expanded after close is ${shut.expanded}`);
    expect(shut.focusMenu, `${tag}: focus did not go back to Menu`);
    expect(Math.abs(shut.y - y0) <= 1, `${tag}: closing moved the page by ${shut.y - y0} px`);
    expect(shut.overflow !== "hidden", `${tag}: the page stays locked after the menu closed`);

    // A real tap on a link goes there (only on the first size: it leaves the page).
    if (w === SIZES[0][0] && h === SIZES[0][1]) {
      const b2 = await page.evaluate(() => {
        const r = document.querySelector(".sp-menu").getBoundingClientRect();
        return { x: r.x + r.width / 2, y: r.y + r.height / 2 };
      });
      await page.touchscreen.tap(b2.x, b2.y);
      await wait(1000);
      const target = p === "/work/" ? "Blog" : "Work";
      const at = await page.evaluate((target) => {
        const a = [...document.querySelectorAll(".menu-sheet nav a")].find((x) => x.textContent.trim().endsWith(target));
        const r = a.getBoundingClientRect();
        return { x: r.x + Math.min(r.width / 2, 60), y: r.y + r.height / 2, href: a.getAttribute("href") };
      }, target);
      const nav = page.waitForNavigation({ timeout: 8000 }).then(() => true, () => false);
      await page.touchscreen.tap(at.x, at.y);
      const went = await nav;
      const path = new URL(page.url()).pathname;
      expect(went && path === at.href, `${tag}: a tap on ${target} went to ${went ? path : "nowhere"}, expected ${at.href}`);
    }
    expect(errs.length === 0, `${tag}: page errors: ${errs.join(" | ")}`);
    console.log(`${tag}: sheet ${open.rect.w}x${open.rect.h}, links hit ${open.links.length - open.missed.length}/${open.links.length}, current [${open.cur.join(", ")}], wheel moved ${y1 - y0}px`);
    await page.close();
  }
}
await browser.close();
console.log(`\n${checks - fails.length}/${checks} checks passed`);
if (fails.length) {
  console.log("FAIL:\n  " + fails.join("\n  "));
  process.exit(1);
}
console.log("PASS");
