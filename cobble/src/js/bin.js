// The clips in the wall play. They come out of one small video with ten clips side by side, and
// when the reel in the phone gets to a cut the wall cuts with it, from the phone outwards: you
// see the edit happen. Two players of the same file take turns, so the next clips stand ready
// on their first frame when their moment comes. Until the file is here, and where it can't
// play, the stones show the same clips as stills, and still cut on time.
import { SHEETS } from "../content/cast.mjs";
import { film } from "./pictures.js";

const LEAST = 320;                // milliseconds between two cuts at least, however fast you drag the reel
const FRAME = 34;

/** `R`: the renderer. `units`: the two sheets of it the players draw to. `box`: where the
 *  players can be in the page. `redraw`: there is something new to draw. */
export function startBin(R, units, box, redraw) {
  let players = [], cells = SHEETS.wall, asked = false, gone = false;
  let on = false, shot = 0, was = 0, at = -1e9, last = 0;      // the shot the wall is in, the one before it, when it cut, and how long that takes to reach the far side
  let now = null, old = null;                                  // who plays the shot, and who played the one before
  let one = -1, solo = null, want = false;                     // the stone you point at, who plays it, and whether it still has to start

  const make = (unit, src) => {
    const v = document.createElement("video"), p = { v, unit, first: false, fresh: false, ready: false, t: -1 };
    Object.assign(v, { muted: true, defaultMuted: true, playsInline: true, preload: "auto", tabIndex: -1, className: "bin", disablePictureInPicture: true, src });
    v.setAttribute("aria-hidden", "true");
    for (const e of ["loadeddata", "seeked"]) v.addEventListener(e, () => { if (v.paused && v.currentTime === 0) { p.first = true; redraw(); } });
    v.addEventListener("ended", () => { if (p === solo) { solo = null; rest(p); redraw(); } });
    if (v.requestVideoFrameCallback) { const tell = () => { p.fresh = true; redraw(); v.requestVideoFrameCallback(tell); }; v.requestVideoFrameCallback(tell); }
    box.append(v);
    v.load();
    return p;
  };
  /** Back to its first frame, for the next time. */
  const rest = (p) => { p.v.pause(); p.ready = false; p.v.currentTime = 0; };
  const go = (p) => { p.ready = false; p.v.play().catch((e) => { if (e.name === "NotAllowedError") quit(); }); return p; };
  const spare = () => players.find((p) => p.ready && p !== old && p !== solo);
  const quit = () => { gone = true; for (const { v } of players) { v.pause(); v.removeAttribute("src"); v.load(); v.remove(); } players = []; now = old = solo = null; redraw(); };

  return {
    /** How the players' picture is divided. */
    get cells() { return cells; },
    get asked() { return asked; },
    get shot() { return shot; },
    get playing() { return on && Boolean(now); },
    /** Get the video. One request, whoever plays it. */
    async load(name) {
      asked = true;
      try {
        const src = URL.createObjectURL(await (await fetch(film(name))).blob());
        if (gone) return;
        cells = SHEETS[name];
        players = units.map((u) => make(u, src));
      } catch { /* stills will do */ }
    },
    /** The reel is in this shot, and runs or stands still. `far`: how long a cut takes to get to the last stone. */
    follow(r, runs, time, far) {
      last = far;
      if (runs !== on) {
        on = runs;
        if (!on) for (const p of [now, old]) p?.v.pause();
        else { if (solo) { rest(solo); solo = null; } want = false; if (now) go(now); }
      }
      if (r !== shot && time - at > Math.max(LEAST, last + FRAME)) {
        if (old) rest(old);
        old = now; now = null; was = shot; shot = r; at = time;
      }
      if (on && !now) { const p = spare(); if (p) now = go(p); }
    },
    /** Put what is new on the card. True while a cut is on its way. */
    frame(time) {
      const cutting = time - at < last + FRAME;
      if (old && !cutting) { rest(old); old = null; }
      for (const p of players) {
        if (!p.v.requestVideoFrameCallback && !p.v.paused && p.v.currentTime !== p.t) { p.t = p.v.currentTime; p.fresh = true; }
        if (!(p.first || p.fresh) || p.v.readyState < 2) continue;
        try { R.sheet(p.unit, p.v); } catch { quit(); return cutting; }
        if (p.first) p.ready = p.v.paused && p.v.currentTime === 0;
        p.first = p.fresh = false;
      }
      if (want) { const p = spare(); if (p) { solo = go(p); want = false; } }
      return cutting;
    },
    /** What a stone shows, `late` milliseconds after the cut: of which shot, and out of which player's sheet (-1: a still). */
    show(i, late, time) {
      const early = time - at < late, p = one === i && solo ? solo : early ? old : now;
      return [early ? was : shot, p ? p.unit : -1];
    },
    /** When nothing plays, the one you point at does. */
    alone(i, again = false) {
      if (i === one && !again) return;
      if (solo) { rest(solo); solo = null; }
      one = i;
      want = i >= 0 && !on;
      redraw();
    },
    /** Nobody is looking. */
    hush() { on = false; for (const p of players) if (!p.v.paused) p.v.pause(); },
    quit,
  };
}
