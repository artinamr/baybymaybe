// node page.mjs <base> "P,P,.." [w,h,dpr] [tag] [query] [mx,my] : the real page, its words and all
import { open, sleep } from "./chrome.mjs";
const base = process.argv[2];
const Ps = process.argv[3].split(",").map(Number);
const [w, h, dpr] = (process.argv[4] || "1440,810,1").split(",").map(Number);
const tag = process.argv[5] || "p";
const q = process.argv[6] || "";
const m = process.argv[7] ? process.argv[7].split(",").map(Number) : null;
const { b, p } = await open({ w, h, dpr });
const errs = [];
if (process.env.MOBILE) await p.setViewport({ width: w, height: h, deviceScaleFactor: dpr, isMobile: true, hasTouch: true });
// META=<film.meta.json>: the film at hand, with these tracks instead of its own
if (process.env.META) {
  const fs = await import("node:fs");
  const over = JSON.parse(fs.readFileSync(process.env.META, "utf8"));
  delete over.camera; delete over.up; delete over.depth;
  await p.setRequestInterception(true);
  p.on("request", async (r) => {
    if (!r.url().includes("film.json")) return r.continue();
    const own = await (await fetch(r.url())).json();
    r.respond({ status: 200, contentType: "application/json", body: JSON.stringify({ ...own, ...over }) });
  });
}
p.on("pageerror", (e) => errs.push(String(e)));
p.on("console", (c) => c.type() === "error" && errs.push(c.text()));
await p.goto(`${base}/story/?at=${Ps[0]}${q ? "&" + q : ""}`);
await p.waitForFunction("window.__story || document.documentElement.dataset.st === 'nofilm'", { timeout: 60000 });
// CSS=1: the page's styles as they are in the project now, over the built ones
if (process.env.CSS) await p.addStyleTag({ content: (await import("node:fs")).readFileSync("C:/Nerodyn/wt/story/app/story/story.css", "utf8") });
if (m) await p.mouse.move(m[0] * w, m[1] * h);
for (const P of Ps) {
  await p.evaluate((P) => window.__story?.jump(P), P);
  await sleep(300);
  for (let i = 0; i < 60; i++) {
    const s = await p.evaluate(() => window.__story?.state());
    if (!s || (s.kind === "film" && !s.fading) || s.kind === "tape") break;
    await sleep(60);
  }
  await sleep(1900);
  await p.screenshot({ path: `C:/Nerodyn/story-film/player/shots/${tag}-${P}.jpg`, type: "jpeg", quality: 88 });
}
console.log(errs.length ? errs.slice(0, 6).join("\n") : "no errors");
await b.close();
