// The phone at the top is the app's own editor screen with the reel really running in it. It
// plays once, the clips move under the playhead the way they do in the app, and you can drag
// its timeline. Tapping "Ask Cobble to edit" in it takes you to the box that does it here.
import { STOP } from "../content/reel.mjs";
import { $, clamp, mix, onFrame, snap, still, wake } from "./loop.js";

const SCALE = 140.2;            // px a second on the app's screen, which is 940 wide
/** Where it is, whether it runs, and whether it ever has. The wall round the phone cuts with it. */
export const device = { t: 0, on: false, begun: false };
let away = () => {};
/** Only one video plays at a time: the reel at the end of the film asks this one to stop. */
export const quiet = () => away();

export function startDevice() {
  const el = $("[data-phone]"), v = $(".live-reel"), tl = $("[data-tl]"), run = $(".tl-run"), button = $("[data-dev-play]");
  if (!el) return;
  let playing = false, seen = 0, mine = false, back = null, shown = -1, u = 1, drag = null;
  const scale = () => { u = $(".screen").offsetWidth / 940; };
  const load = () => { if (!v.src) { v.src = v.dataset.src; v.load(); } };
  const state = (on) => { playing = device.on = on; device.begun ||= on; button.toggleAttribute("data-on", on); button.setAttribute("aria-label", on ? "Pause the reel" : "Play the reel"); wake(); };
  const play = () => {
    load(); scale(); back = null;
    if (v.currentTime >= STOP - 0.1) v.currentTime = 0;
    v.play().then(() => state(true)).catch(() => state(false));
  };
  const pause = () => { v.pause(); state(false); };
  away = () => { if (!v.paused) pause(); };              // also when it has been asked to play and hasn't begun

  onFrame((_, dt) => {
    let t = v.currentTime || 0;
    if (playing && t >= STOP) { pause(); mine = true; back = { from: STOP, k: -0.9 }; }
    if (back) {
      // At the end it runs back to the start once, and rests there.
      back.k += dt / 0.7;
      t = mix(back.from, 0, snap(clamp(back.k)));
      if (back.k >= 1) { back = null; v.currentTime = t = device.t = 0; wake(); }
    } else device.t = t;
    if (t !== shown) { shown = t; run.style.transform = `translate3d(${(-t * SCALE * u).toFixed(2)}px, 0, 0)`; }
    return playing || Boolean(back);
  });

  button.addEventListener("click", () => { mine = true; if (playing) pause(); else play(); });
  $("[data-dev-ask]").addEventListener("click", () => { $("#q").focus(); });

  // Drag the clips under the playhead. Sideways only, so a finger can still scroll the page.
  tl.addEventListener("pointerdown", (e) => {
    if (e.button) return;
    load(); scale();
    mine = true; back = null;
    drag = { x: e.clientX, t: v.currentTime || 0, on: playing };
    pause();
    tl.setPointerCapture(e.pointerId);
  });
  tl.addEventListener("pointermove", (e) => {
    if (!drag) return;
    device.begun = true;
    v.currentTime = clamp(drag.t - (e.clientX - drag.x) / (SCALE * u), 0, STOP - 0.05);
    wake();
  });
  const drop = () => { if (!drag) return; const on = drag.on; drag = null; if (on) play(); };
  tl.addEventListener("pointerup", drop);
  tl.addEventListener("pointercancel", drop);

  // It starts by itself once, when it can be seen and the page has settled.
  const save = navigator.connection?.saveData;
  const start = () => { if (!mine && !playing && seen >= 0.35 && scrollY < 200 && !still.matches && !save && document.visibilityState === "visible") { mine = true; play(); } };
  new IntersectionObserver(([e]) => {
    seen = e.intersectionRatio;
    if (seen < 0.12) away(); else if (ready) start();
  }, { threshold: [0, 0.12, 0.35, 0.6] }).observe(el);
  let ready = false;
  const go = () => setTimeout(() => { ready = true; start(); }, 1500);
  if (document.readyState === "complete") go(); else addEventListener("load", go, { once: true });
  addEventListener("resize", () => { scale(); shown = -1; wake(); });
  scale();
}
