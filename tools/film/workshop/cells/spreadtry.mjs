import fs from "node:fs";
import { load } from "../site.mjs";
const { spread } = await load("components/story/film/spread.ts");
for (const n of ["hevc", "h264"]) {
  const a = new Uint8Array(fs.readFileSync(`cells/siting/${n}.rgba`));
  const W = 1920;
  for (const [y, h] of [[12, 52], [4, 68]]) {
    const s = a.slice(y * W * 4, (y + h) * W * 4);
    console.log(n, y, h, JSON.stringify(spread(s, W, h)), JSON.stringify(globalThis.__off));
  }
}
