// The score on a real page, in real time, to a loudspeaker (muted): what it costs, and whether anything is ever late.
// The page does what components/story/film/run.ts does: the score is made behind the door, a little in every frame; then
// somebody wants sound, the way in plays, and the film runs, a second to a second.
//
//   node tools/sound/live.mjs [--from -4] [--to 160] [--slow 4] [--link 400000] [--wav f.wav --notes f.json]
//        [--legs "78>104, 97>90, =150>156, off 2, hush 2, stand 4"] [--fine]
//
//   --slow   so many times slower a machine (for the page's own thread; what the sound's thread would need is worked out)
//   --link   the recordings come at so many bytes a second
//   --faults '{"page":["silent",1],"day":["gone",99]}'   what goes wrong with which file, how many times (page.mjs)
//   --legs   where the film goes: from > to at its own pace (with * a speed: 10>40*2.6), = jumps there; off, hush, stand: so many seconds
//   --fine   which kinds of nodes the sound's thread spends its time on (the telling costs as much again)
//
// It says, for every scene: how much of its time the thread that makes the sound needs (from Chrome's own trace: on
// average, and for the worst of its little buffers; at 100% it would drop out), how many voices there are, how long the
// score takes in a frame; and how many times the loudspeaker went without (AudioContext.playbackStats: Chrome only).
import fs from "node:fs";
import { countsOf, fetched, open, wav } from "./page.mjs";

const arg = (name, or) => (process.argv.includes(name) ? process.argv[process.argv.indexOf(name) + 1] : or);
const SLOW = +arg("--slow", 1);
const [FROM, TO] = [+arg("--from", -4), +arg("--to", 160)];
const LEGS = arg("--legs", `${FROM}>${TO}`);
const REC = !!arg("--wav");
const FINE = process.argv.includes("--fine");

