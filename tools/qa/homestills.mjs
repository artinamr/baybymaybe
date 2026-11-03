// Frozen stills of the WHOLE home page for pixel diffs between builds: the
// film at 15 film times (same procedure and names as tools/qa/domstills.mjs),
// plus the page sheets (Work, Process), Let's talk and the footer.
//
// usage: node tools/qa/homestills.mjs <base> <outDir> [d1440,m390] [settleMs=9000]
// Writes <outDir>/d1440/*.png and <outDir>/m390/*.png. Shoot the build you
// compare against first (the previous build or master, served on another
// port), then this one, and compare each size:
//   node tools/qa/pixdiff.mjs <baselineDir>/d1440 <outDir>/d1440 <heatDir>
// Pass (round 30): every shot max <= 2/255 and 0% of pixels over 8/255; on
// m390 the footer signature's timed glint may differ in a thin sliver at
// the bottom left of p_footer_end (check its heat map).
// The live Auckland clock in the footer is hidden in every shot (it changes
// by the minute); nothing else is touched.
// It drives the GPU for ~5 min per size; when other sessions share the
// machine, run it through the slot runner (tools/qa/slot.mjs).
// (Round 30's copy lived in C:/Nerodyn/wt/bin; this one is the same script.)
import puppeteer from "file:///C:/Nerodyn/baybymaybe/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
import fs from "node:fs";
import path from "node:path";

const [, , base, outDir, sizesArg = "d1440,m390", settle = "9000"] = process.argv;
if (!base || !outDir) throw new Error("usage: homestills.mjs <base> <outDir> [d1440,m390] [settleMs]");
const SIZES = { d1440: [1440, 900], m390: [390, 844] };
const FILM = [0, 1.62, 2.6, 3.2, 3.72, 4.35, 4.9, 5.45, 5.94, 6.6, 7.62, 8.2, 9.3, 10.75, 11.5];
const SHOTS = [
  ...FILM.map((F) => ({ name: `s_${String(Math.round(F * 1000)).padStart(6, "0")}`, at: String(F) })),
  { name: "p_work_02", at: "work:0.2" },
  { name: "p_work_09", at: "work:0.9" },
  { name: "p_process_03", at: "process:0.3" },
  { name: "p_audit_05", at: "audit:0.5" },
  { name: "p_footer_top", at: "audit:0.5", footer: "top" },
  { name: "p_footer_end", at: "audit:0.5", footer: "end" },
];
const errs = [];
for (const key of sizesArg.split(",")) {
  const [W, H] = SIZES[key];
  const dir = path.join(outDir, key);
  fs.mkdirSync(dir, { recursive: true });
  const browser = await puppeteer.launch({
    executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe",
    headless: true,
    userDataDir: path.join(outDir, "prof-" + key),
    args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", `--window-size=${W},${H}`],
    defaultViewport: { width: W, height: H, deviceScaleFactor: 1 },
  });
  for (const s of SHOTS) {
   for (let attempt = 1; attempt <= 3; attempt++) {
    const page = await browser.newPage();
    try {
    page.on("pageerror", (e) => errs.push(`${key} ${s.name}: ${e.message}`));
    page.on("console", (m) => { if (m.type() === "error") errs.push(`${key} ${s.name}: ${m.text().slice(0, 200)}`); });
    await page.goto(`${base}/?at=${s.at}&freeze=1`, { waitUntil: "load", timeout: 180000 });
    await page.waitForFunction(() => document.documentElement.dataset.intro === "done", { timeout: 90000 }).catch(() => errs.push(`${key} ${s.name}: intro never done`));
    await page.addStyleTag({ content: "time.nz-time, .nz-time, [data-nztime] { visibility: hidden !important; }" }).catch(() => {});
    if (s.footer) {
      await page.evaluate((where) => {
        const f = document.querySelector("footer, .site-footer, #contact");
        const top = f ? f.getBoundingClientRect().top + scrollY : document.documentElement.scrollHeight;
        scrollTo(0, where === "end" ? document.documentElement.scrollHeight : top - 80);
      }, s.footer);
    }
    await new Promise((r) => setTimeout(r, +settle));
    await page.screenshot({ path: path.join(dir, s.name + ".png"), type: "png" });
    console.log("saved", key, s.name);
    await page.close();
    break;
    } catch (e) {
      // A slow machine (other lanes on the GPU) can time a load out: try again.
      console.error(`${key} ${s.name}: attempt ${attempt} failed: ${e.message.split("\n")[0]}`);
      await page.close().catch(() => {});
      if (attempt === 3) errs.push(`${key} ${s.name}: FAILED after 3 attempts`);
    }
   }
  }
  await browser.close();
}
console.log("errors:", errs.length ? [...new Set(errs)].slice(0, 12).join(" | ") : "none");
