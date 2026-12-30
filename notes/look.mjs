// look.mjs <port> <out dir> <w> <h> <P,P,...|door> : pictures of the page as a visitor sees it
import { createRequire } from "node:module";
import { mkdirSync } from "node:fs";
const req = createRequire("C:/Nerodyn/wt/story/package.json");
const pp = req("puppeteer-core");
const [port, out, w, h, ps] = process.argv.slice(2);
mkdirSync(out, { recursive: true });
const b = await pp.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, args: ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", "--mute-audio", `--window-size=${w},${h}`] });
for (const p of ps.split(",")) {
  const g = await b.newPage();
  await g.setViewport({ width: +w, height: +h, deviceScaleFactor: 1 });
  await g.goto(`http://127.0.0.1:${port}/story/${p === "door" ? "" : `?at=${p}`}`, { waitUntil: "load" });
  await new Promise((r) => setTimeout(r, p === "door" ? 9000 : 7000));
  await g.screenshot({ path: `${out}/${p.replace(".", "_")}.png` });
  console.log(p, "done");
  await g.close();
}
await b.close();
