// Real Safari on the Mac, driven by Apple's own driver: pictures of the page at some places, then a run through it with a real click (so with sound).
import { spawn, execSync } from "node:child_process"; import fs from "node:fs";
const OUT = "out", B = "http://127.0.0.1:4444", nap = (ms) => new Promise((r) => setTimeout(r, ms));
const drv = spawn("safaridriver", ["--port", "4444"], { stdio: "inherit" }); await nap(2500);
const w = async (m, p, b) => { const r = await fetch(B + p, { method: m, headers: { "Content-Type": "application/json" }, body: b ? JSON.stringify(b) : undefined }); const j = await r.json(); if (!r.ok) throw new Error(p + " " + JSON.stringify(j).slice(0, 400)); return j.value; };
let s;
try {
  const v = await w("POST", "/session", { capabilities: { alwaysMatch: { browserName: "safari" } } }); s = "/session/" + v.sessionId; console.log("Safari", JSON.stringify(v.capabilities).slice(0, 300));
  await w("POST", s + "/window/rect", { x: 0, y: 0, width: 1440, height: 1000 });
  const shot = async (n) => { fs.writeFileSync(`${OUT}/mac-${n}.png`, Buffer.from(await w("GET", s + "/screenshot"), "base64")); try { execSync(`screencapture -x -t jpg ${OUT}/mac-${n}-screen.jpg`); } catch (e) { console.log("no screencapture", String(e).slice(0, 100)); } };
  await w("POST", s + "/url", { url: "http://localhost:3100/story/?tag=mac-door" }); await nap(10000); await shot("door");
  for (const p of (process.env.PLACES ?? "2.0,7.0,16.4,19.6,27.2").split(",")) { await w("POST", s + "/url", { url: `http://localhost:3100/story/?at=${p}&tag=mac-${p}` }); await nap(9000); await shot(p.replace(".", "_")); }
  // With a real click on the first button: sound.
  await w("POST", s + "/url", { url: "http://localhost:3100/story/?tag=mac-sound" }); await nap(8000);
  const el = await w("POST", s + "/element", { using: "css selector", value: ".st-door .st-btn-pri" });
  await w("POST", `${s}/element/${Object.values(el)[0]}/click`, {}); await nap(9000); await shot("sound-in");
  const js = (script) => w("POST", s + "/execute/sync", { script, args: [] });
  console.log("after the click:", JSON.stringify(await js("const s = window.__story.state(); return {P: s.P, sound: s.sound, codec: s.codec, hard: s.hard, errors: s.errors, playing: s.playing}")));
  await w("POST", s + "/url", { url: "http://localhost:3100/story/?go=1&tag=mac-go" }); await nap(36000); await shot("go-end");
} catch (e) { console.log("FAILED", e.stack); }
try { if (s) await w("DELETE", s); } catch {}
drv.kill();
