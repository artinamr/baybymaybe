// ways.mjs <base> [query] [P]: what the page has found out about the way its pictures come through the browser.
import { open } from "../harness/chrome.mjs";
const [, , base, query = "", P = "3"] = process.argv;
const { b, p } = await open({ w: 1440, h: 810, dpr: 1 });
await p.goto(`${base}/story/?at=${P}&hud=0${query}`, { waitUntil: "domcontentloaded" });
await p.waitForFunction(() => window.__story?.state().kind === "film", { timeout: 40000 });
await new Promise((r) => setTimeout(r, 2500));
console.log(await p.evaluate(() => {
  const { player: q } = window.__story;
  const w = q.pic.ways.get(q.stream.stream) ?? null;
  return JSON.stringify({ stream: q.stream.stream.name, way: w, decoded: q.proj.decoded, layout: !!q.stream.stream.depth });
}));
await b.close();
