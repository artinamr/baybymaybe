import { FILM_LEN, RESTS } from "../timeline";
import { awake } from "../awake";
import { onSeen, putAway, seenFor, unseen } from "../seen";
import { audible, audio, cmd, events, film, openAudio, sleepingAudio } from "../store";
import { Score } from "./audio";
import { Clock, SLOWEST } from "./clock";
import { Dom } from "./dom";
import { Player, machine, type Hand } from "./player";
import { loadReel } from "./reel";
import { Seek } from "./seek";
import { Tally, follow } from "./tally";

/**
 * THE FILM on the page: one canvas, and the frame loop in which the clock,
 * the picture, the words and the sound move together. The picture itself was
 * shot beforehand (public/story/, docs/STORY.md); the player shows the right
 * frame of it for where you have scrolled to. Before that there is the start
 * screen, and the way in from it, which plays by itself.
 *
 * Look-dev: `?at=<P>` lands there in silence, `&freeze=1` holds everything
 * still, `&hud=0` leaves the picture alone; `?codec=av1|hevc|h264|tape` says what
 * to play it from, `?scale=` how many pixels to draw to one of the page's.
 */
const q = typeof window === "undefined" ? new URLSearchParams() : new URLSearchParams(window.location.search);
const AT = q.get("at");
const FREEZE = q.get("freeze") === "1";
const HUD = q.get("hud") !== "0";
/** How long the film stands untouched before it says what moves it (seconds). */
const HINT = 0.9;
/** What breaks within so many seconds after the page is seen again may well have broken before. */
const FRESH = 5;
/** Which of the times the page was put away has been forgiven a failure already. */
let forgiven = 0;
/** What the reader had made of the film that broke then: paused it, perhaps. */
let mood: Clock["mood"] | null = null;
/**
 * The page has been on the screen once. A browser that hasn't used the card since it was opened takes half a second to
 * wake it, and whatever it was about to show meanwhile comes after that: so the page is seen first. (A browser that
 * doesn't say, or a page that isn't seen, needn't wait for long.)
 */
const shown = () =>
  new Promise<void>((done) => {
    window.setTimeout(done, 400);
    try {
      new PerformanceObserver((_, o) => (o.disconnect(), done())).observe({ type: "paint", buffered: true });
    } catch {
      done();
    }
  });

