// Reads the licence of recordings of things on their own pages, keeps a record of each, and fetches the ones that are free
// of all rights (CC0), nothing else.
// usage: node tools/sound/licence.mjs <folder> <list.txt>
//   A line: `<name> freesound <author>/<number>` or `<name> inaturalist <observation>/<sound>`; `#` begins a remark.
//   Into the folder: <name>.<mp3|wav|m4a>, and record.json (page, title, author, licence as the page has it, the day).
import fs from "node:fs";
import path from "node:path";

const [dir, list] = process.argv.slice(2);
if (!dir || !list) {
  console.error("usage: node tools/sound/licence.mjs <folder> <list.txt>");
  process.exit(2);
}
fs.mkdirSync(dir, { recursive: true });
const book = path.join(dir, "record.json");
const record = fs.existsSync(book) ? JSON.parse(fs.readFileSync(book, "utf8")) : {};
const ask = (url) => fetch(url, { headers: { "user-agent": "curl/8" } });
const text = (s) => (s ?? "").replace(/<[^>]+>/g, " ").replace(/&amp;/g, "&").replace(/&#x27;|&#39;/g, "'").replace(/&quot;/g, '"').replace(/\s+/g, " ").trim();
const wait = (ms) => new Promise((done) => setTimeout(done, ms));
const today = new Date().toISOString().slice(0, 10);

const from = {
  async freesound(id) {
    const [who, n] = id.split("/");
    const page = `https://freesound.org/people/${encodeURIComponent(who)}/sounds/${n}/`;
    const r = await ask(page);
    if (!r.ok) throw new Error(`${r.status} ${page}`);
    const h = await r.text();
    // (The licence of the recording itself is linked beside it; the page has no other licence's address in it.)
    const zero = /creativecommons\.org\/publicdomain\/zero\/1\.0/.test(h);
    const others = [...new Set([...h.matchAll(/creativecommons\.org\/licenses\/[a-z-]+\/[\d.]+/g)].map((m) => m[0]))];
    const mp3 = h.match(/https:\/\/cdn\.freesound\.org\/previews\/[\d/_]+-hq\.mp3/)?.[0];
    return {
      page,
      title: text(h.match(/<title>([\s\S]*?)<\/title>/)?.[1]).replace(/^Freesound - /, "").replace(/ by [^ ]*$/, ""),
      author: decodeURIComponent(who),
      licence: zero && !others.length ? "CC0 1.0" : others[0] ?? "not found",
      says: text(h.match(/id="soundDescriptionSection"[^>]*>([\s\S]*?)<\/div>/)?.[1] ?? h.match(/<meta name="description" content="([^"]*)"/)?.[1]).slice(0, 400),
      url: mp3,
    };
  },
  async inaturalist(id) {
    const [obs, sound] = id.split("/");
    const r = await ask(`https://api.inaturalist.org/v1/observations/${obs}`);
    if (!r.ok) throw new Error(`${r.status} observation ${obs}`);
    const o = (await r.json()).results[0];
    const s = o.sounds.find((x) => String(x.id) === sound);
    return {
      page: `https://www.inaturalist.org/observations/${obs}`,
      title: `${o.species_guess ?? o.taxon?.name} (${o.taxon?.name}), ${o.observed_on}`,
      author: o.user.name || o.user.login,
      licence: s?.license_code === "cc0" ? "CC0 1.0" : s?.license_code ?? "not found",
      says: text(o.description).slice(0, 300),
      url: s?.file_url.replace(/\?.*/, ""),
    };
  },
};

for (const line of fs.readFileSync(list, "utf8").split(/\r?\n/)) {
  const m = line.trim().match(/^([^\s#]\S*)\s+(freesound|inaturalist)\s+(.+?)(?:\s+#.*)?$/);
  if (!m) continue;
  const [, name, where, id] = m;
  if (record[name]?.file && fs.existsSync(path.join(dir, record[name].file))) continue;
  try {
    const a = await from[where](id.trim());
    const free = a.licence === "CC0 1.0" && a.url;
    record[name] = { ...a, checked: today, file: free ? `${name}${path.extname(a.url)}` : undefined };
    if (free) {
      const r = await ask(a.url);
      if (!r.ok) throw new Error(`${r.status} ${a.url}`);
      fs.writeFileSync(path.join(dir, record[name].file), Buffer.from(await r.arrayBuffer()));
    }
    console.log(`${free ? "CC0 " : "NO  "} ${name.padEnd(18)} ${a.licence}  "${a.title}" by ${a.author}  ${a.says.slice(0, 160)}`);
  } catch (e) {
    console.log(`FAIL ${name}: ${e.message}`);
  }
  fs.writeFileSync(book, JSON.stringify(record, null, 1));
  await wait(2000);
}
