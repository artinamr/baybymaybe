// The small print on a phone: the last page's line and the credit under the written story. Where it stands, how large, how well it reads; and one picture of each.
import { open, sleep } from "./chrome.mjs";
const base = process.argv[2] ?? "http://127.0.0.1:3147";
const w = +(process.argv[3] ?? 402), h = +(process.argv[4] ?? 874);
const { b, p } = await open({ w, h, dpr: 2 });
const enough = setTimeout(async () => { console.log("time's up"); await b.close(); process.exit(1); }, 80000);
await p.goto(`${base}/story/?at=29.55`, { waitUntil: "domcontentloaded" });
await p.waitForFunction(() => window.__story?.frames() > 5, { timeout: 40000, polling: 60 });
await sleep(2500);
const all = () => p.evaluate(() => {
  const out = [];
  const lum = (c) => { const [r, g, b] = c.match(/[\d.]+/g).map(Number).map((v) => (v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) {
    const t = walk.currentNode, e = t.parentElement;
    if (!t.textContent.trim() || !e.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue;
    const r = document.createRange(); r.selectNodeContents(t);
    const q = r.getBoundingClientRect();
    if (q.width < 2 || q.bottom < 0 || q.top > innerHeight) continue;
    const s = getComputedStyle(e);
    out.push({ text: t.textContent.trim().slice(0, 60), size: parseFloat(s.fontSize), x: Math.round(q.left), r: Math.round(innerWidth - q.right), y: Math.round(q.top), b: Math.round(innerHeight - q.bottom), color: s.color, L: +lum(s.color).toFixed(3) });
  }
  return { at: scrollY, wide: document.documentElement.scrollWidth, out };
});
const say = (t, r) => { console.log(`${t} (page ${r.wide} wide)`); for (const o of r.out) console.log(`  ${o.size.toFixed(1)} px  x ${o.x} right ${o.r} y ${o.y} bottom ${o.b}  ${o.color}  "${o.text}"`); };
say("the last page", await all());
await p.screenshot({ path: "C:/Nerodyn/story-film/player/shots/small-end.png" });
await p.evaluate(() => { const c = [...document.querySelectorAll("#transcript *")].filter((e) => /sound|record/i.test(e.textContent) && e.children.length < 6).at(-1); (c ?? document.getElementById("transcript").lastElementChild).scrollIntoView({ block: "center" }); });
await sleep(1200);
say("under the written story", await all());
await p.screenshot({ path: "C:/Nerodyn/story-film/player/shots/small-credit.png" });
clearTimeout(enough);
await b.close();
process.exit(0);
