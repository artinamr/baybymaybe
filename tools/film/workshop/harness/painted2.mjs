// reads shots/painted.json: round each hold-up, the raster tasks and the paints only
import fs from "node:fs";
const T = JSON.parse(fs.readFileSync("C:/Nerodyn/story-film/player/shots/painted.json", "utf8")).traceEvents.sort((x, y) => x.ts - y.ts);
const marks = T.filter((e) => /^P[\d.]+$/.test(e.name));
const where = (ts) => marks.reduce((m, e) => (Math.abs(e.ts - ts) < Math.abs(m.ts - ts) ? e : m)).name;
const t0 = marks[0].ts;
const ms = (ts) => ((ts - t0) / 1000).toFixed(0).padStart(6);
const held = T.filter((e) => e.name === "RasterDecoderImpl::DoEndRasterCHROMIUM::Flush" && e.dur > 12000);
for (const h of held) {
  console.log(`\n${ms(h.ts)} ${where(h.ts)} HELD UP ${(h.dur / 1000).toFixed(0)} ms`);
  for (const e of T) {
    if (e.ts > h.ts + 5000 || e.ts < h.ts - 300000) continue;
    if (e.name === "Paint" && e.args?.data) console.log(`   ${ms(e.ts)} paint ${e.args.data.nodeName ?? ""} ${JSON.stringify(e.args.data.clip)}`);
    if (e.name === "RasterTask") console.log(`   ${ms(e.ts)} raster layer ${e.args?.tileData?.layerId} ${(e.dur / 1000).toFixed(1)} ms frame ${e.args?.tileData?.sourceFrameNumber}`);
    if (e.name === "RasterDecoderImpl::DoBeginRasterCHROMIUM" || e.name === "RasterDecoderImpl::DoEndRasterCHROMIUM") console.log(`   ${ms(e.ts)} ${e.name.slice(19)} ${(e.dur / 1000).toFixed(1)} ms`);
  }
}
const names = {};
for (const e of T) names[e.name] = (names[e.name] ?? 0) + 1;
console.log(Object.entries(names).filter(([k]) => /raster|tile|layer|text|glyph|pipeline|shader|graphite|dawn/i.test(k)).map(([k, v]) => k + ":" + v).join("  "));
