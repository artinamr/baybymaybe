// What has to be drawn once beforehand so that the film's last moment doesn't wait for it. usage: endwarm.mjs <base> <variant>
import { open, sleep } from "./chrome.mjs";
const base = process.argv[2] ?? "http://127.0.0.1:3147";
const { b, p } = await open({ w: 1440, h: 810, dpr: 1 });
const enough = setTimeout(async () => { console.log("time's up"); await b.close(); process.exit(1); }, 60000);
await p.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
await p.waitForFunction(() => window.__story?.state().ready, { timeout: 60000, polling: 60 });
await sleep(500);
await p.evaluate(() => document.querySelectorAll(".st-door .st-btn")[1]?.click());
await p.waitForFunction(() => window.__story.way() === null && window.__story.state().Ps > 0.05, { timeout: 30000, polling: 60 });
await sleep(1200);
await p.evaluate(() => window.__story.jump(27.76));
await sleep(600);
const variant = process.argv[3] ?? "none";
await p.evaluate(async (variant) => {
  window.__G = [];
  let was = performance.now();
  const tick = (now) => { requestAnimationFrame(tick); if (now - was > 30) window.__G.push([now - was, window.__story.state().Ps]); was = now; };
  requestAnimationFrame(tick);
  const frames = (n) => new Promise((r) => { const f = () => (n-- ? requestAnimationFrame(f) : r()); f(); });
  if (variant === "none") return;
  const end = document.querySelector(".st-end-in").cloneNode(true);
  end.className += " st-ghost";
  if (variant === "paper" || variant === "all") end.style.background = "var(--paper)";
  if (variant === "come" || variant === "all") { end.style.transform = "translateY(12.4px)"; }
  if (variant === "real") {
    // The real thing, for a moment, as it will be.
    const s = document.querySelector(".st-end");
    s.style.opacity = "0.004";
    document.documentElement.setAttribute("data-st-paper", "");
    await frames(8);
    document.documentElement.removeAttribute("data-st-paper");
    await frames(8);
    s.style.opacity = "";
    return;
  }
  document.body.append(end);
  await frames(8);
  if (variant === "all") { end.style.transform = ""; await frames(8); }
  end.remove();
}, variant);
await sleep(300);
const early = await p.evaluate(() => window.__G.splice(0));
await p.waitForFunction(() => window.__story.state().Ps > 29.58, { timeout: 40000, polling: 60 });
await sleep(1200);
const late = await p.evaluate(() => window.__G);
console.log(`${variant}: warming cost ${early.map((g) => g[0].toFixed(0)).join(", ") || "nothing"}; on the way to the end ${late.map((g) => `${g[0].toFixed(0)} ms at ${g[1].toFixed(2)}`).join(", ") || "no long frame"}`);
clearTimeout(enough);
await b.close();
process.exit(0);
