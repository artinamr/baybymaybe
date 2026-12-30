// card.mjs <base> <folder for the answers> <frame,frame,...> [query]: what the page has in its textures of some of the film's pictures: how near things are (R8, 480x270) and how they go (RG16F, 240x135, points), as raw bytes.
import { open } from "../harness/chrome.mjs";
import fs from "node:fs";
const [, , base, out, fs_, query = ""] = process.argv;
fs.mkdirSync(out, { recursive: true });
const { b: browser, p: page } = await open({ w: 1920, h: 1080, dpr: 1 });
await page.goto(`${base}/story/?at=3&freeze=1&hud=0${query}`, { waitUntil: "domcontentloaded" });
await page.waitForFunction(() => window.__story?.state().kind === "film", { timeout: 60000 });
const lead = await page.evaluate(() => window.__story.reel.frame(0));
for (const k0 of fs_.split(",").map(Number)) {
  const k = k0 + lead;
  const s = await page.evaluate(async (k) => {
    const { reel, jump, state, player } = window.__story;
    jump(reel.P(reel.time(k)));
    for (let i = 0; i < 200; i++) {
      await new Promise((r) => setTimeout(r, 50));
      const s = state();
      if (s.kind === "film" && Math.abs(s.shown - k) < 0.01 && !s.fading) break;
    }
    const slot = player.proj.get(k);
    if (!slot) return null;
    const gl = player.pic.gl;
    const b64 = (u) => {
      let t = "";
      const v = new Uint8Array(u.buffer);
      for (let i = 0; i < v.length; i += 32768) t += String.fromCharCode(...v.subarray(i, i + 32768));
      return btoa(t);
    };
    gl.bindFramebuffer(gl.FRAMEBUFFER, slot.fd);
    const d = new Uint8Array(slot.dw * slot.dh * 4);
    gl.readPixels(0, 0, slot.dw, slot.dh, gl.RGBA, gl.UNSIGNED_BYTE, d);
    const w = slot.dw >> 1, h = slot.dh >> 1;
    const m = new Float32Array(w * h * 4);
    if (slot.fm) {
      gl.bindFramebuffer(gl.FRAMEBUFFER, slot.fm);
      gl.readPixels(0, 0, w, h, gl.RGBA, gl.FLOAT, m);
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    const s = state();
    return { d: b64(d.filter((_, i) => i % 4 === 0)), m: b64(m.filter((_, i) => i % 4 < 2)), dw: slot.dw, dh: slot.dh, shown: s.shown, codec: s.codec, hard: s.hard, goes: slot.goes, lost: player.pic.lost };
  }, k);
  if (!s) { console.log(k, "not there"); continue; }
  fs.writeFileSync(`${out}/${k0}.d`, Buffer.from(s.d, "base64"));
  fs.writeFileSync(`${out}/${k0}.m`, Buffer.from(s.m, "base64"));
  console.log(k0, s.shown, s.codec, s.hard, s.goes, `${s.dw}x${s.dh}`, "taken off:", s.lost);
}
await browser.close();
