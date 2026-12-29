import Lenis from "lenis";
import { ENDS, FILM_LEN, LETS_GO, LET_GO, RESTS, capAt, dwellAt, paceFrom } from "../timeline";
import { events, film } from "../store";
import { spring } from "./ease";
import type { Reel } from "./reel";
import { Beat, Ride } from "./ride";

/** How closely the film follows the page; and a hand that pulls it along the line on the bar. */
const WEIGHT = 4.2;
const PULL = 6;
/** Milliseconds from Play to its setting off; and how gently it goes on by itself out of the open hands. */
const TAKES = 600;
const GENTLY = 1200;

/**
 * THE FILM'S CLOCK. The page scrolls (Lenis smooths the wheel); P is how many
 * screens down the film's track you are, and the film runs on Ps, which
 * follows P with a little weight of its own, so a flick of the wheel is a
 * glide, never a jolt. The film has a ceiling speed (timeline.ts capAt): a
 * hard flick runs it briskly, never past what can be seen, and the page is
 * kept no more than a short lead ahead of the film, so when you stop, the
 * film coasts a moment and stops too (you steer it; it keeps its pace).
 * Rest a moment and it settles on the nearest composed
 * frame (biased the way you were going). Press play and it runs like a film, in
 * its own time (ride.ts: a second of it in a second, on the screen's own beat):
 * it travels from one composed frame to the next and holds on each long
 * enough to read; press pause and it stands on the very picture you stopped it
 * at. The arrow keys, space and page keys step between frames (while it plays,
 * space is pause); a drag on the picture scrolls it, and the line on the bar can
 * be taken anywhere, as a scrollbar can (seek.ts). Any input of yours stops the
 * playing.
 * By night it stands when you stop. From "Let go of the wheel." on it goes on by
 * itself when you do (`goes`): that is what the film is about, felt in the hand.
 * (The way in from the start screen plays by itself: until it is over the page
 * is held, and then the film goes on from it at the speed it had.)
 * When the footage can't keep up, the picture asks the clock to wait a little
 * (film.wait): the film slows, it never tears.
 */
export class Clock {
  lenis: Lenis | null = null;
  P = 0;
  Ps = 0;
  private sp = { x: 0, v: 0 };
  private cap = capAt(0);
  private lastInput = -1e9;
  private dir = 1;
  /** What scroll and seconds are to each other (run.ts gives it, once it is there), and the screen's beat. */
  private reel: Reel | null = null;
  beat: Beat | null = null;
  /** The film goes by itself (it plays, or opens): it is on its way since `off`... */
  private ride: Ride | null = null;
  private off = 0;
  /** ...or stands at this second of film, until then; and it sets off from there so gently (milliseconds). */
  private here = 0;
  private until = 0;
  private sets = ENDS;
  /** How far the film still is from that (seconds of it): it comes to it from wherever it was. */
  private late = { x: 0, v: 0 };
  private gliding = false;
  private drag: { y: number; moved: boolean } | null = null;
  private touching = false;
  private offs: (() => void)[] = [];
  private top = 0;
  /** The way in is playing: nothing moves the page. */
  private held = false;
  /** The line on the bar is in a hand. (Once that lets go, the film may still be on its way: `film.scrub`.) */
  private gripped = false;
  /** The film runs faster than it is ever played, as only that line can make it: nothing in it can be read, or heard. */
  racing = false;
  /** Where it was sent, while it is on its way there. */
  goal: number | null = null;
  /** ...and the film goes on from it by itself, as far as its first composed frame. */
  private opening = false;
  /** Somebody has moved the film, by whatever means there is. */
  used = false;
  /** The reader paused it on its way from one composed frame to the next: it stands right there until they move it. */
  halted = false;
  /** ...and a pause of their own is one: it never goes on by itself again, until they press Play. */
  private paused = false;
  /** By day: the composed frame it stands on with nobody holding it, and until when. */
  private stood: { at: number; until: number } | null = null;
  /** What a part of the picture is, is being read (its label is open): the film waits. */
  reading = false;
  private last = 0;

