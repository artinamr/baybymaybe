// costs.mjs <base> [n] : what the page measures of this machine's graphics behind the door, several times over
import { open, sleep } from "./chrome.mjs";
for (let i = 0; i < +(process.argv[3] || 4); i++) {
  const { b, p } = await open({ w: 1440, h: 810, dpr: 1 });
  await p.goto(`${process.argv[2]}/story/?at=3.75`);
  await p.waitForFunction("window.__story?.state().ready", { timeout: 60000 });
  await sleep(1500);
  console.log(await p.evaluate(() => { const s = window.__story.state(), q = window.__story.player; return `cost ${s.cost?.toFixed(2)} scale ${q.scale} canvas ${s.canvas} dim ${q.dim} lamp ${JSON.stringify(s.lamp)}`; }));
  await b.close();
}
