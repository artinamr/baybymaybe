// The film from another origin: every request it makes there, and whether one of them had to be asked for beforehand.
import { open, sleep } from "./chrome.mjs";
const base = process.argv[2] ?? "http://127.0.0.1:3150", other = process.argv[3] ?? "http://127.0.0.1:3149", query = process.argv[4] ?? "";
const { b, p } = await open({ w: 1440, h: 810 });
const enough = setTimeout(async () => { console.log("time's up"); await b.close(); process.exit(1); }, 100000);
const cdp = await p.createCDPSession();
await cdp.send("Network.enable");
const R = {}, own = [];
cdp.on("Network.requestWillBeSent", (e) => { const u = e.request.url; if (u.startsWith(other)) R[e.requestId] = { url: u.slice(other.length), method: e.request.method, type: e.type, headers: Object.keys(e.request.headers).filter((h) => !/^(user-agent|sec-|referer|origin|accept)/i.test(h)), credentials: null }; else if (/\/story\/(film|door)/.test(u)) own.push(u.slice(base.length)); });
cdp.on("Network.requestWillBeSentExtraInfo", (e) => { if (R[e.requestId]) R[e.requestId].cookie = e.headers.Cookie ?? e.headers.cookie ?? null; });
const bad = [];
p.on("requestfailed", (r) => bad.push(`${r.url()} ${r.failure()?.errorText}`));
await p.goto(`${base}/story/?${query}`, { waitUntil: "domcontentloaded" });
await p.waitForFunction(() => window.__story?.player.ready, { timeout: 60000, polling: 60 });
await sleep(700);
await p.evaluate(() => document.querySelectorAll(".st-door .st-btn")[1]?.click());
await p.waitForFunction(() => window.__story.way() === null && window.__story.state().Ps > 0.05, { timeout: 30000, polling: 60 });
const out = [];
for (const P of [2.43, 8.48, 17.98, 27.76]) {
  await p.evaluate((P) => window.__story.jump(P), P);
  const t = Date.now();
  await p.waitForFunction(() => { const s = window.__story.state(); return ["film", "still", "tape"].includes(s.kind) && Math.abs(s.shown - s.wanted) < 2 && !s.fading; }, { timeout: 30000, polling: 30 }).catch(() => {});
  await sleep(1200);
  const s = await p.evaluate(() => { const s = window.__story.state(); const px = window.__story.player.read(200, 200, 40, 40); let v = 0; for (let i = 0; i < px.length; i += 4) v += px[i] + px[i + 1] + px[i + 2]; return { kind: s.kind, off: Math.abs(s.shown - s.wanted).toFixed(1), codec: s.codec, light: (v / px.length * 4 / 3).toFixed(1), errors: s.errors }; });
  out.push(`P ${P}: ${s.kind} (${s.codec}), ${s.off} pictures off, light ${s.light}, errors ${s.errors}`);
}
console.log(out.join("\n"));
const all = Object.values(R);
const kinds = {};
for (const r of all) { const k = `${r.method} ${r.type}`; kinds[k] = (kinds[k] ?? 0) + 1; }
console.log(`requests to the other origin: ${JSON.stringify(kinds)}; asked for beforehand (OPTIONS or a preflight): ${all.filter((r) => r.method === "OPTIONS" || r.type === "Preflight").length}; with a cookie: ${all.filter((r) => r.cookie).length}; own headers: ${JSON.stringify([...new Set(all.flatMap((r) => r.headers))])}`);
console.log(`from the page's own address: ${[...new Set(own)].join(", ")}`);
console.log(bad.length ? `failed: ${bad.slice(0, 5).join(" | ")}` : "nothing failed");
clearTimeout(enough);
await b.close();
process.exit(0);
