// The page's own camera (camera.ts): how far it says a thing goes from one picture to the next, against the studio's camera.
import { readFileSync } from "node:fs";
import { load } from "../../wt/story/tools/qa/film-page.mjs";
const { Camera, noStep } = await load("components/story/film/camera.ts");
const truth = JSON.parse(readFileSync(new URL("cam-truth.json", import.meta.url)));
for (const name of ["keys"]) {
  const buf = readFileSync(new URL(`cam-${name}.bin`, import.meta.url));
  const cam = await Camera.load({ camera: { file: "x", keys: buf.length / 36, up: "z" } }, { whole: async () => new Blob([buf]) }, new AbortController().signal);
  const S = noStep();
  const worst = { blows: [0, 0], else: [0, 0] };
  let sum = 0, n = 0;
  for (let k = -240; k < 9600; k++) {
    const t = k / 60;
    const a = truth[k], b = truth[k + 1];
    cam.step(t, (k + 1) / 60, S);
    const kind = [46.75, 50.25, 53.75, 55.25].some((x) => t > x - 0.05 && t < x + 0.75) ? "blows" : "else";
    for (const [u, v, z] of [[0.5, 0.5, 40], [0.1, 0.1, 5], [0.9, 0.85, 1.5], [0.3, 0.6, 1.5]]) {
      // The studio: a point seen at u, v, so far away, and where the next camera sees it.
      const X = (2 * u - 1) * a[12] * z, Y = ((1 - 2 * v) * a[12] * 9 * z) / 16;
      const p = [0, 1, 2].map((i) => a[i] + X * a[3 + i] + Y * a[6 + i] + z * a[9 + i] - b[i]);
      const dot = (o) => p[0] * b[o] + p[1] * b[o + 1] + p[2] * b[o + 2];
      const [x1, y1, z1] = [dot(3), dot(6), dot(9)];
      const want = [0.5 + (0.5 * x1) / z1 / b[12], 0.5 - (0.5 * y1) / z1 / ((b[12] * 9) / 16)];
      // The page.
      const q = [(2 * u - 1) * S.fx * z, ((1 - 2 * v) * S.fx * 9 * z) / 16, z, 1];
      const row = (i) => S.m[i * 4] * q[0] + S.m[i * 4 + 1] * q[1] + S.m[i * 4 + 2] * q[2] + S.m[i * 4 + 3];
      const has = [0.5 + (0.5 * row(0)) / row(2) / S.tx, 0.5 - (0.5 * row(1)) / row(2) / ((S.tx * 9) / 16)];
      const off = Math.hypot((has[0] - want[0]) * 1920, (has[1] - want[1]) * 1080);
      sum += off, n++;
      if (off > worst[kind][0]) worst[kind] = [off, t];
    }
  }
  console.log(`${name}: from one picture to the next at most ${worst.blows[0].toFixed(3)} points off in the blows (at ${worst.blows[1].toFixed(2)} s), ${worst.else[0].toFixed(3)} elsewhere (at ${worst.else[1].toFixed(2)} s), ${(sum / n).toFixed(4)} on average`);
}
