// warmseen.mjs <base>: can the rehearsal behind the start screen be seen? The same still start screen with and without it, picture against picture
import { open, sleep } from "./chrome.mjs";
import fs from "node:fs";
const [, , base] = process.argv;
const { b, p } = await open({ w: 1440, h: 810, dpr: 1 });
const dir = "C:/Nerodyn/story-film/player/shots";
try {
  await p.emulateMediaFeatures([{ name: "prefers-reduced-motion", value: "reduce" }]);
  await p.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
  await p.waitForFunction(() => document.documentElement.hasAttribute("data-st-lit") && window.__story, { timeout: 60000 });
  await sleep(4000);
  const set = (act) => p.evaluate((act) => {
    const root = document.documentElement;
    act ? root.setAttribute("data-st-warm", act) : root.removeAttribute("data-st-warm");
    document.querySelectorAll('.st-card:is([data-ch="open"], [data-ch="website"])').forEach((e) => e.toggleAttribute("data-on", !!act));
    document.querySelector(".st-ground").toggleAttribute("data-at", false);
    if (act === "foot") document.querySelector(".st-ground").setAttribute("data-at", "foot");
  }, act);
  for (const [i, act] of [null, null, "come", "stand", "foot"].entries()) {
    await set(act);
    await sleep(1600);
    fs.writeFileSync(`${dir}/warm-${i}.png`, await p.screenshot({ type: "png" }));
  }
} finally { await b.close(); }