  /** `settles`: at rest it goes on to the nearest composed frame. `alone`: from the open hands on, by itself to the end. (Look-dev: it stays where it was put.) */
  constructor(
    private settles = true,
    private alone = true
  ) {}

  /** The film it is to run. */
  show(reel: Reel) {
    this.reel = reel;
    this.beat = new Beat(reel.doc.fps);
  }
  /** Nobody moves it: it plays, or opens. */
  get itself() {
    return film.playing || this.opening;
  }

  /** Behind the door: what scrolls the page, made and held. (It measures the whole page: not in the click that starts the film.) */
  prepare() {
    if (this.lenis) return;
    const lenis = (this.lenis = new Lenis({ lerp: 0.09, wheelMultiplier: 0.85, smoothWheel: true, syncTouch: false, autoRaf: false }));
    lenis.stop();
    this.measure();
    const resize = () => this.measure();
    window.addEventListener("resize", resize);
    this.offs.push(() => {
      window.removeEventListener("resize", resize);
      lenis.destroy();
    });
  }

  start(stage: HTMLElement, held = false) {
    this.prepare();
    this.held = held;
    if (!held) this.lenis!.start();
    const touched = () => this.touched();
    const wheel = (e: WheelEvent) => {
      if (Math.abs(e.deltaY) > 0.5) this.dir = Math.sign(e.deltaY);
      touched();
    };
    const touch = () => {
      this.touching = true;
      touched();
    };
    const touchEnd = () => {
      this.touching = false;
      this.lastInput = performance.now();
    };
    const key = (e: KeyboardEvent) => {
      // (With another key held down they are the browser's: back, find, print.)
      if (!film.started || this.held || this.P > FILM_LEN + 0.2 || e.ctrlKey || e.altKey || e.metaKey) return;
      const t = e.target as HTMLElement | null;
      if (t && (t.closest("input:not(.st-seek), textarea, select, dialog") || t.isContentEditable)) return;
      const space = e.key === " " && !t?.closest("button, a");
      if (space && film.playing) {
        e.preventDefault();
        this.halt();
        return;
      }
      const next = ["ArrowDown", "ArrowRight", "PageDown"].includes(e.key) || space;
      const prev = ["ArrowUp", "ArrowLeft", "PageUp"].includes(e.key);
      if (next || prev) {
        e.preventDefault();
        touched();
        this.step(next ? 1 : -1);
      } else if (e.key === "Home") {
        e.preventDefault();
        touched();
        this.goto(0);
      } else if (e.key === "End") {
        e.preventDefault();
        touched();
        this.goto(FILM_LEN);
      } else if (e.key === "k" || e.key === "K" || e.key === "p" || e.key === "P") {
        this.toggle();
      }
    };
    // A drag on the picture scrolls the film (a mouse; touch scrolls natively).
    const down = (e: PointerEvent) => {
      if (e.button !== 0 || this.held) return;
      this.drag = { y: e.clientY, moved: false };
      if (e.pointerType === "mouse") stage.setPointerCapture?.(e.pointerId);
    };
    const move = (e: PointerEvent) => {
      const d = this.drag;
      if (!d) return;
      const dy = e.clientY - d.y;
      if (Math.abs(dy) > 6) d.moved = true;
      if (d.moved && e.pointerType === "mouse") {
        touched();
        this.lenis?.scrollTo(this.lenis.targetScroll - dy * 2.2, { immediate: false, lerp: 0.12 });
        this.dir = dy < 0 ? 1 : -1;
        d.y = e.clientY;
      }
    };
    const up = () => {
      this.drag = null;
    };
    window.addEventListener("wheel", wheel, { passive: true });
    window.addEventListener("touchstart", touch, { passive: true });
    window.addEventListener("touchend", touchEnd, { passive: true });
    window.addEventListener("touchcancel", touchEnd, { passive: true });
    window.addEventListener("keydown", key);
    stage.addEventListener("pointerdown", down);
    window.addEventListener("pointermove", move, { passive: true });
    window.addEventListener("pointerup", up);
    this.offs.push(() => {
      window.removeEventListener("wheel", wheel);
      window.removeEventListener("touchstart", touch);
      window.removeEventListener("touchend", touchEnd);
      window.removeEventListener("touchcancel", touchEnd);
      window.removeEventListener("keydown", key);
      stage.removeEventListener("pointerdown", down);
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", up);
    });
  }

