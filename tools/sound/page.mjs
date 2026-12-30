// An empty page that has the story's modules, straight from their TypeScript, and its recordings: for the checks that play
// the score (tools/qa/film-sound.mjs into a file; live.mjs to a loudspeaker, muted). No site build is needed.
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import puppeteer from "puppeteer-core";

const require = createRequire(import.meta.url);
const ts = require("typescript");
/** (Another working copy of the site can be listened to as well: STORY=<its folder>.) */
export const ROOT = path.resolve(process.env.STORY ?? path.join(import.meta.dirname, "../.."));

/** When things happen in the film, if it brings its own list of it. */
export function countsOf(film = path.join(ROOT, "public/story/film.json")) {
  return fs.existsSync(film) ? JSON.parse(fs.readFileSync(film, "utf8")).counts : undefined;
}

/**
 * The page, open: `page`, what went wrong in it (`errs`), and `close`. `slow`: the recordings come at so many bytes a second.
 * `other`: as in a browser that hasn't what only some have: no sound code of our own, nothing that holds a gain where it is,
 * and a gain that only says what it was last told, not what it is. `faults`: what goes wrong with which file, how many times
 * ({ page: ["silent", 1], day: ["gone", 99], hall: ["short", 1] }: half of it comes, and then nothing any more; it isn't
 * there; half of it, and the line is closed). (`hall.js`: the hall's code.)
 */
export async function open(flags = [], slow = 0, other = false, faults = {}) {
  const wrong = (name, r, b, type) => {
    const f = faults[name];
    if (!f || f[1]-- <= 0) return false;
    if (f[0] === "gone") return r.writeHead(404).end(), true;
    r.writeHead(200, { "content-type": type, "content-length": b.length });
    r.write(b.subarray(0, b.length >> 1));
    if (f[0] === "short") setTimeout(() => r.destroy(), 200);
    return true;
  };
  const server = http.createServer(async (q, r) => {
    const p = decodeURIComponent(new URL(q.url, "http://x").pathname);
    if (p === "/") return r.writeHead(200, { "content-type": "text/html" }).end("<!doctype html><title>score</title>");
    if (p === "/favicon.ico") return r.writeHead(204).end();
    if (p === "/story/sound/hall.js") {
      const b = fs.readFileSync(path.join(ROOT, "public", p));
      return wrong("hall.js", r, b, "text/javascript") || r.writeHead(200, { "content-type": "text/javascript" }).end(b);
    }
    if (/^\/story\/sound\/[\w.]+\.mp3$/.test(p)) {
      const f = path.join(ROOT, "public", p);
      if (!fs.existsSync(f)) return r.writeHead(404).end();
      const b = fs.readFileSync(f);
      if (wrong(path.basename(p).split(".")[0], r, b, "audio/mpeg")) return;
      r.writeHead(200, { "content-type": "audio/mpeg", "content-length": b.length });
      for (let a = 0; slow && a < b.length; a += slow / 20) {
        r.write(b.subarray(a, a + slow / 20));
        await new Promise((done) => setTimeout(done, 50));
      }
      return slow ? r.end() : r.end(b);
    }
    const f = path.join(ROOT, p.replace(/^\/m\//, "").replace(/\.js$/, ".ts"));
    if (!p.startsWith("/m/") || !f.startsWith(ROOT) || !fs.existsSync(f)) return r.writeHead(404).end();
    const js = ts
      .transpileModule(fs.readFileSync(f, "utf8"), { compilerOptions: { target: "ES2022", module: "ESNext" } })
      .outputText.replace(/from "(\.[^"]*)"/g, 'from "$1.js"')
      .replace(/from "@\/([^"]*)"/g, 'from "/m/$1.js"');
    r.writeHead(200, { "content-type": "text/javascript" }).end(js);
  });
  await new Promise((done) => server.listen(0, "127.0.0.1", done));
  const win = process.platform === "win32";
  const browser = await puppeteer.launch({ executablePath: process.env.CHROME || (win ? "C:/Program Files/Google/Chrome/Application/chrome.exe" : "/opt/pw-browsers/chromium"), headless: true, protocolTimeout: 900000, args: ["--no-sandbox", "--mute-audio", ...flags] });
  const errs = [];
  const page = await browser.newPage();
  page.on("pageerror", (e) => errs.push(String(e)));
  page.on("console", (m) => ["error", "warn"].includes(m.type()) && errs.push(m.text()));
  await page.evaluateOnNewDocument(() => (window.process = { env: {} }));
  if (other)
    await page.evaluateOnNewDocument(() => {
      delete AudioParam.prototype.cancelAndHoldAtTime;
      delete BaseAudioContext.prototype.audioWorklet;
      const { set } = Object.getOwnPropertyDescriptor(AudioParam.prototype, "value");
      const said = new WeakMap();
      Object.defineProperty(AudioParam.prototype, "value", {
        get() {
          return said.get(this) ?? this.defaultValue;
        },
        set(v) {
          said.set(this, v);
          set.call(this, v);
        },
      });
    });
  await page.goto(`http://127.0.0.1:${server.address().port}/`);
  return {
    page,
    errs,
    close: async () => {
      await browser.close();
      server.close();
    },
  };
}

/** A sound the page has as `window.sound` (two channels), brought here in pieces: a message to the browser has its limits. */
export async function fetched(page, length) {
  const out = [];
  for (const c of [0, 1]) {
    const d = new Float32Array(length);
    for (let a = 0; a < length; a += 1 << 20) {
      const s = await page.evaluate(
        (c, a, z) => {
          const u = new Uint8Array(window.sound[c].slice(a, z).buffer);
          let t = "";
          for (let i = 0; i < u.length; i += 32768) t += String.fromCharCode(...u.subarray(i, i + 32768));
          return btoa(t);
        },
        c,
        a,
        Math.min(length, a + (1 << 20))
      );
      const b = Buffer.from(s, "base64");
      d.set(new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)), a);
    }
    out.push(d);
  }
  return out;
}

/** ...and into a file, 24 bits deep. */
export function wav(file, [left, right], rate) {
  const n = left.length;
  const b = Buffer.alloc(44 + n * 6);
  b.write("RIFF", 0);
  b.writeUInt32LE(36 + n * 6, 4);
  b.write("WAVEfmt ", 8);
  b.writeUInt32LE(16, 16);
  b.writeUInt16LE(1, 20);
  b.writeUInt16LE(2, 22);
  b.writeUInt32LE(rate, 24);
  b.writeUInt32LE(rate * 6, 28);
  b.writeUInt16LE(6, 32);
  b.writeUInt16LE(24, 34);
  b.write("data", 36);
  b.writeUInt32LE(n * 6, 40);
  const s24 = (v) => Math.round(Math.max(-1, Math.min(1, v)) * 8388607);
  for (let i = 0; i < n; i++) {
    b.writeIntLE(s24(left[i]), 44 + i * 6, 3);
    b.writeIntLE(s24(right[i]), 47 + i * 6, 3);
  }
  fs.writeFileSync(file, b);
}
