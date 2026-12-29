// bench.mjs levels|speed <files...>  (EXE=edge, HW=prefer-software, ROUNDS=6, TURNS=3)
import http from "node:http"; import fs from "node:fs"; import path from "node:path";
import { open } from "../harness/chrome.mjs"; import { execFileSync } from "node:child_process";
const D = "C:/Nerodyn/story-film/player/ten/";
const srv = http.createServer((q, r) => { const f = path.join(D, path.basename(decodeURIComponent(q.url.split("?")[0]))); if (!fs.existsSync(f) || fs.statSync(f).isDirectory()) return r.writeHead(404).end(); r.writeHead(200, { "content-type": f.endsWith("html") ? "text/html" : "application/octet-stream" }); fs.createReadStream(f).pipe(r); }).listen(0);
await new Promise((r) => srv.once("listening", r));
const [what, ...files] = process.argv.slice(2);
const exe = process.env.EXE === "edge" ? "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" : undefined;
const { b, p } = await open({ w: 1280, h: 720, ...(exe ? { exe } : {}) });
const load = () => { try { return execFileSync("node", ["C:/Nerodyn/story-film/player/harness/load.mjs"]).toString().trim(); } catch { return "?"; } };
try {
  await p.goto(`http://localhost:${srv.address().port}/page.html`);
  if (what === "levels") for (const f of files) console.log(JSON.stringify(await p.evaluate((f) => levels(f, 8), f).catch((e) => f + ": " + e.message), null, 1));
  else {
    const all = {}; console.log(load());
    for (let i = 0; i < +(process.env.TURNS ?? 3); i++) for (const f of files) { const r = await p.evaluate((f, n, k, h) => speed(f, n, k, h), f, +(process.env.ROUNDS ?? 6), /av1/.test(f) ? 32 : 24, process.env.HW || null); (all[f] ??= []).push(r.err ?? r.fps); all[f].fmt = r.fmt; }
    for (const [f, a] of Object.entries(all)) console.log(f.padEnd(40), a.join(" "), " ", a.fmt); console.log(load());
  }
} finally { await b.close(); srv.close(); }
