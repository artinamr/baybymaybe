// what happens after a jump, frame by frame
import { open, sleep } from "./chrome.mjs";
const q = process.argv[2] || "";
const P = Number(process.argv[3] || 12.54);
const { b, p } = await open();
await p.goto(`http://127.0.0.1:3141/?at=1.7${q ? "&" + q : ""}`);
await p.waitForFunction("window.READY || window.FAILED", { timeout: 60000 });
await sleep(Number(process.argv[4] || 3000));
const r = await p.evaluate(async (P) => {
  const S = window.__story;
  const out = [];
  const t0 = performance.now();
  S.jump(P);
  let last = t0;
  await new Promise((ok) => {
    const f = () => {
      const s = S.state();
      const n = performance.now();
      out.push([Math.round(n - t0), Math.round(n - last), s.kind, s.shown.toFixed(1), s.wanted.toFixed(1), s.decoded, s.pending, s.ready, s.out, s.skipped, s.buffered.toFixed(1), s.wait.toFixed(2), (s.memory.film / 1e6).toFixed(0)]);
      last = n;
      if (n - t0 < 1500) requestAnimationFrame(f);
      else ok();
    };
    requestAnimationFrame(f);
  });
  return [out, S.state()];
}, P);
console.log("ms gap kind shown wanted decoded pending ready out skipped buffered wait mem");
for (const x of r[0].filter((x, i, a) => i < 40 || i % 10 === 0)) console.log(x.join(" "));
console.log(JSON.stringify(r[1]));
await b.close();
