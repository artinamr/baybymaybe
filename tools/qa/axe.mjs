// axe-core (WCAG 2.2 A/AA rules) on a list of pages, every [data-rv] reveal
// forced on so hidden-until-scrolled text is checked too.
// usage: node tools/qa/axe.mjs <base> "/a/,/b/" [W=1440] [H=900]
// Prints violations per page (rule, impact, count, first targets) and a total.
// Exit code 1 if any page has a violation. Widths under 600 emulate a phone.
// axe-core is the copy in node_modules (it comes with eslint-plugin-jsx-a11y).
// (Round 30's copy lived in C:/Nerodyn/wt/bin; this one is the same script.)
import puppeteer from "file:///C:/Nerodyn/baybymaybe/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";

const [, , base, list, W = "1440", H = "900"] = process.argv;
if (!base || !list) throw new Error('usage: axe.mjs <base> "/a/,/b/" [W] [H]');
const browser = await puppeteer.launch({
  executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe",
  headless: true,
  args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"],
});
let total = 0;
for (const p of list.split(",")) {
  const page = await browser.newPage();
  await page.setViewport({ width: +W, height: +H, deviceScaleFactor: 1, isMobile: +W < 600, hasTouch: +W < 600 });
  await page.goto(base + p, { waitUntil: "load", timeout: 120000 });
  await page.evaluate(() => {
    for (const el of document.querySelectorAll("[data-rv]")) el.setAttribute("data-in", "1");
    document.documentElement.dataset.intro = document.documentElement.dataset.intro || "done";
  });
  await new Promise((r) => setTimeout(r, 1800));
  await page.addScriptTag({ path: "C:/Nerodyn/baybymaybe/node_modules/axe-core/axe.min.js" });
  const res = await page.evaluate(async () => {
    const r = await window.axe.run(document, { runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"] }, resultTypes: ["violations"] });
    return r.violations.map((v) => ({ id: v.id, impact: v.impact, n: v.nodes.length, targets: v.nodes.slice(0, 4).map((x) => x.target.join(" ")) }));
  });
  const n = res.reduce((a, v) => a + v.n, 0);
  total += n;
  console.log(`${p}  ${n ? n + " violations" : "clean"}`);
  for (const v of res) console.log(`   ${v.id} (${v.impact}) x${v.n}: ${v.targets.join(" | ")}`);
  await page.close();
}
await browser.close();
console.log(`TOTAL ${total}`);
process.exit(total ? 1 : 0);