  /** The reader has done something: whatever the film was doing by itself is over. */
  touched() {
    if (this.held) return;
    this.lastInput = performance.now();
    this.gliding = this.opening = this.halted = false;
    this.ride = null;
    this.used = true;
    this.stood = this.goal = null;
    if (film.playing) this.pause();
  }

  /**
   * The line on the bar, taken hold of: the page goes where the hand is, and the film after it, on a spring as ever (a
   * little tighter) but with no ceiling, for here the reader says where to, not how fast. (`press`: they have just put a finger
   * on it. Far from where the film is, it cuts there, as it does to a chapter.)
   */
  hold(P: number, press = false) {
    const { lenis } = this;
    if (!lenis || this.held) return;
    this.touched();
    const to = Math.min(FILM_LEN, Math.max(0, P));
    if (Math.abs(to - this.P) > 0.001) this.dir = Math.sign(to - this.P);
    lenis.scrollTo(this.y(to), { immediate: true, force: true });
    this.P = to;
    if (press && Math.abs(to - this.Ps) > 3) {
      this.sp.x = to;
      this.sp.v = 0;
    }
    this.gripped = film.scrub = true;
  }
  /** ...and let go of: it settles as it does after any scroll. */
  free() {
    if (this.gripped) this.lastInput = performance.now();
    this.gripped = false;
  }

  /**
   * The way in is over: the film goes on from it (it is so many seconds `past` its first picture) as if nothing had
   * happened, to its first composed frame. Nothing stops or starts on the seam.
   */
  roll(to: number, past: number, now: number) {
    const { lenis, reel } = this;
    if (!lenis || !reel || !this.held) return;
    this.held = false;
    lenis.start();
    this.ride = new Ride(0, this.whole(to), 1, 0);
    this.off = now - past * 1000;
    this.late.x = this.late.v = 0;
    this.gliding = this.opening = true;
    this.lastInput = now;
  }

  /** The film's track: where it starts on the page, and how tall a screen is. */
  measure() {
    const vw = window.innerWidth;
    // Keep the height steady while a phone's toolbars come and go.
    if (vw !== film.vw || Math.abs(window.innerHeight - film.vh) > 120 || !this.top) film.vh = window.innerHeight;
    film.vw = vw;
    const track = document.querySelector<HTMLElement>(".st-track");
    if (track) {
      const vh = `${film.vh}px`;
      if (track.style.getPropertyValue("--st-vh") !== vh) track.style.setProperty("--st-vh", vh);
      this.top = track.getBoundingClientRect().top + window.scrollY;
    }
  }

  stop() {
    this.offs.forEach((f) => f());
    this.offs = [];
    this.lenis = null;
  }

  private y(P: number) {
    return this.top + P * film.vh;
  }