const { page, errs, close } = await open(["--autoplay-policy=no-user-gesture-required"], +arg("--link", 0), false, JSON.parse(arg("--faults", "{}")));
let told;
let trace;
try {
  const cdp = await page.createCDPSession();
  await cdp.send("Emulation.setCPUThrottlingRate", { rate: SLOW });
  await page.tracing.start({ categories: ["webaudio", "blink.user_timing", ...(FINE ? ["disabled-by-default-webaudio.audionode"] : [])] });
  told = await page.evaluate(
    async (LEGS, REC, counts) => {
      const [{ Score, ROAD }, tallyM] = await Promise.all(["audio", "tally"].map((n) => import(`/m/components/story/film/${n}.js`)));
      tallyM.follow(counts);
      const frame = () => new Promise((done) => requestAnimationFrame(done));
      const wait = (ms) => new Promise((done) => setTimeout(done, ms));
      const score = new Score();
      const tally = new tallyM.Tally();
      const notes = [];
      const drops = [];
      const times = [];
      const out = { steps: [], each: [], voices: [], frames: [], late: [], state: [] };
      // (Every step of its making by itself, and in what order they came.)
      const steps = score.steps;
      let T = -9;
      score.steps = {
        next: () => {
          const t0 = performance.now();
          const r = steps.next();
          out.each.push([performance.now() - t0, out.each.length, T]);
          return r;
        },
      };

      /* ---- behind the door: 3 seconds with nothing but a still, then a lamp that swings ---- */
      const step = (ms, still) => {
        const t0 = performance.now();
        score.make(ms, still);
        const took = performance.now() - t0;
        if (took > 0.05) out.steps.push([took, still]);
      };
      for (let t0 = performance.now(), n = performance.now(); n - t0 < 1500; ) {
        await frame();
        await wait(0);
        n = performance.now();
        step(8, true);
      }

      /* ---- somebody wants sound ---- */
      const real = AudioNode.prototype.connect;
      const ctx = new AudioContext();
      if (REC) {
        // (All that goes to the loudspeaker goes into a recording as well.)
        const code = `registerProcessor("rec", class extends AudioWorkletProcessor { process([i]) { const none = new Float32Array(128); this.port.postMessage([currentFrame, (i[0] ?? none).slice(), (i[1] ?? i[0] ?? none).slice()]); return true; } });`;
        await ctx.audioWorklet.addModule(URL.createObjectURL(new Blob([code], { type: "text/javascript" })));
        const rec = new AudioWorkletNode(ctx, "rec", { channelCount: 2, channelCountMode: "explicit" });
        const [l, r] = [[], []];
        rec.port.onmessage = ({ data }) => ((out.first ??= data[0]), l.push(data[1]), r.push(data[2]));
        out.rec = [l, r];
        real.call(rec, ctx.destination);
        AudioNode.prototype.connect = function (to, ...more) {
          if (to === ctx.destination) real.call(this, rec);
          return real.call(this, to, ...more);
        };
      }
      T = -4;
      score.attach(ctx);
      score.setOn(true);
      const began = performance.now();
      const begun = ctx.currentTime;
      const told = () => {
        if (!score.band || score.band.heard) return;
        score.band.heard = (e) => {
          notes.push([+(e.at - begun).toFixed(4), e.what, e.note, +e.v.toFixed(4), +e.hold.toFixed(3), e.on, +T.toFixed(3), +e.rate.toFixed(5), Math.round(e.top), +e.out.toFixed(3)]);
          // (Asked for after its moment: heard late.)
          if (e.at < ctx.currentTime + 0.0005) out.late.push([+T.toFixed(2), e.what, +(ctx.currentTime - e.at).toFixed(4)]);
        };
        score.band.dropped = (e) => e.v > 0.003 && drops.push([+(e.at - begun).toFixed(3), +(e.from - begun).toFixed(3), e.what, +e.v.toFixed(4), e.seconds, +T.toFixed(3)]);
        const load = score.band.load.bind(score.band);
        out.packs = [];
        score.band.load = async (k) => {
          const t0 = performance.now();
          await load(k);
          out.packs.push([k, +((t0 - began) / 1000).toFixed(2), +((performance.now() - began) / 1000).toFixed(2), +T.toFixed(1), score.band.has("tooth1")]);
        };
      };

      /* ---- the film ---- */
      let last = performance.now();
      const run = async (fn) => {
        for (;;) {
          const now = await frame();
          const dt = Math.min(0.05, Math.max(0, (now - last) / 1000));
          const gap = now - last;
          last = now;
          told();
          const t0 = performance.now();
          const go = fn(dt);
          const took = performance.now() - t0;
          out.frames.push([T, took, gap]);
          times.push(+T.toFixed(4));
          // (Where the film is, for the trace.)
          if (times.length % 6 === 1) {
            performance.mark(`film ${T.toFixed(3)}`);
            out.voices.push([T, score.band ? score.band.voices.filter((v) => v.from <= ctx.currentTime && v.until > ctx.currentTime).length : 0]);
          }
          if (go === false) return;
        }
      };
      const at = (t, dt) => {
        T = t;
        if (t < 0) {
          tally.t = 0;
          score.before(t + 4, t);
          score.update(0, tally, dt);
        } else {
          const P = ROAD.back(t);
          tally.t = t;
          tally.update(P, dt);
          score.update(P, tally, dt);
        }
      };
      for (const leg of LEGS.split(",").map((s) => s.trim())) {
        const m = /^(=?)(-?[\d.]+)>(-?[\d.]+)(?:\*([\d.]+))?$/.exec(leg);
        const w = /^(off|hush|stand) ([\d.]+)$/.exec(leg);
        if (m) {
          const [a, z, by] = [+m[2], +m[3], +(m[4] ?? 1)];
          let t = a;
          await run((dt) => {
            at(t, dt);
            if (t === z) return false;
            t = a < z ? Math.min(z, t + dt * by) : Math.max(z, t - dt * by);
          });
        } else if (w) {
          const t = T;
          let left = +w[2];
          if (w[1] === "off") score.setOn(false);
          if (w[1] === "hush") score.hush(true);
          await run((dt) => {
            if (w[1] !== "hush") at(t, dt);
            left -= dt;
            return left > 0;
          });
          out.state.push([leg, ctx.state, +ctx.currentTime.toFixed(2)]);
          if (w[1] === "off") score.setOn(true);
          if (w[1] === "hush") score.hush(false);
        }
      }
      out.state.push(["at the end", ctx.state, +ctx.currentTime.toFixed(2), score.band?.voices.length ?? 0]);
      const st = ctx.playbackStats;
      out.stats = st ? { events: st.underrunEvents, short: st.underrunDuration, all: st.totalDuration } : null;
      out.base = [ctx.baseLatency, ctx.outputLatency, ctx.sampleRate];
      if (REC) {
        await wait(300);
        const join = (list) => {
          const d = new Float32Array(list.length * 128);
          list.forEach((b, i) => d.set(b, i * 128));
          // (From the moment on that the notes are counted from.)
          return d.slice(Math.max(0, Math.round(begun * ctx.sampleRate) - out.first));
        };
        window.sound = out.rec.map(join);
        out.length = window.sound[0].length;
        delete out.rec;
      }
      return { ...out, notes, drops, times, real: (performance.now() - began) / 1000 };
    },
    LEGS,
    REC,
    countsOf()
  );
  trace = JSON.parse(Buffer.from(await page.tracing.stop()).toString("utf8")).traceEvents;
  if (REC) {
    wav(arg("--wav"), await fetched(page, told.length), told.base[2]);
    fs.writeFileSync(arg("--notes", arg("--wav").replace(/\.wav$/, ".json")), JSON.stringify({ how: "live", dt: told.real / told.times.length, times: told.times, notes: told.notes, drops: told.drops, lines: [], rests: [] }));
  }
} finally {
  await close();
}

