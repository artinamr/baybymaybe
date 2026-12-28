import puppeteer from "file:///C:/Nerodyn/wt/story/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
export async function open({ w = 1920, h = 1080, dpr = 1, args = [], exe = "C:/Program Files/Google/Chrome/Application/chrome.exe" } = {}) {
  const b = await puppeteer.launch({ executablePath: exe, headless: true, protocolTimeout: 600000, args: ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", `--window-size=${w},${h}`, ...args], defaultViewport: { width: w, height: h, deviceScaleFactor: dpr } });
  const p = await b.newPage();
  p.on("pageerror", (e) => console.log("PAGE ERROR", e.message, (e.stack || "").split("\n").slice(1, 4).join(" | ")));
  p.on("console", (m) => { if (["error", "warn", "warning"].includes(m.type())) console.log("console", m.type(), m.text(), m.args().length ? "" : ""); });
  return { b, p };
}
export const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