  /** Once per frame (`now`: the frame's own time, in milliseconds). */
  update(dt: number, now: number) {
    const lenis = this.lenis;
    // (While the page was away, in another tab or held up, no time went by for the film.)
    const lost = this.last ? now - this.last - dt * 1000 : 0;
    this.last = now;
    if (lost > 100) {
      this.lastInput += lost;
      this.off += lost;
      this.until += lost;
      if (this.stood) this.stood.until += lost;
    }
    if (lenis) lenis.raf(now);
    if (this.itself) this.runs(dt, now);
    else this.follows(dt, now);
    this.Ps = this.sp.x;
    const most = capAt(this.Ps);
    const speed = Math.abs(this.sp.v);
    if (film.scrub && !this.gripped && speed <= most && Math.abs(this.P - this.Ps) < 0.35) film.scrub = false;
    this.racing = film.scrub && speed > (this.racing ? 1.1 : 1.6) * most;
    if (this.goal !== null && !this.gliding && Math.abs(this.goal - this.Ps) < 0.01) this.goal = null;
    // The page keeps a short lead on the film: scroll on past it and the page
    // is held there, so the film never has a long way to catch up when you
    // stop (a finger on the screen scrolls natively; the lead is kept after).
    if (lenis && !this.gliding && !film.playing && !this.touching && !film.scrub) {
      const lead = Math.min(1.0, Math.max(0.12, FILM_LEN - 0.7 - this.Ps));
      if (this.P > this.Ps + lead) {
        this.P = this.Ps + lead;
        lenis.scrollTo(this.y(this.P), { immediate: true, force: true });
      } else if (this.P < this.Ps - lead) {
        this.P = this.Ps - lead;
        lenis.scrollTo(this.y(this.P), { immediate: true, force: true });
      }
    }
    this.goes(now);
    film.P = this.P;
    film.Ps = this.Ps;
  }

  /** The film goes where the page is scrolled to, with a weight of its own; and once that rests, to the nearest composed frame. */
  private follows(dt: number, now: number) {
    const { lenis } = this;
    this.P = Math.max(0, ((lenis ? lenis.scroll : window.scrollY) - this.top) / film.vh);
    if (this.settles && !this.halted && lenis && film.started && !this.gliding && !this.touching && !this.gripped && !this.drag?.moved && now - this.lastInput > 1150 && this.P < FILM_LEN - 0.02) {
      // At rest (and nothing holds the picture): settle on the nearest composed frame, biased the way you were going.
      const v = Math.abs(lenis.velocity ?? 0);
      if (v < 0.4) {
        const r = this.nearest(this.P, this.dir);
        if (Math.abs(r - this.P) > 0.004 && Math.abs(r - this.P) < 1.25) {
          this.gliding = true;
          lenis.scrollTo(this.y(r), {
            duration: 0.9 + Math.abs(r - this.P) * 1.2,
            easing: (t: number) => 1 - Math.pow(1 - t, 3),
            onComplete: () => (this.gliding = false),
          });
        }
        this.lastInput = now;
      }
    }

    // It follows no faster than its ceiling; a big jump cuts. (Taken along the line on the bar it neither cuts nor
    // has a ceiling, until it is where the hand is; then that comes down again, gently.)
    const target = Math.min(this.P, FILM_LEN + 0.5);
    if (film.reduced || (!film.scrub && Math.abs(target - this.sp.x) > 2.5)) {
      this.sp.x = target;
      this.sp.v = 0;
    } else if (film.scrub) {
      spring(this.sp, target, PULL, dt);
      this.cap = Math.max(capAt(this.sp.x), Math.abs(this.sp.v));
    } else {
      const x0 = this.sp.x;
      spring(this.sp, target, WEIGHT, dt);
      // (Where the film may run faster or slower, it comes to it gently.)
      this.cap += (capAt(x0) - this.cap) * Math.min(1, dt * 5);
      const vmax = this.cap * (1 - film.wait);
      const dx = this.sp.x - x0;
      if (Math.abs(dx) > vmax * dt) {
        const sg = Math.sign(dx);
        this.sp.x = x0 + sg * vmax * dt;
        this.sp.v = sg * vmax;
      }
    }
  }

