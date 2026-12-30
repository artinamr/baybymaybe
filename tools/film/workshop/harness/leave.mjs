// node harness/leave.mjs <base> : does the page notice when the pointer leaves the window?
import { open, sleep } from "./chrome.mjs";
const { b, p } = await open({ w: 1440, h: 810, dpr: 1 });
await p.goto(`${process.argv[2]}/story/?at=8.48`);
await p.waitForFunction("window.__story", { timeout: 60000 });
await p.evaluate(() => { window.seen = []; for (const t of ["pointerleave", "mouseleave", "pointerout", "mouseout"]) document.addEventListener(t, (e) => seen.push([t, e.target === document ? "document" : e.target.tagName, e.relatedTarget?.tagName ?? null])); });
await p.mouse.move(900, 300); await sleep(300);
await p.mouse.move(1300, 5, { steps: 4 }); await sleep(100);
await p.mouse.move(1300, -20, { steps: 3 }); await sleep(400);
console.log(JSON.stringify(await p.evaluate(() => seen.slice(-6))));
await b.close();