const most = (l) => l.reduce((a, b) => Math.max(a, b), 0);
const mean = (l) => l.reduce((a, b) => a + b, 0) / Math.max(1, l.length);
const pc = (v) => `${(100 * v).toFixed(1).padStart(5)}%`;
console.log(`${told.real.toFixed(0)} s in real time${SLOW > 1 ? `, on a page ${SLOW} times slower` : ""}; the loudspeaker runs at ${told.base[2]} Hz, ${(told.base[0] * 1000).toFixed(0)} + ${(told.base[1] * 1000).toFixed(0)} ms behind`);
console.log(`its making: ${told.steps.length} steps, ${told.steps.reduce((a, [ms]) => a + ms, 0).toFixed(0)} ms in all, the longest ${most(told.steps.map(([ms]) => ms)).toFixed(0)} ms`);
console.log(`  its longest steps: ${[...told.each].sort((a, b) => b[0] - a[0]).slice(0, 7).map(([ms, i, T]) => `${ms.toFixed(1)} ms (number ${i} of ${told.each.length}, ${T < -5 ? "behind the door" : `at ${T.toFixed(1)}`})`).join(", ")}`);
console.log(`the recordings (which, asked for, there; the film was at): ${told.packs?.map(([k, a, z, T]) => `${k}: ${a} to ${z} s (${T})`).join(", ")}`);
/* ---- the sound's own thread: each of its little buffers, how long it took, and how long it lasts ---- */
const marks = trace.filter((e) => e.cat === "blink.user_timing" && /^film /.test(e.name)).map((e) => [e.ts, +e.name.slice(5)]).sort((a, b) => a[0] - b[0]);
const quanta = trace.filter((e) => e.name === "RealtimeAudioDestinationHandler::Render").map((e) => e.ts).sort((a, b) => a - b);
const filmAt = (ts) => {
  let [a, z] = [0, marks.length];
  while (a < z) marks[(a + z) >> 1][0] > ts ? (z = (a + z) >> 1) : (a = ((a + z) >> 1) + 1);
  return a ? marks[a - 1][1] : -9;
};
let q = 0;
const loads = trace
  .filter((e) => e.name === "AudioDestination::Render" && e.dur)
  .sort((a, b) => a.ts - b.ts)
  .map((e) => {
    let n = 0;
    while (q < quanta.length && quanta[q] < e.ts) q++;
    while (q < quanta.length && quanta[q] <= e.ts + e.dur) q++, n++;
    const lasts = (Math.max(1, n) * 128 * 1e6) / told.base[2];
    return [filmAt(e.ts), e.dur / lasts];
  });
