// Makes the icons and the share card from their sources. Needs Playwright with Chromium.
//
//   node tools/icons.mjs           public/icon.svg → favicon.ico and apple-icon.png
//   node tools/icons.mjs card      the running site (BASE, or npm run dev) → public/og.png
//
// The mark is the three stones of the app's own App Store icon, so the tab, the home screen
// and the App Store all show the same thing. If the app's icon changes, change public/icon.svg.
import { readFile, writeFile } from "node:fs/promises";
import { createRequire } from "node:module";
const { chromium } = createRequire(import.meta.url)("playwright");
const at = (p) => new URL(`../${p}`, import.meta.url);

const browser = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
if (process.argv[2] === "card") {
  // The first screen of the site itself, set for a small picture: the words bigger, no buttons.
  const page = await browser.newPage({ viewport: { width: 1200, height: 630 }, colorScheme: "light" });
  await page.addInitScript(() => addEventListener("DOMContentLoaded", () => document.head.append(Object.assign(document.createElement("style"), { textContent: `
    .top nav, .intro .p, .intro .get, .dock > * { display: none !important; }
    .dock { height: 0 !important; padding: 0 !important; border: 0 !important; }
    .top { padding: 0 !important; } .top .mark { position: absolute; left: 60px; top: 38px; font-size: 48px !important; }
    .intro { padding: 118px 60px 0 !important; min-height: 630px !important; }
    .intro .h1 { font-size: 114px !important; line-height: .93; }
    .device { --dw: 262px !important; right: 64px !important; top: 38px !important; }` }))));
  await page.goto(`${process.env.BASE ?? "http://localhost:4400/"}#top`, { waitUntil: "load" });
  // By now the pile lies still, and the reel in the phone is on a shot of his face.
  await page.waitForFunction(() => { const t = document.querySelector(".live-reel").currentTime; return t > 21.95 && t < 22.5; }, null, { timeout: 60000, polling: 50 });
  await page.screenshot({ path: at("public/og.png").pathname });
} else {
  const svg = await readFile(at("public/icon.svg"), "utf8");
  const shot = async (size, markup) => {
    const page = await browser.newPage({ viewport: { width: size, height: size } });
    await page.setContent(`<style>*{margin:0}svg{display:block;width:${size}px;height:${size}px}</style>${markup}`);
    const png = await page.screenshot({ omitBackground: true });
    await page.close();
    return png;
  };
  // On the home screen it has no corners of its own and the app icon's own proportions.
  const full = svg.replace(/<rect [^>]*>/, (r) => r.replace(/ rx="\d+"/, "")).replace(/ transform="[^"]*"/, "");
  await writeFile(at("public/apple-icon.png"), await shot(180, full));
  const sizes = [16, 32, 48], pngs = [];
  for (const s of sizes) pngs.push(await shot(s, svg));
  const head = Buffer.alloc(6 + 16 * sizes.length);
  head.writeUInt16LE(1, 2); head.writeUInt16LE(sizes.length, 4);
  let offset = head.length;
  pngs.forEach((png, i) => {
    const o = 6 + 16 * i;
    head.writeUInt8(sizes[i], o); head.writeUInt8(sizes[i], o + 1);
    head.writeUInt16LE(1, o + 4); head.writeUInt16LE(32, o + 6);
    head.writeUInt32LE(png.length, o + 8); head.writeUInt32LE(offset, o + 12);
    offset += png.length;
  });
  await writeFile(at("public/favicon.ico"), Buffer.concat([head, ...pngs]));
}
await browser.close();
