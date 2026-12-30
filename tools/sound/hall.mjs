// The hall's echo, done by our own code on the sound's thread (public/story/sound/hall.js) and by the browser's own node
// (ConvolverNode), with the same clicks, tone and noise played into both: how far are they apart, and what do they cost?
//   node tools/sound/hall.mjs        (exit code 1 if they differ by more than a five thousandth, -74 dB)
import { open } from "./page.mjs";

const { page, close, errs } = await open();
let bad = 0;
try {
  for (const [which, rate] of [["night", 48000], ["day", 48000], ["night", 44100], ["day", 96000]]) {
    const r = await page.evaluate(
      async (which, rate) => {
        const { hall } = await import("/m/components/story/film/room.js");
        const made = hall(which, rate);
        let s = made.next();
        while (!s.done) s = made.next();
        const d = s.value;
        let first = 0;
        while (!d[0][first] && !d[1][first]) first++;
        const block = Math.pow(2, Math.floor(Math.log2(0.06 * rate - 256)));
        const n = rate * 7;
        const play = async (own) => {
          const c = new OfflineAudioContext(2, n, rate);
          const b = c.createBuffer(1, n, rate);
          const x = b.getChannelData(0);
          let seed = 5;
          const rnd = () => (seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 2147483648 - 1;
          x[Math.round(0.8 * rate)] = 1;
          for (let i = Math.round(1.1 * rate); i < 1.6 * rate; i++) x[i] = 0.3 * Math.sin((2 * Math.PI * 440 * i) / rate);
          for (let i = 2 * rate; i < 2.2 * rate; i++) x[i] = 0.3 * rnd();
          x[Math.round(2.9 * rate)] = -1;
          const from = c.createBufferSource();
          from.buffer = b;
          from.start();
          if (own) {
            await c.audioWorklet.addModule("/story/sound/hall.js");
            from.connect(new AudioWorkletNode(c, "hall", { outputChannelCount: [2], channelCount: 1, channelCountMode: "explicit", processorOptions: { echo: d, block } })).connect(c.destination);
          } else {
            const v = c.createConvolver();
            v.normalize = false;
            const e = c.createBuffer(2, d[0].length, rate);
            d.forEach((y, k) => e.getChannelData(k).set(y));
            v.buffer = e;
            from.connect(v).connect(c.destination);
          }
          const t0 = performance.now();
          const o = await c.startRendering();
          return [o.getChannelData(0), o.getChannelData(1), performance.now() - t0];
        };
        const [a, b] = [await play(false), await play(true)];
        let [off, all] = [0, 0];
        for (const e of [0, 1])
          for (let i = 0; i < n; i++) {
            off += (a[e][i] - b[e][i]) ** 2;
            all += a[e][i] ** 2;
          }
        return { first, block, off: 10 * Math.log10(off / all), ms: [a[2], b[2]] };
      },
      which,
      rate
    );
    const ok = r.off < -74 && r.first >= r.block + 256;
    if (!ok) bad++;
    console.log(`${ok ? "PASS" : "FAIL"} ${which} at ${rate} Hz: ${r.off.toFixed(0)} dB apart; blocks of ${r.block}, the first echo after ${r.first} samples; 7 s take the browser's node ${r.ms[0].toFixed(0)} ms, ours ${r.ms[1].toFixed(0)} ms`);
  }
} finally {
  await close();
}
if (errs.length) console.log(errs[0]);
process.exit(bad || errs.length ? 1 : 0);
