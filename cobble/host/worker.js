// Stands in front of the videos on Cloudflare. Its file hosting always answers with the whole
// file, and Safari won't play a video unless it can ask for it in pieces.
export default {
  async fetch(request, env) {
    const headers = new Headers(request.headers);
    headers.delete("range");
    const file = await env.ASSETS.fetch(new Request(request, { headers }));
    return request.method === "GET" || request.method === "HEAD" ? piece(request, file) : file;
  },
};

/** The part of the file that was asked for, or all of it when no part was. */
export async function piece(request, file) {
  if (file.status !== 200) return file;
  const headers = new Headers(file.headers);
  headers.set("accept-ranges", "bytes");
  headers.set("cache-control", "public, max-age=31536000, immutable");      // its address changes when it does
  headers.set("x-robots-tag", "noindex");
  const [, from, to] = /^bytes=(\d*)-(\d*)$/.exec(request.headers.get("range") ?? "") ?? [];
  const same = request.headers.get("if-range");
  if (request.method === "HEAD" || !(from || to) || (same && same !== headers.get("etag"))) return new Response(file.body, { headers });

  const body = await file.arrayBuffer(), size = body.byteLength;
  const a = from ? Number(from) : Math.max(0, size - Number(to)), b = from && to ? Math.min(Number(to), size - 1) : size - 1;
  if (a > b) {
    headers.delete("content-length");
    headers.set("content-range", `bytes */${size}`);
    return new Response(null, { status: 416, headers });
  }
  headers.set("content-range", `bytes ${a}-${b}/${size}`);
  headers.set("content-length", String(b - a + 1));
  return new Response(body.slice(a, b + 1), { status: 206, headers });
}
