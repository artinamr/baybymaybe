// The other home of the film doesn't answer at all.
import { open, sleep } from "./chrome.mjs";
const { b, p } = await open({ w: 1440, h: 810 });
const t0 = Date.now();
await p.goto(`${process.argv[2]}/story/`, { waitUntil: "domcontentloaded" });
await p.waitForFunction(() => document.documentElement.dataset.st === "nofilm", { timeout: 40000, polling: 60 }).then(() => console.log(`PASS the written story after ${Date.now() - t0} ms`), () => console.log("FAIL still waiting after 40 s"));
await b.close();
process.exit(0);
