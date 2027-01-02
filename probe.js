(() => {
  const q = new URLSearchParams(location.search), tag = q.get("tag") || "?";
  const send = (k, v) => { try { return fetch("/log", { method: "POST", body: JSON.stringify({ tag, k, v, ms: Math.round(performance.now()) }) }).catch(() => {}); } catch {} };
  const nap = (ms) => new Promise((r) => setTimeout(r, ms));
  const turn = () => new Promise((r) => requestAnimationFrame(r));
  send("here", document.readyState);
  addEventListener("error", (e) => send("ERROR", e.message + " " + (e.filename || "") + ":" + e.lineno + " " + ((e.error && e.error.stack) || "").slice(0, 700)));
  addEventListener("unhandledrejection", (e) => send("REJECTED", String((e.reason && (e.reason.stack || e.reason)) || e).slice(0, 900)));
  for (const n of ["error", "warn"]) { const o = console[n]; console[n] = (...a) => { send("console." + n, a.map(String).join(" ").slice(0, 700)); o.apply(console, a); }; }
  // One ingredient of the page taken away: ?kill=canvas,will,mask,back,anim
  const K = { canvas: "#st-stage canvas{display:none!important}", stage: "#st-stage{display:none!important}", will: "*,*::before,*::after{will-change:auto!important}", mask: "*,*::before,*::after{mask-image:none!important;-webkit-mask-image:none!important}", back: "*,*::before,*::after{backdrop-filter:none!important;-webkit-backdrop-filter:none!important}", anim: "*,*::before,*::after{animation:none!important;transition:none!important}", theme: "" };
  const kill = (q.get("kill") || "").split(",").filter(Boolean);
  if (kill.length) addEventListener("DOMContentLoaded", () => { const e = document.createElement("style"); e.textContent = kill.map((k) => K[k] || "").join("\n"); document.head.append(e); if (kill.includes("theme")) document.querySelector("meta[name=theme-color]")?.remove(); });
  document.addEventListener("visibilitychange", () => send("seen", document.visibilityState));
  addEventListener("pagehide", (e) => send("pagehide", e.persisted)); addEventListener("pageshow", (e) => send("pageshow", e.persisted));
  if (navigator.wakeLock) { const o = navigator.wakeLock.request.bind(navigator.wakeLock); navigator.wakeLock.request = (...a) => o(...a).then((l) => { send("awake", "yes"); l.addEventListener("release", () => send("awake", "let go")); return l; }, (e) => { send("awake", "no: " + e); throw e; }); } else send("awake", "this browser has none");
  const about = async () => {
    const r = { ua: navigator.userAgent, w: innerWidth, h: innerHeight, dpr: devicePixelRatio, cores: navigator.hardwareConcurrency, VideoDecoder: typeof VideoDecoder, worklet: typeof AudioWorkletNode };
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
  const S = () => window.__story && window.__story.state();
  const brief = () => { const s = S(); if (!s) return null; const { P, t, wanted, shown, kind, codec, hard, ready, decoded, fps, out, skipped, errors, canvas, seen, tall, wait, sound, playing, cost } = s; return { P, t, wanted, shown, kind, codec, hard, ready, decoded, fps: Math.round(fps), out, skipped, errors, canvas, seen, tall, wait, sound, playing, cost, still: s.still, lamp: s.lamp, door: s.door }; };
  // What stands on the screen, as colours of small patches at the same places of the picture whatever the window is.
  const grid = () => {
    const s = S(), p = window.__story.player, [W, H] = s.canvas, side = Math.max(3, Math.round((0.012 * H) / (s.seen[3] - s.seen[2]))), G = [];
    for (let j = 0; j < 13; j++) for (let i = 0; i < 25; i++) {
      const u = 0.02 + (0.96 * i) / 24, v = 0.03 + (0.94 * j) / 12, [x, y] = p.place(u, v), a = Math.round(x - side / 2), b = Math.round(y - side / 2);
      if (a < 0 || b < 0 || a + side > W || b + side > H) { G.push(null); continue; }
      const px = p.read(a, b, side, side); let r = 0, g = 0, bl = 0; for (let k = 0; k < px.length; k += 4) { r += px[k]; g += px[k + 1]; bl += px[k + 2]; } const n = px.length / 4;
      G.push([r / n, g / n, bl / n].map((x) => +x.toFixed(1)));
    }
    return G;
  };
  const settle = async (most) => { const a = performance.now(); let calm = 0; while (performance.now() - a < most) { const s = S(); calm = s && s.kind === "film" && Math.abs(s.wanted - s.shown) < 0.02 ? calm + 1 : 0; if (calm > 20) break; await turn(); } return Math.round(performance.now() - a); };
  const main = async () => {
    await Promise.race([about(), nap(6000)]);
    let up = 0, seen = 0;
    while (seen < 25000) { if (window.__story) { up = performance.now(); break; } const b = performance.now(), was = !document.hidden; await nap(50); if (was && !document.hidden) seen += Math.min(400, performance.now() - b); }
    send("ready", { ms: Math.round(up), phase: document.documentElement.getAttribute("data-st"), failed: !up });
    if (!up) return send("text", document.body.innerText.slice(0, 300));
    const lands = (q.get("grids") || "").split(",").filter(Boolean);
    for (const P of lands) {
      const a = performance.now(); window.__story.jump(+P); await turn(); await turn();
      let there = 0; while (performance.now() - a < 6000) { const s = S(); if (s.kind === "film" && Math.abs(s.wanted - s.shown) < 1.01) { there = performance.now() - a; break; } await turn(); }
      const calm = await settle(5000); await nap(1200);
      if (q.get("hand")) { dispatchEvent(new PointerEvent("pointermove", { clientX: innerWidth * 0.4, clientY: innerHeight * 0.55, pointerType: "mouse", bubbles: true })); await nap(2500); }
      await send("GRID", { P: +P, there: Math.round(there), calm, ...brief(), grid: grid() });
    }
    if (q.get("go")) {
      await nap(1500); send("door", brief());
      const b = [...document.querySelectorAll(".st-door .st-btn")]; send("buttons", b.map((x) => x.textContent.trim()));
      if (b.length) b[b.length - 1].click();
      await nap(9000); send("in", brief());
      const y0 = scrollY, a = performance.now(); let last = a; const gaps = [], miss = [], green = [];
      await new Promise((done) => {
        const step = (now) => {
          gaps.push(now - last); last = now;
          const s = S(); if (Math.abs(s.shown - s.wanted) > 1.01) miss.push(+(s.wanted - s.shown).toFixed(1));
          scrollTo(0, y0 + ((now - a) / 1000) * 0.45 * innerHeight);
          if (now - a < 14000) requestAnimationFrame(step); else done();
        };
        requestAnimationFrame(step);
      });
      // (Colours are read once, when the scrolling is over: reading them back holds the whole page up, for seconds on the simulator.)
      { const s = S(), px = window.__story.player.read(s.canvas[0] >> 2, s.canvas[1] >> 1, 40, 40); let r = 0, g = 0, bb = 0; for (let k = 0; k < px.length; k += 4) { r += px[k]; g += px[k + 1]; bb += px[k + 2]; } green.push(Math.round((g - (r + bb) / 2) / (px.length / 4))); }
      gaps.sort((x, y) => x - y); const at = (k) => +gaps[Math.min(gaps.length - 1, Math.floor(gaps.length * k))].toFixed(1);
      send("SCROLL", { pictures: gaps.length, median: at(0.5), p95: at(0.95), p99: at(0.99), most: at(1), over50: gaps.filter((g) => g > 50).length, notThere: miss.length, worst: miss.length ? miss.reduce((m, x) => (Math.abs(x) > Math.abs(m) ? x : m), 0) : 0, green: Math.max(...green), now: brief() });
    }
    send("END", brief());
    for (let i = 0; i < 30; i++) { await nap(1500 + 250 * i); send("state", { ...brief(), phase: document.documentElement.getAttribute("data-st"), session: navigator.audioSession && navigator.audioSession.type, hidden: document.hidden }); }
  };
  addEventListener("load", () => void main().catch((e) => send("PROBE", String(e.stack || e))));
})();
