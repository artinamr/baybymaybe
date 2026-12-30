// The page without the film's files (a build at home): the start screen gives way to the written story.
import { open, sleep } from "./chrome.mjs";
const { b, p } = await open({ w: 1440, h: 810 });
const errs = [];
p.on("pageerror", (e) => errs.push(e.message));
await p.goto(`${process.argv[2]}/story/`, { waitUntil: "load" });
await sleep(3500);
const s = await p.evaluate(() => ({ st: document.documentElement.dataset.st, h1: document.querySelector("h1")?.innerText.slice(0, 80), door: getComputedStyle(document.querySelector(".st-door") ?? document.body).display, text: document.querySelector("#transcript")?.innerText.length, y: document.documentElement.scrollHeight, film: !!window.__story }));
console.log(JSON.stringify(s), errs.length ? errs : "no page errors");
await p.screenshot({ path: "C:/Nerodyn/story-film/player/shots/nofilm.png" });
await b.close();
process.exit(0);