  /**
   * "Let go of the wheel." From there on, once it has stood its time on a composed frame and nobody has touched it since,
   * it goes on by itself. (Never for a reader who asked for less motion, or who paused it.)
   */
  private goes(now: number) {
    const at = RESTS.find((r) => Math.abs(r - this.P) < 0.012) ?? -1;
    const free = this.alone && film.started && !film.reduced && !film.playing && !this.paused && !this.held && !this.gliding && !this.touching && !this.gripped && !this.drag;
    if (!free || at < LET_GO || at > FILM_LEN - 0.05 || Math.abs(this.P - this.Ps) > 0.003) {
      this.stood = null;
      return;
    }
    if (this.stood?.at !== at) this.stood = { at, until: now + 1000 * (at === LET_GO ? LETS_GO : dwellAt(at)) };
    if (this.reading) this.stood.until = Math.max(this.stood.until, now + 1000);
    if (now >= this.stood.until) this.play(true);
  }

  /**
   * The composed frame to settle on: the next one the way you were going once
   * you are a fifth of the way there (the home film's rule), else the one you
   * left, so a deliberate scroll is never pulled back.
   */
  private nearest(P: number, dir: number) {
    let a = RESTS[0];
    let b = RESTS[RESTS.length - 1];
    for (const r of RESTS) {
      if (r <= P) a = r;
      if (r >= P) {
        b = r;
        break;
      }
    }
    if (b - a < 1e-6) return a;
    const k = (P - a) / (b - a);
    if (dir > 0) return k > 0.2 ? b : a;
    if (dir < 0) return k < 0.8 ? a : b;
    return k < 0.5 ? a : b;
  }

  /** It stands, and not because anybody holds it: nothing will move until somebody does something. */
  get waits() {
    return !this.held && !this.gliding && !film.playing && Math.abs(this.P - this.Ps) < 0.002;
  }

  /** Step to the next / previous composed frame. */
  step(dir: 1 | -1) {
    const P = this.P;
    let to = dir > 0 ? FILM_LEN : 0;
    if (dir > 0) {
      for (const r of RESTS) if (r > P + 0.05) {
        to = r;
        break;
      }
    } else {
      for (let i = RESTS.length - 1; i >= 0; i--)
        if (RESTS[i] < P - 0.05) {
          to = RESTS[i];
          break;
        }
    }
    this.dir = dir;
    this.goto(to);
  }

  /** Land on P at once (look-dev, and the far jumps). */
  jump(P: number) {
    this.lenis?.scrollTo(this.y(P), { immediate: true, force: true });
    this.sp.x = P;
    this.sp.v = 0;
    this.P = this.Ps = P;
    this.halted = this.gliding = this.opening = this.gripped = film.scrub = false;
    this.ride = this.goal = null;
    this.lastInput = performance.now();
    if (film.playing) this.rests(this.lastInput + TAKES);
  }

  goto(P: number) {
    this.pause();
    this.halted = this.opening = this.gripped = film.scrub = false;
    this.ride = null;
    const lenis = this.lenis;
    if (!lenis) return;
    this.goal = P;
    const d = Math.abs(P - this.P);
    this.gliding = true;
    if (d > 3) {
      // Far: cut there (the film lands on the new frame at once).
      lenis.scrollTo(this.y(P), { immediate: true, force: true });
      this.gliding = false;
    } else
      lenis.scrollTo(this.y(P), {
        duration: Math.min(3.2, 0.9 + d * 1.1),
        easing: (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2),
        force: true,
        onComplete: () => (this.gliding = false),
      });
    this.lastInput = performance.now();
  }

  /* ---- playing like a film -------------------------------------------------- */

