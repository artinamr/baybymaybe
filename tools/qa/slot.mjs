// Run a heavy command only when a slot in the shared pool is free, so the
// parallel lanes never run more builds / headless Chromes at once than this
// machine's RAM (14 GB) and integrated GPU can take.
//
// usage: node tools/qa/slot.mjs <command...>
//   e.g. node tools/qa/slot.mjs npm run build
//        node tools/qa/slot.mjs node tools/qa/domstills.mjs ...
// env:   SLOT_LANE=<your lane name> (shown to others while you hold a slot)
//        SLOT_WAIT_MIN=<minutes to wait before giving up, default 8>
// Exit code 75 = no slot within the wait: just run the same command again.
// The locks live in C:/Nerodyn/wt/locks for the whole machine (every copy of
// this script shares them); a lock whose process is gone frees itself.
// (Round 30's copy lived in C:/Nerodyn/wt/bin; this one is the same script.)
import fs from "node:fs";
import path from "node:path";
import { spawn } from "node:child_process";

const POOL = 2;
const DIR = "C:/Nerodyn/wt/locks";
const cmd = process.argv.slice(2);
if (!cmd.length) {
  console.error("usage: node slot.mjs <command...>");
  process.exit(2);
}
fs.mkdirSync(DIR, { recursive: true });
const lane = process.env.SLOT_LANE || path.basename(process.cwd());
const waitMs = (+process.env.SLOT_WAIT_MIN || 8) * 60_000;

function alive(pid) {
  try {
    process.kill(pid, 0);
    return true;
  } catch (e) {
    return e.code === "EPERM";
  }
}

// RAM is the scarce thing here (about 1.5 GB free with the owner's browser
// open): take a slot only when enough is free, unless we have already waited
// two minutes for memory (then go anyway rather than starve).
import os from "node:os";
const MIN_FREE = 700 * 1024 * 1024;
const memT0 = Date.now();
function memOk() {
  return os.freemem() >= MIN_FREE || Date.now() - memT0 > 120_000;
}

function tryTake() {
  if (!memOk()) return null;
  for (let i = 0; i < POOL; i++) {
    const d = path.join(DIR, `slot-${i}`);
    try {
      fs.mkdirSync(d);
      fs.writeFileSync(path.join(d, "owner.json"), JSON.stringify({ pid: process.pid, lane, cmd: cmd.join(" ").slice(0, 200), at: new Date().toISOString() }));
      return d;
    } catch {
      // Taken: free it if its owner is gone (a killed tool call) or it is ancient.
      try {
        const o = JSON.parse(fs.readFileSync(path.join(d, "owner.json"), "utf8"));
        const age = Date.now() - Date.parse(o.at);
        if (!alive(o.pid) || age > 45 * 60_000) fs.rmSync(d, { recursive: true, force: true });
      } catch {
        try {
          const st = fs.statSync(d);
          if (Date.now() - st.mtimeMs > 60_000) fs.rmSync(d, { recursive: true, force: true });
        } catch {}
      }
    }
  }
  return null;
}

const t0 = Date.now();
let slot = tryTake();
let said = false;
while (!slot) {
  if (Date.now() - t0 > waitMs) {
    const held = fs.readdirSync(DIR).map((n) => {
      try {
        return JSON.parse(fs.readFileSync(path.join(DIR, n, "owner.json"), "utf8"));
      } catch {
        return null;
      }
    });
    console.error("slot: no free slot in " + waitMs / 60000 + " min; held by " + JSON.stringify(held) + ". Run the same command again.");
    process.exit(75);
  }
  if (!said) {
    console.error("slot: all " + POOL + " slots busy, waiting...");
    said = true;
  }
  await new Promise((r) => setTimeout(r, 1500 + Math.random() * 1500));
  slot = tryTake();
}
if (said) console.error("slot: got " + path.basename(slot) + " after " + Math.round((Date.now() - t0) / 1000) + " s");

const release = () => {
  try {
    fs.rmSync(slot, { recursive: true, force: true });
  } catch {}
};
process.on("exit", release);
for (const s of ["SIGINT", "SIGTERM", "SIGHUP"]) process.on(s, () => { release(); process.exit(130); });

// cmd.exe runs the line (npm/npx are .cmd files): quote each argument that has
// spaces or shell characters so it arrives as one argument.
const line = cmd.map((a) => (a === "" ? '""' : /[\s&|<>^()"%!,;=]/.test(a) ? `"${a.replace(/"/g, '\\"')}"` : a)).join(" ");
const child = spawn(line, { stdio: "inherit", shell: true, env: process.env });
child.on("exit", (code, sig) => {
  release();
  process.exit(code ?? (sig ? 1 : 0));
});