/** Runs the film in `stage`; returns what puts everything away again (true: to run it once more). `anew`: does both. */
export function run(stage: HTMLElement, anew: () => void): (again?: boolean) => void {
  /** Made anew in the middle of the film, it goes on from where the reader was. */
  const from = film.started && film.P > 0 ? film.P : null;
  // (What stood there last, until this one has a picture of its own.)
  const until = stage.querySelector("canvas");
  // (Made here, not by React: a canvas whose graphics were given back can't be used again.)
  const canvas = document.createElement("canvas");
  canvas.style.visibility = "hidden";
  stage.appendChild(canvas);
  const stop = new AbortController();
  const { phone, threads } = machine();
  const clock = new Clock(!FREEZE, AT === null);
  const dom = new Dom(stop.signal);
  const seek = new Seek(clock, stop.signal);
  const score = new Score();
  const tally = new Tally();
  const hand: Hand = { cx: innerWidth / 2, cy: innerHeight / 2, has: false, free: false, moved: 0, touch: false };
  let player: Player | null = null;
  let raf = 0;
  let last = 0;
  let time = 0;
  let dpr = 0;
  let begun = false;
  /** Seconds of film before its first picture, on the way in (none: the scroll has the film). */
  let way: number | null = null;
  /** Seconds the film has stood, and nobody has touched it yet: does the reader know that it is theirs to move? */
  let stood = 0;
  /** The film is racing along under a hand on the bar: the score waits. */
  let rushed = false;
  /** What holds the page up for a frame or more, and is still to be done behind the door. */
  const heavy = [() => clock.prepare(), () => void dom.update(0, tally, hand)];
  /** So many frames after the way in is over, the bar comes up (not in the same one: that has enough to do). */
  let bar = 0;
  /** It has to do without its footage, and the page says so. */
  let slow = false;
  const root = document.documentElement;

  const hall = document.querySelector<HTMLElement>(".st-still");
  const size = () => {
    dpr = window.devicePixelRatio || 1;
    player?.size(stage.clientWidth, stage.clientHeight, dpr, hall?.clientHeight);
  };
  // (Called between the page's layout and its painting: a canvas that was just given a new size, and so
  // emptied, is drawn again before anyone can see it.)
  const watch = new ResizeObserver(size);

  /** Seconds since the page was last seen again. */
  let fresh = 0;
  let broken = false;
  const fail = (e?: unknown) => {
    if (stop.signal.aborted || film.failed || broken) return;
    // A page that nobody sees loses a great deal: its decoders, its card, its line. That says nothing about what this browser
    // can do, and it is no end: once somebody looks, everything is made anew. (Once, for each time it was put away.)
    if (putAway() !== forgiven && (unseen() || fresh < FRESH)) {
      forgiven = putAway();
      broken = true;
      mood = film.started ? clock.mood : null;
      const last = film.started ? player?.copy() : null;
      void seenFor(0, stop.signal).then(() => {
        if (stop.signal.aborted) return;
        if (last) stage.append(last);
        anew();
      });
      return;
    }
    if (e) console.warn("The film can't be played here.", e);
    film.failed = true;
    clock.stop();
    awake(false);
    events.emit("failed");
  };

  /**
   * THE DRESS REHEARSAL. The first time a browser draws a thing of a new kind it has to learn how, and everything waits
   * for it (a tenth of a second, or three). So all that will lie over the film is drawn once behind the start screen,
   * so faintly that nobody can see it, while nothing moves there (story.css, `data-st-warm`). In three acts, for a
   * browser draws each of them in another way: words on their way, words that stand, the ground at the foot. (And two
   * small things that would each cost a few frames later: a mark on the bar changing its colour, a label with words in it.)
   * (Once the film is ready to start, not before: learning takes the graphics chip, and so does getting ready.)
   */
  let rehearsed: (() => void) | null = null;
  let rehearsals = 0;
  const rehearse = () => {
    rehearsals++;
    const words = document.querySelectorAll('.st-card:is([data-ch="open"], [data-ch="website"])');
    const ground = document.querySelector(".st-ground");
    const mark = document.querySelector(".st-ticks li:nth-child(2)");
    const label = document.querySelectorAll<HTMLElement>(".st-tip-n, .st-tip-l");
    const acts = ["come", "stand", "foot"];
    let act = -1, left = 0, id = 0;
    if (player) player.busy = true;
    rehearsed = () => {
      cancelAnimationFrame(id);
      if (player) player.busy = false;
      root.removeAttribute("data-st-warm");
      words.forEach((e) => e.removeAttribute("data-on"));
      ground?.removeAttribute("data-at");
      mark?.removeAttribute("data-past");
      label.forEach((e) => (e.textContent = ""));
      rehearsed = null;
    };
    // (Counted in frames that were drawn: a browser that is learning draws none.)
    const step = () => {
      if (left-- <= 0) {
        if (++act === acts.length) return rehearsed?.();
        root.setAttribute("data-st-warm", acts[act]);
        if (act === 0) {
          words.forEach((e) => e.setAttribute("data-on", ""));
          mark?.setAttribute("data-past", "");
          label.forEach((e) => (e.textContent = "Nerodyn"));
        }
        if (act === 2) ground?.setAttribute("data-at", "foot");
        left = 6;
      }
      id = requestAnimationFrame(step);
    };
    step();
  };
  /**
   * ...AND ITS EPILOGUE: the large words the page ends on, a copy of them, for the real ones stay where they are; first on
   * nothing, then on paper (letters are drawn in another way there). Whoever starts the film before it has come to that
   * gets it when the film first stands still, and nobody's hand is on it. (Once per frame; `may`: is it a good moment?)
   */
  let ghost: HTMLElement | null = null;
  let learnt = 0;
  const epilogue = (may: boolean) => {
    if (learnt > 12) return;
    if (!may) {
      if (learnt) ghost?.remove();
      ghost = null;
      learnt = 0;
      return;
    }
    if (!learnt++) {
      ghost = document.querySelector(".st-end-in")?.cloneNode(true) as HTMLElement | null;
      if (!ghost) return;
      ghost.className += " st-ghost";
      ghost.inert = true;
      ghost.querySelectorAll("[id]").forEach((e) => e.removeAttribute("id"));
      document.body.append(ghost);
    }
    if (learnt === 7) ghost?.setAttribute("data-paper", "");
    if (learnt > 12) ghost?.remove();
  };
  /** Seconds the film has stood, and the hand with it. */
  let calm = 0;

  const start = () => {
    if (begun || !film.ready || !player) return;
    begun = true;
    rehearsed?.();
    epilogue(false);
    const { before } = player.reel;
    // (No journey for a reader who asked for less motion, nor to a place that was asked for, nor back to where one was.)
    way = before && !film.reduced && AT === null && from === null ? -before : null;
    // (All that is asked of the page before anything is changed on it: it is laid out once in this click, not three times.)
    clock.start(stage, way !== null);
    if (from !== null) {
      clock.jump(from);
      if (mood) clock.take(mood);
      mood = null;
    } else if (AT !== null) requestAnimationFrame(() => clock.jump(Number(AT) || 0));
    else {
      if (window.scrollY) window.scrollTo(0, 0);
      // It moves off by itself, to its first composed frame.
      // (Or stands there at once, for a reader who asked for less motion.)
      if (way === null) requestAnimationFrame(() => (film.reduced ? clock.jump(RESTS[1]) : clock.goto(RESTS[1])));
    }
    root.toggleAttribute("data-st-in", way !== null);
    if (way === null) events.emit("in");
    if (!HUD) root.setAttribute("data-st-clean", "");
    if (film.sound && audio.ctx) {
      audible(true);
      cmd.sound(true);
    }
  };

  /** The way in is over: there is a bar, and all that lies past the film may be gone to. */
  const arrived = () => {
    root.removeAttribute("data-st-in");
    events.emit("in");
  };

  const frame = (now: number) => {
    raf = requestAnimationFrame(frame);
    const dt = last ? Math.min(SLOWEST, Math.max(0, (now - last) / 1000)) : 0;
    fresh += dt;
    if (last) clock.beat?.tick((now - last) / 1000);
    last = now;
    if (!begun) prepare(now, !player?.ready || player.still);
    if (!player) return;
    if (dpr !== window.devicePixelRatio) size();
    if (!player.ready) return player.wait(dt);
    // (Never an empty one: it is seen from its first picture on.)
    if (canvas.style.visibility && player.frames) {
      canvas.style.visibility = "";
      until?.remove();
    }
    time += dt;
    if (!film.started || !begun) {
      // The door is up, and the hall behind it (or the film's first moments, idling).
      const st = root.dataset.st;
      const { before } = player.reel;
      if (st === "door" || st === "wait") player.frame({ dt, now, time, P: 0, t: before ? -before : null, going: false, hand, freeze: FREEZE });
      if (rehearsals && !rehearsed) epilogue(player.still);
      return;
    }
    if (way !== null) {
      // The way in: once the lamp hangs straight, a second to a second. The film goes on from it in its stride.
      if (player.away) way += dt * (1 - film.wait + clock.beat!.trim(player.reel.frame(way)));
      if (way < 0) {
        awake(true);
        player.frame({ dt, now, time, P: 0, t: way, going: true, hand, freeze: false });
        tally.t = player.t;
        score.before(way + player.reel.before, way);
        score.update(0, tally, dt);
        return;
      }
      clock.roll(RESTS[1], way, now);
      way = null;
      bar = 4;
    }
    if (bar && !--bar) arrived();
    clock.reading = dom.reading;
    clock.update(dt, now);
    awake(clock.itself);
    const P = clock.Ps;
    // Past the film (the offer, the words, the footer cover it) nothing is drawn, once its last picture is all paper:
    // whoever comes back from there finds that, not the place they had left the film from.
    if (P <= FILM_LEN - 0.04 || player.paper < 1) player.frame({ dt: FREEZE ? 0 : dt, now, time: FREEZE ? 8 : time, P, t: null, going: true, hand, freeze: FREEZE, itself: clock.itself, halted: clock.halted, words: HUD && dom.words });
    calm = clock.waits && now - hand.moved > 400 && P < FILM_LEN - 0.05 ? calm + dt : 0;
    epilogue(calm > 0.7);
    if (stood >= 0 && AT === null) {
      // (Whoever is past the first composed frame has found out, whatever they move the page with: a voice, a switch.)
      stood = clock.used || P > RESTS[1] + 0.2 ? -1 : clock.waits ? stood + dt : 0;
      root.toggleAttribute("data-st-hint", stood > HINT);
    }
    if (player.waits !== slow) root.toggleAttribute("data-st-slow", (slow = player.waits));
    tally.hover = hand.free ? player.under(hand) : null;
    tally.t = player.t;
    tally.paper = player.paper;
    tally.update(P, dt);
    const { racing } = clock;
    seek.update(P, dt);
    const lands = dom.update(P, tally, hand, racing);
    if (racing !== rushed) score.hush((rushed = racing));
    if (racing) return;
    if (lands) score.land();
    score.update(P, tally, dt);
  };

  const point = (e: PointerEvent) => {
    hand.cx = e.clientX;
    hand.cy = e.clientY;
    hand.has = e.pointerType !== "touch";
    // (On a control it isn't on the picture.)
    hand.free = !(e.target instanceof Element && e.target.closest(".st-bar, .st-hud"));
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
  const seen = (yes: boolean) => {
    fresh = 0;
    player?.pause(!yes);
    score.hush(!yes);
    // (Seen again, the film asks for the screen's light with its next frame.)
    if (!yes) awake(false);
  };
  /** The page is left, and perhaps come back to: what it holds of the machine goes with it. */
  const away = (gone: boolean) => {
    player?.park(gone);
    audible(!gone && film.sound);
    if (gone) awake(false);
  };
  const on = { passive: true, signal: stop.signal };
  window.addEventListener("pointermove", point, on);
  window.addEventListener("pointerdown", point, on);
  for (const t of ["touchstart", "touchmove", "touchend", "touchcancel"] as const) window.addEventListener(t, touch, on);
  document.addEventListener("pointerleave", leave, on);
  window.addEventListener("pagehide", () => away(true), on);
  window.addEventListener("pageshow", () => away(false), on);

  cmd.play = () => clock.play();
  cmd.pause = () => clock.halt();
  cmd.toggle = () => clock.toggle();
  cmd.next = () => clock.step(1);
  cmd.prev = () => clock.step(-1);
  cmd.goto = (P) => {
    clock.used = true;
    clock.goto(P);
  };
  cmd.sound = (yes) => {
    if (yes && audio.ctx) score.attach(audio.ctx);
    score.setOn(yes);
  };

  const offs = [
    onSeen(seen),
    events.on("start", start),
    // (The first of its recordings, before the click that wants them.)
    events.on("near", () => score.early()),
    events.on("reading", () => {
      clock.stop();
      awake(false);
      begun = false;
      way = null;
      bar = 0;
      root.removeAttribute("data-st-in");
      root.removeAttribute("data-st-hint");
    }),
  ];

  // THE START IS HELD UP BY NOTHING. What has to be made before the page can scroll the film and sound it is made behind
  // the door: as fast as it goes while only the still hangs there; once the lamp swings, a little in every frame that has
  // the time, and what takes a frame of its own in the moment at which the lamp turns, when nobody sees that it was held.
  // (After each frame, not in it: what fits into the rest of it costs nothing. What a quick reader leaves undone the score
  // does by itself, as the film goes.)
  // (A reader who has gone to read instead has a page like any other: nothing takes hold of its scrolling.)
  const prepare = (now: number, still: boolean) => {
    if (AT !== null || film.reading || from !== null) return;
    setTimeout(() => {
      if (stop.signal.aborted || begun) return;
      const next = still && heavy.shift();
      if (next) next();
      else score.make(still ? 8 : Math.min(3, 9 - (performance.now() - now)), still);
    });
  };
  if (AT === null)
    void openAudio().then(() =>
      heavy.push(() => {
        const ctx = begun ? null : sleepingAudio();
        if (ctx) score.attach(ctx);
      })
    );

  film.ready = false;
  film.progress = 0.05;
  // (Made anew behind the door: the still of the hall hangs there until it is alive again.)
  root.removeAttribute("data-st-lit");
  Promise.all([loadReel(stop.signal), shown()])
    .then(async ([reel]) => {
      follow(reel.doc.counts);
      if (stop.signal.aborted) return;
      clock.show(reel);
      const p = (player = new Player(canvas, stage, reel, { phone, threads, reduced: film.reduced, codec: q.get("codec"), set: q.get("set"), scale: Number(q.get("scale")) || 0, straight: AT !== null }));
      p.failed = () => fail();
      size();
      watch.observe(stage);
      await p.open();
      if (stop.signal.aborted) return;
      film.progress = 1;
      film.ready = true;
      events.emit("ready");
      heavy.push(rehearse);
      // (The door was passed already: look-dev.)
      if (film.started) start();
      if (film.sound && audio.ctx) cmd.sound(true);
      // For look-dev and the checks (tools/qa/): land anywhere, and see what is on the screen and why.
      (window as unknown as { __story?: object }).__story = {
        jump: (P: number) => {
          // (Asked for on the way in: that is over then.)
          if (way !== null) {
            clock.roll(RESTS[1], 0, last);
            way = null;
            bar = 4;
          }
          clock.jump(P);
        },
        frames: () => p.frames,
        way: () => way,
        state: () => ({ P: film.P, Ps: film.Ps, playing: film.playing, scrub: film.scrub, racing: clock.racing, sound: film.sound, rests: RESTS, lost: tally.lost, kept: tally.kept, hover: tally.hover, ...p.state() }),
        player: p,
        reel,
        Score,
      };
    })
    .catch(fail);
  raf = requestAnimationFrame(frame);

  return (again = false) => {
    stop.abort();
    cancelAnimationFrame(raf);
    watch.disconnect();
    offs.forEach((f) => f());
    rehearsed?.();
    ghost?.remove();
    clock.stop();
    score.dispose();
    audible(false);
    awake(false);
    player?.close();
    canvas.remove();
    until?.remove();
    dom.clear(again);
    for (const a of ["in", "hint", "slow"]) root.removeAttribute(`data-st-${a}`);
    delete (window as unknown as { __story?: object }).__story;
  };
}
