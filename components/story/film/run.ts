import { FILM_LEN, RESTS } from "../timeline";
import { audio, cmd, events, film } from "../store";
import { Score } from "./audio";
import { Clock } from "./clock";
import { Dom } from "./dom";
import { Player, machine, type Hand } from "./player";
import { loadReel } from "./reel";
import { Tally } from "./tally";

/**
 * THE FILM on the page: one canvas, and the frame loop in which the clock,
 * the picture, the words and the sound move together. The picture itself was
 * shot beforehand (public/story/, docs/STORY.md); the player shows the right
 * frame of it for where you have scrolled to.
 *
 * Look-dev: `?at=<P>` lands there in silence, `&freeze=1` holds everything
 * still, `&hud=0` leaves the picture alone; `?codec=av1|h264|tape` says what
 * to play it from, `?scale=` how many pixels to draw to one of the page's.
 */
const q = typeof window === "undefined" ? new URLSearchParams() : new URLSearchParams(window.location.search);
const AT = q.get("at");
const FREEZE = q.get("freeze") === "1";
const HUD = q.get("hud") !== "0";

/** Runs the film in `stage`; returns what puts everything away again. */
export function run(stage: HTMLElement): () => void {
  // (Made here, not by React: a canvas whose graphics were given back can't be used again.)
  const canvas = document.createElement("canvas");
  canvas.style.visibility = "hidden";
  stage.appendChild(canvas);
  const stop = new AbortController();
  const { phone, threads } = machine();
  const clock = new Clock();
  const dom = new Dom();
  const score = new Score();
  const tally = new Tally();
  const hand: Hand = { cx: innerWidth / 2, cy: innerHeight / 2, has: false, moved: 0, touch: false };
  let player: Player | null = null;
  let raf = 0;
  let last = 0;
  let time = 0;
  let dpr = 0;
  let begun = false;

  const size = () => {
    dpr = window.devicePixelRatio || 1;
    player?.size(stage.clientWidth, stage.clientHeight, dpr);
  };
  // (Called between the page's layout and its painting: a canvas that was just given a new size, and so
  // emptied, is drawn again before anyone can see it.)
  const watch = new ResizeObserver(size);

  const fail = (e?: unknown) => {
    if (stop.signal.aborted || film.failed) return;
    if (e) console.warn("The film can't be played here.", e);
    film.failed = true;
    clock.stop();
    events.emit("failed");
  };

  const start = () => {
    if (begun || !film.ready) return;
    begun = true;
    clock.start(stage);
    if (AT !== null) requestAnimationFrame(() => clock.jump(Number(AT) || 0));
    else {
      window.scrollTo(0, 0);
      // It moves off by itself, to its first composed frame.
      requestAnimationFrame(() => clock.goto(RESTS[1]));
    }
    if (!HUD) document.documentElement.setAttribute("data-st-clean", "");
    if (film.sound && audio.ctx) cmd.sound(true);
  };

  const frame = (now: number) => {
    raf = requestAnimationFrame(frame);
    const dt = last ? Math.min(0.05, Math.max(0, (now - last) / 1000)) : 0;
    last = now;
    if (!player) return;
    if (dpr !== window.devicePixelRatio) size();
    if (!player.ready) return player.wait(dt);
    // (Never an empty one: it is seen from its first picture on.)
    if (canvas.style.visibility && player.frames) canvas.style.visibility = "";
    time += dt;
    if (!film.started || !begun) {
      // The door is up: the film's first moments idle behind it.
      const st = document.documentElement.dataset.st;
      if (st === "door" || st === "wait") player.frame({ dt, now, time, P: 0, hand, freeze: FREEZE });
      return;
    }
    clock.update(dt, now);
    const P = clock.Ps;
    // Past the film (the offer, the words, the footer cover it) nothing is drawn.
    if (P <= FILM_LEN - 0.04) player.frame({ dt: FREEZE ? 0 : dt, now, time: FREEZE ? 8 : time, P, hand, freeze: FREEZE });
    tally.hover = player.under(hand);
    tally.t = player.t;
    tally.paper = player.paper;
    tally.update(P, dt);
    if (dom.update(P, tally, hand)) score.land();
    score.update(P, tally, dt);
  };

  const point = (e: PointerEvent) => {
    hand.cx = e.clientX;
    hand.cy = e.clientY;
    hand.has = e.pointerType !== "touch";
    hand.moved = performance.now();
  };
  const touch = (e: TouchEvent) => {
    const f = e.touches[0];
    hand.touch = !!f;
    if (!f) return;
    hand.cx = f.clientX;
    hand.cy = f.clientY;
  };
  const leave = () => (hand.has = false);
  const hidden = () => {
    player?.pause(document.hidden);
    score.hush(document.hidden);
  };
  const on = { passive: true, signal: stop.signal };
  window.addEventListener("pointermove", point, on);
  window.addEventListener("pointerdown", point, on);
  for (const t of ["touchstart", "touchmove", "touchend", "touchcancel"] as const) window.addEventListener(t, touch, on);
  document.addEventListener("pointerleave", leave, on);
  document.addEventListener("visibilitychange", hidden, on);

  cmd.play = () => clock.play();
  cmd.pause = () => clock.pause();
  cmd.toggle = () => clock.toggle();
  cmd.next = () => clock.step(1);
  cmd.prev = () => clock.step(-1);
  cmd.goto = (P) => clock.goto(P);
  cmd.sound = (yes) => {
    if (yes && audio.ctx) score.attach(audio.ctx);
    score.setOn(yes);
  };

  const offs = [
    events.on("start", start),
    events.on("reading", () => {
      clock.stop();
      begun = false;
    }),
  ];

  film.progress = Math.max(film.progress, 0.05);
  loadReel(stop.signal)
    .then(async (reel) => {
      if (stop.signal.aborted) return;
      const p = (player = new Player(canvas, stage, reel, { phone, threads, reduced: film.reduced, codec: q.get("codec"), set: q.get("set"), scale: Number(q.get("scale")) || 0 }));
      p.failed = () => fail();
      size();
      watch.observe(stage);
      await p.open();
      if (stop.signal.aborted) return;
      film.progress = 1;
      film.ready = true;
      events.emit("ready");
      // (The door was passed already: look-dev.)
      if (film.started) start();
      if (film.sound && audio.ctx) cmd.sound(true);
      // For look-dev and the checks (tools/qa/): land anywhere, and see what is on the screen and why.
      (window as unknown as { __story?: object }).__story = {
        jump: (P: number) => clock.jump(P),
        frames: () => p.frames,
        state: () => ({ P: film.P, Ps: film.Ps, playing: film.playing, sound: film.sound, rests: RESTS, lost: tally.lost, kept: tally.kept, hover: tally.hover, ...p.state() }),
        player: p,
        reel,
        Score,
      };
    })
    .catch(fail);
  raf = requestAnimationFrame(frame);

  return () => {
    stop.abort();
    cancelAnimationFrame(raf);
    watch.disconnect();
    offs.forEach((f) => f());
    clock.stop();
    score.dispose();
    player?.close();
    canvas.remove();
    delete (window as unknown as { __story?: object }).__story;
  };
}
