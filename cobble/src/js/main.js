// Everything on the home page that moves or answers. The page is complete without it.
import { picture } from "./pictures.js";
import { $, still, wide } from "./loop.js";
import { again, holding, measure } from "./page.js";
import { pickTheme, themes } from "./theme.js";
import { cut, readAddress, set, themeByHand } from "./edits.js";
import { startDock } from "./dock.js";
import { jump, startAsk } from "./ask.js";
import { quiet, startDevice } from "./device.js";
import { plainReel, startReel } from "./reel.js";
import { startSections } from "./sections.js";
import { startTop } from "./top.js";
import { startGlide } from "./glide.js";
import { startWord } from "./word.js";

const root = document.documentElement;
themes((t) => { themeByHand(); pickTheme(t); });
startDock();
startAsk();
startDevice();
startReel();
startSections();
startTop();
startGlide();
startWord();

const track = $("[data-track]");
const box = $("#q"), long = box.placeholder;
const slim = matchMedia("(max-width: 349px)");
const fits = () => { track.inert = !wide.matches; box.placeholder = wide.matches ? long : slim.matches ? "Ask to edit" : box.dataset.small; };
wide.addEventListener("change", fits);
slim.addEventListener("change", fits);
fits();

// A link can carry a cut of the page (#no-pauses,bigger), or just point at a part of it.
const start = readAddress();
if (start) set(start, { quiet: true, top: true }).then(() => { cut.past = [{ list: [], y: 0 }]; });
else { measure(); if (location.hash) jump(location.hash.slice(1)); }
addEventListener("hashchange", () => { const c = readAddress(); if (c) set(c, { top: true }); else if (location.hash) jump(location.hash.slice(1)); });

// Read the page again whenever its size changes: fonts arriving, answers opening, a turn of the phone.
new ResizeObserver(again).observe($("#main"));
addEventListener("resize", again);
document.fonts?.ready.then(measure);

// The stage comes last, on its own. If it can't run, or a phone is held sideways and there is
// no height for it, or you ask for less motion, the page is its plain version. The same when
// there is no graphics chip to draw it with: the browser would copy every frame through the
// processor, and a plain page beats a slow one.
function drawable() {
  const gl = $("[data-gl]").getContext("webgl2", { alpha: true, premultipliedAlpha: true, antialias: false, depth: false, stencil: false, powerPreference: "high-performance" });
  if (!gl || __DEV__ || window.drawAnyway) return Boolean(gl);          // drawAnyway: the tests run without a chip
  let name = gl.getParameter(gl.RENDERER);
  if (/^webkit/i.test(name)) { const x = gl.getExtension("WEBGL_debug_renderer_info"); if (x) name = gl.getParameter(x.UNMASKED_RENDERER_WEBGL); }
  const soft = /swiftshader|llvmpipe|softpipe|basic render|software/i.test(name);
  if (soft) gl.getExtension("WEBGL_lose_context")?.loseContext();
  return !soft;
}
const flat = matchMedia("(max-height: 480px) and (min-width: 560px)");
let can = window.WebGL2RenderingContext ? null : false, stage = null, wall = null;
const image = async (name) => createImageBitmap(await (await fetch(picture(name))).blob());
async function load() {
  const cast = image("cast"), clips = image("clips"), shots = Promise.all([cast, clips]).then(() => image("shots"));
  shots.catch(() => {});                               // the stage hears about it too, once it runs
  await (await import("./stage.js")).start([cast, clips, shots]);
}
// The plain version has the wall too. It just stands there.
async function loadFlat() {
  const sheets = [image("cast"), image("clips")];
  await (await import("./still.js")).start(sheets);
}
function live() {
  const on = can !== false && !flat.matches && !still.matches && (can ??= drawable());
  // The film is much longer when it moves. Whatever you are reading stays where it is.
  const change = () => { root.classList.toggle("live", on); plainReel(!on); if (still.matches) quiet(); };
  if (root.classList.contains("live") === on) change(); else holding(change);
  if (on) stage ??= load().catch((e) => { console.warn("Cobble: showing the plain version.", e); can = false; live(); });
  else wall ??= loadFlat().catch((e) => console.warn("Cobble: no wall.", e));
  measure();
}
live();
// The pictures further down are asked for once the first screen has all of its own.
const late = () => { root.classList.add("late"); const v = $(".reel-v"); v.poster = v.dataset.poster; };
if (document.readyState === "complete") late(); else addEventListener("load", late, { once: true });
flat.addEventListener("change", live);
still.onChange(live);
addEventListener("cobble:lost", () => { can = false; live(); });