const SCENES = [["the way in", -4, 0], ["one business", 0, 14], ["the slow page", 14, 29], ["the in-tray", 29, 44], ["the presses", 44, 58], ["the ramp", 58, 68], ["the wheel", 68, 84.6], ["the turn", 84.6, 90.8], ["day breaks", 90.8, 94], ["and empties", 94, 98], ["the page opens", 98, 108], ["a reply", 108, 118], ["entered once", 118, 131], ["the year", 131, 143], ["six o'clock", 143, 160.1]];
console.log("                    the sound's thread: average, 99 of 100 under, worst   voices   the score in a frame (ms)   frames");
for (const [name, a, z] of SCENES) {
  const l = loads.filter(([T]) => T >= a && T < z);
  const all = l.map((x) => x[1]).sort((p, q) => p - q);
  const part = (d, x) => d[Math.floor(x * (d.length - 1))] ?? 0;
  const f = told.frames.filter(([T]) => T >= a && T < z);
  if (!f.length) continue;
  const ms = f.map((q) => q[1]).sort((p, q) => p - q);
  console.log(`  ${name.padEnd(16)} ${pc(mean(all))} ${pc(part(all, 0.99))} ${pc(part(all, 1))}   ${String(most(told.voices.filter(([T]) => T >= a && T < z).map((x) => x[1]))).padStart(2)}   ${mean(ms).toFixed(2)}, 99 of 100 under ${ms[Math.floor(0.99 * (ms.length - 1))].toFixed(1)}, at worst ${most(ms).toFixed(1)}   ${f.filter((q) => q[2] > 25).length} of ${f.length} over 25 ms`);
}
if (FINE) {
  const by = new Map();
  for (const e of trace) {
    if (!e.dur || !/Handler::Process$/.test(e.name)) continue;
    const T = filmAt(e.ts);
    const scene = SCENES.find(([, a, z]) => T >= a && T < z)?.[0];
    if (!scene) continue;
    const m = by.get(scene) ?? by.set(scene, new Map()).get(scene);
    const v = m.get(e.name) ?? m.set(e.name, [0, 0]).get(e.name);
    v[0]++;
    v[1] += e.tdur ?? e.dur;
  }
  for (const [scene, m] of by) {
    const n = quanta.filter((ts) => SCENES.find(([s]) => s === scene).slice(1).reduce((a, x, i) => (i ? a && filmAt(ts) < x : filmAt(ts) >= x), true)).length;
    console.log(`  ${scene}: ${[...m].sort((a, b) => b[1][1] - a[1][1]).slice(0, 7).map(([k, [c, us]]) => `${k.replace("Handler::Process", "")} ${(c / n).toFixed(0)} x ${(us / c).toFixed(1)} us = ${pc((us / n) / ((128 * 1e6) / told.base[2])).trim()}`).join(", ")}`);
  }
}
console.log(`the score's longest frames: ${[...told.frames].sort((a, b) => b[1] - a[1]).slice(0, 8).map(([T, ms]) => `${ms.toFixed(0)} ms at ${T.toFixed(1)}`).join(", ")}`);
if (told.stats) console.log(`the loudspeaker went without ${told.stats.events} times, ${(told.stats.short * 1000).toFixed(0)} ms in all of ${told.stats.all.toFixed(0)} s`);
console.log(`${told.notes.length} notes and things; asked for too late: ${told.late.length}${told.late.length ? ` (${told.late.slice(0, 12).map(([T, w, by]) => `${w} at ${T} by ${(by * 1000).toFixed(0)} ms`).join(", ")})` : ""}`);
for (const s of told.state) console.log(`  ${s[0]}: ${s[1]}, its clock at ${s[2]} s${s[3] !== undefined ? `, ${s[3]} voices` : ""}`);
if (errs.length) console.log(`errors: ${errs.slice(0, 5).join(" | ")}`);
