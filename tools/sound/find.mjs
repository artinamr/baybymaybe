// Looks for recordings of things in Openverse's audio search: public domain (CC0) only.
// usage: node tools/sound/find.mjs <folder for the answers> "<words>" [...]
//   What it finds is kept there, so nothing is asked for twice. (Without an account Openverse answers a few questions a
//   minute.) It only finds: the licence is read again on each recording's own page before it is used (licence.mjs).
import fs from "node:fs";
import path from "node:path";

const [dir, ...asked] = process.argv.slice(2);
if (!dir || !asked.length) {
  console.error('usage: node tools/sound/find.mjs <folder> "<words>" [...]');
  process.exit(2);
}
fs.mkdirSync(dir, { recursive: true });
for (const q of asked) {
  const file = path.join(dir, `${q.replace(/[^a-z0-9]+/gi, "-")}.json`);
  let d;
  if (fs.existsSync(file)) d = JSON.parse(fs.readFileSync(file, "utf8"));
  else {
    const url = `https://api.openverse.org/v1/audio/?${new URLSearchParams({ q, license: "cc0", page_size: "20" })}`;
    const r = await fetch(url, { headers: { "user-agent": "curl/8" } });
    if (!r.ok) {
      console.log(`## ${q}: ${r.status} ${(await r.text()).slice(0, 200)}`);
      if (r.status === 429) break;
      continue;
    }
    d = await r.json();
    fs.writeFileSync(file, JSON.stringify(d));
    await new Promise((done) => setTimeout(done, 3500));
  }
  console.log(`\n## ${q} (${d.result_count})`);
  for (const a of d.results)
    console.log(
      [String(Math.round(a.duration / 100) / 10).padStart(6), a.license, a.source, a.foreign_identifier, `"${(a.title || "").slice(0, 60)}"`, `by ${a.creator}`, (a.tags || []).map((t) => t.name).slice(0, 9).join(",")].join("  ")
    );
}
