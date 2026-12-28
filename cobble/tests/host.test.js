// The preview's host: videos in pieces, the way Safari asks for them.
import assert from "node:assert/strict";
import { test } from "node:test";
import worker from "../host/worker.js";

const bytes = Uint8Array.from({ length: 1000 }, (_, i) => i % 251);
const env = { ASSETS: { fetch: async (r) => {
  assert.equal(r.headers.get("range"), null, "the hosting is asked for the whole file");
  return new URL(r.url).pathname === "/video/reel.mp4" ? new Response(r.method === "HEAD" ? null : bytes, { headers: { "content-type": "video/mp4", "content-length": "1000", etag: '"abc"' } }) : new Response("gone", { status: 404 });
} } };
const ask = (headers = {}, method = "GET", path = "/video/reel.mp4") => worker.fetch(new Request(`https://x.test${path}`, { method, headers }), env);
const body = async (r) => [...new Uint8Array(await r.arrayBuffer())];

for (const [range, a, b] of [["bytes=0-1", 0, 1], ["bytes=0-", 0, 999], ["bytes=990-", 990, 999], ["bytes=500-5000", 500, 999], ["bytes=-10", 990, 999], ["bytes=-5000", 0, 999]]) {
  test(`${range} gets bytes ${a} to ${b}`, async () => {
    const r = await ask({ range });
    assert.equal(r.status, 206);
    assert.equal(r.headers.get("content-range"), `bytes ${a}-${b}/1000`);
    assert.equal(r.headers.get("content-length"), String(b - a + 1));
    assert.equal(r.headers.get("content-type"), "video/mp4");
    assert.deepEqual(await body(r), [...bytes.slice(a, b + 1)]);
  });
}

test("no range, one it can’t read, or a file that has changed since: the whole file, and that it does pieces", async () => {
  for (const headers of [{}, { range: "bytes=0-1,5-6" }, { range: "bytes=-" }, { range: "bytes=0-1", "if-range": '"old"' }]) {
    const r = await ask(headers);
    assert.equal(r.status, 200);
    assert.equal(r.headers.get("accept-ranges"), "bytes");
    assert.equal((await body(r)).length, 1000);
  }
  assert.equal((await ask({ range: "bytes=0-1", "if-range": '"abc"' })).status, 206);
});

test("past the end is refused, and a missing file is missing", async () => {
  for (const range of ["bytes=1000-", "bytes=5-2", "bytes=-0"]) {
    const r = await ask({ range });
    assert.equal(r.status, 416);
    assert.equal(r.headers.get("content-range"), "bytes */1000");
  }
  assert.equal((await ask({ range: "bytes=0-1" }, "GET", "/video/none.mp4")).status, 404);
  assert.equal((await ask({ range: "bytes=0-1" }, "HEAD")).status, 200);
});
