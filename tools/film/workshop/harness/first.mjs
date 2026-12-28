import { open, sleep } from "./chrome.mjs";
const url = process.argv[2] || "http://127.0.0.1:3141/?at=1.7";
const out = process.argv[3] || "C:/Nerodyn/story-film/player/shots/first.png";
const { b, p } = await open();
await p.goto(url);
for (let i = 0; i < 60; i++) {
  await sleep(250);
  const s = await p.evaluate(() => ({ r: window.READY, f: window.FAILED, pr: window.film?.progress }));
  if (s.r || s.f) { console.log(JSON.stringify(s)); break; }
  if (i % 8 === 7) console.log(JSON.stringify(s));
}
await sleep(2500);
console.log(JSON.stringify(await p.evaluate(() => window.__story?.state())));
await p.screenshot({ path: out });
await b.close();
