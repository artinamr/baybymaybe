(() => {
  const q = new URLSearchParams(location.search), tag = q.get("tag") || "?";
  const send = (k, v) => { try { fetch("/log", { method: "POST", body: JSON.stringify({ tag, k, v, ms: Math.round(performance.now()) }) }).catch(() => {}); } catch {} };
  const nap = (ms) => new Promise((r) => setTimeout(r, ms));
  addEventListener("error", (e) => send("ERROR", e.message + " " + (e.filename || "") + ":" + e.lineno + " " + ((e.error && e.error.stack) || "").slice(0, 700)));
  addEventListener("unhandledrejection", (e) => send("REJECTED", String((e.reason && (e.reason.stack || e.reason)) || e).slice(0, 900)));
  for (const n of ["error", "warn"]) { const o = console[n]; console[n] = (...a) => { send("console." + n, a.map(String).join(" ").slice(0, 700)); o.apply(console, a); }; }
  const about = async () => {
    const r = { ua: navigator.userAgent, w: innerWidth, h: innerHeight, dpr: devicePixelRatio, cores: navigator.hardwareConcurrency, VideoDecoder: typeof VideoDecoder };
    const gl = document.createElement("canvas").getContext("webgl2");
    if (gl) {
      const d = gl.getExtension("WEBGL_debug_renderer_info");
      r.gl = gl.getParameter(d ? d.UNMASKED_RENDERER_WEBGL : gl.RENDERER);
      r.ext = ["EXT_color_buffer_float", "EXT_color_buffer_half_float", "OES_texture_float_linear", "EXT_texture_norm16"].filter((x) => gl.getExtension(x));
      r.tex = gl.getParameter(gl.MAX_TEXTURE_SIZE);
    } else r.gl = "NO WEBGL2";
    if (typeof VideoDecoder !== "undefined")
      for (const c of ["av01.0.09M.10", "hvc1.2.4.L123.B0", "avc1.64002a", "avc1.640028"]) {
        const s = [];
        for (const hardwareAcceleration of ["no-preference", "prefer-hardware"]) try { s.push((await VideoDecoder.isConfigSupported({ codec: c, codedWidth: 1920, codedHeight: 1152, hardwareAcceleration })).supported); } catch (e) { s.push(String(e).slice(0, 60)); }
        try { const i = await navigator.mediaCapabilities.decodingInfo({ type: "file", video: { contentType: `video/mp4; codecs="${c}"`, width: 1920, height: 1152, bitrate: 6e6, framerate: 60 } }); s.push(`smooth ${i.smooth} power ${i.powerEfficient}`); } catch (e) { s.push(String(e).slice(0, 60)); }
        r[c] = s.join(", ");
      }
    send("browser", r);
  };
  const brief = () => {
    const s = window.__story && window.__story.state(); if (!s) return null;
    const { P, t, shown, kind, codec, hard, ready, decoded, fps, out, skipped, errors, canvas, seen, tall, wait, sound, playing, cost } = s;
    return { P, t, shown, kind, codec, hard, ready, decoded, fps: Math.round(fps), out, skipped, errors, canvas, seen, tall, wait, sound, playing, cost, still: s.still, lamp: s.lamp, door: s.door };
  };
  const main = async () => {
    void about();
    const t0 = performance.now(); let up = 0;
    while (performance.now() - t0 < 25000) { if (window.__story) { up = performance.now(); break; } await nap(100); }
    send("ready", { ms: Math.round(up), phase: document.documentElement.getAttribute("data-st"), failed: !up });
    if (q.get("go")) {
      await nap(1500); send("door", brief());
      const b = [...document.querySelectorAll(".st-door .st-btn")]; send("buttons", b.map((x) => x.textContent.trim()));
      if (b.length) b[b.length - 1].click();
      await nap(9000); send("in", brief());
      // a finger's pace: 0.45 of a screen a second, down through the night
      const y0 = scrollY, a = performance.now(); let last = a; const gaps = [], miss = [];
      await new Promise((done) => {
        const step = (now) => {
          gaps.push(now - last); last = now;
          const s = window.__story.state(); if (Math.abs(s.shown - s.wanted) > 1.01) miss.push(+(s.wanted - s.shown).toFixed(1));
          scrollTo(0, y0 + ((now - a) / 1000) * 0.45 * innerHeight);
          if (now - a < 16000) requestAnimationFrame(step); else done();
        };
        requestAnimationFrame(step);
      });
      gaps.sort((x, y) => x - y); const at = (k) => +gaps[Math.min(gaps.length - 1, Math.floor(gaps.length * k))].toFixed(1);
      send("SCROLL", { pictures: gaps.length, median: at(0.5), p95: at(0.95), p99: at(0.99), most: at(1), over50: gaps.filter((g) => g > 50).length, notThere: miss.length, worst: miss.length ? miss.reduce((m, x) => (Math.abs(x) > Math.abs(m) ? x : m), 0) : 0, now: brief() });
    }
    for (let i = 0; i < 12; i++) { send("state", brief()); await nap(1500); }
  };
  addEventListener("load", () => void main().catch((e) => send("PROBE", String(e.stack || e))));
})();