  /** (`itself`: nobody asked, it has stood long enough. Out of the open hands it comes a little more gently still.) */
  play(itself = false) {
    if (!this.lenis || film.playing) return;
    if (this.P >= FILM_LEN - 0.05) this.jump(0);
    film.playing = this.used = true;
    this.halted = this.gripped = film.scrub = false;
    this.stood = this.goal = null;
    if (!itself) this.paused = false;
    // (Asked to play while it opens: it opens, and goes on from there.)
    if (!this.ride) {
      this.rests(performance.now() + (itself ? 0 : TAKES));
      if (itself && Math.abs(this.P - LET_GO) < 0.02) this.sets = GENTLY;
    }
    events.emit("playing", true);
  }
  pause() {
    if (!film.playing) return;
    film.playing = false;
    // (Stopped on its way: the page is as far ahead as the film still runs.)
    this.ride = null;
    this.gliding = this.opening = false;
    this.lastInput = performance.now();
    events.emit("playing", false);
  }
  /** The reader's own pause. (On a composed frame it is the same as any rest.) */
  halt() {
    if (!film.playing) return;
    // (It is coming to rest already: it does.)
    const lands = this.ride?.landing(this.last - this.off) ? this.ride : null;
    this.pause();
    this.paused = true;
    this.halted = !lands && !RESTS.some((r) => Math.abs(r - this.P) < 0.02);
    if (lands) {
      this.ride = lands;
      this.gliding = this.opening = true;
    }
  }
  toggle() {
    if (film.playing) this.halt();
    else this.play();
  }

  /** A place in the scroll as a second of film: that of the nearest drawn picture (of the composed frame, if it is at one). */
  private whole(P: number): number {
    const { reel } = this;
    return reel!.time(Math.round(reel!.frame(reel!.t(RESTS.find((r) => Math.abs(r - P) < 0.012) ?? P))));
  }

  /** By itself from here on: it stands where the film is about to come to rest, until then. */
  private rests(until: number) {
    const { reel, sp } = this;
    if (!reel) return;
    const x = reel.t(sp.x);
    const v = sp.v * reel.pace(sp.x);
    // (As far as it still runs; not all the way to a page that is far ahead.)
    const runs = (2 * v) / WEIGHT;
    const page = reel.t(this.P);
    this.here = this.whole(Math.abs(page - x) < Math.abs(runs) + 0.05 ? this.P : reel.P(x + runs));
    this.late.x = x - this.here;
    this.late.v = v;
    this.ride = null;
    this.until = until;
    this.sets = ENDS;
  }

  /** By itself: the film runs in its own time, and the page goes with it. */
  private runs(dt: number, now: number) {
    const { reel, lenis, beat, late } = this;
    if (!reel || !lenis) return;
    if (!this.ride && now >= this.until) {
      const P = reel.P(this.here);
      if (P >= FILM_LEN - 0.02) return this.pause();
      const to = RESTS.find((r) => r > P + 0.02) ?? FILM_LEN;
      this.ride = new Ride(this.here, this.whole(to), paceFrom(P), this.sets);
      this.off = now;
      this.sets = ENDS;
    }
    let t = this.here;
    let v = 0;
    let to = t;
    const { ride } = this;
    if (ride) {
      // (The picture is waiting for footage: so does the ride. And it keeps to the screen's beat.)
      const was = now - dt * 1000 - this.off;
      this.off += dt * 1000 * (film.wait - beat!.trim(ride.steady(was) ? reel.frame(ride.at(was)) : null, ride.pace));
      const ms = now - this.off;
      t = ride.at(ms);
      v = ride.speed(ms);
      to = ride.to;
      if (ms >= ride.ms) {
        this.ride = null;
        this.here = to;
        this.until = now + dwellAt(reel.P(to)) * 1000;
        if (!film.playing) {
          this.gliding = this.opening = false;
          this.lastInput = now;
        }
      }
    }
    spring(late, 0, WEIGHT, dt);
    const x = t + late.x;
    v += late.v;
    this.sp.x = reel.P(x);
    this.sp.v = v / (reel.pace(this.sp.x) || 1);
    this.cap = Math.max(capAt(this.sp.x), Math.abs(this.sp.v));
    // The page goes a little ahead, as far as the film would still run if it were stopped now.
    this.P = reel.P(Math.min(to, x + (2 * v) / WEIGHT));
    lenis.scrollTo(this.y(this.P), { immediate: true, force: true });
  }
}
