import Lenis from "lenis";
import { FILM_LEN, LETS_GO, LET_GO, RESTS, capAt, dwellAt, journey, travelDuration } from "../timeline";
import { events, film } from "../store";
import { spring } from "./ease";

/** How closely the film follows the page; and a hand that pulls it along the line on the bar. */
const WEIGHT = 4.2;
const PULL = 6;

/**
 * THE FILM'S CLOCK. The page scrolls (Lenis smooths the wheel); P is how many
 * screens down the film's track you are, and the film runs on Ps, which
 * follows P with a little weight of its own, so a flick of the wheel is a
 * glide, never a jolt. The film has a ceiling speed (timeline.ts capAt): a
 * hard flick runs it briskly, never past what can be seen, and the page is
 * kept no more than a short lead ahead of the film, so when you stop, the
 * film coasts a moment and stops too (you steer it; it keeps its pace).
 * Rest a moment and it settles on the nearest composed
 * frame (biased the way you were going). Press play and it runs like a film:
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
  private auto: { phase: "hold" | "move"; t0: number; from: number; to: number; dur: number; until: number; ends?: number } | null = null;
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
   * The way in is over: the film goes on from its first picture, at the speed the way in had (`v` screens a
   * second), to its first composed frame, at about its own pace all the way. Nothing stops or starts on the seam.
   */
  roll(to: number, v: number) {
    const lenis = this.lenis;
    if (!lenis || !this.held) return;
    this.held = false;
    lenis.start();
    // (The page a little ahead of the film, as it is whenever the film runs.)
    const from = Math.min(to * 0.5, (2 * v) / WEIGHT);
    lenis.scrollTo(this.y(from), { immediate: true, force: true });
    this.P = from;
    this.sp.x = this.Ps = 0;
    this.sp.v = v;
    const far = to - from;
    const duration = Math.min(12, Math.max(1, (1.1 * far) / v));
    const s = (v * duration) / far;
    this.gliding = this.opening = true;
    lenis.scrollTo(this.y(to), {
      duration,
      easing: (t: number) => s * t * (1 - t) * (1 - t) + t * t * (3 - 2 * t),
      force: true,
      onComplete: () => (this.gliding = this.opening = false),
    });
    this.lastInput = performance.now();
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
      if (this.stood) this.stood.until += lost;
      if (this.auto) {
        this.auto.t0 += lost;
        this.auto.until += lost;
      }
    }
    if (lenis) lenis.raf(now);
    const scrollY = lenis ? lenis.scroll : window.scrollY;
    this.P = Math.max(0, (scrollY - this.top) / film.vh);

    if (film.playing && this.auto) this.play_(now, dt);
    else if (this.settles && !this.halted && !film.playing && lenis && film.started && !this.gliding && !this.touching && !this.gripped && !this.drag?.moved && now - this.lastInput > 1150 && this.P < FILM_LEN - 0.02) {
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

    // The film follows the scroll with weight, no faster than its ceiling; a big jump cuts. (Taken along the line on the
    // bar it neither cuts nor has a ceiling, until it is where the hand is; then that comes down again, gently.)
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
    this.Ps = this.sp.x;
    const most = capAt(this.Ps);
    const speed = Math.abs(this.sp.v);
    if (film.scrub && !this.gripped && speed <= most && Math.abs(target - this.Ps) < 0.35) film.scrub = false;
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
    this.goal = null;
    this.lastInput = performance.now();
  }

  goto(P: number) {
    this.pause();
    this.halted = this.opening = this.gripped = film.scrub = false;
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
    if (this.P >= FILM_LEN - 0.05) this.goto(0);
    film.playing = this.used = true;
    this.halted = false;
    this.stood = this.goal = null;
    if (!itself) this.paused = false;
    const now = performance.now();
    this.auto = { phase: "hold", t0: now, from: this.P, to: this.P, dur: 0, until: now + (itself ? 0 : 600), ends: itself && Math.abs(this.P - LET_GO) < 0.02 ? 1200 : undefined };
    events.emit("playing", true);
  }
  pause() {
    if (!film.playing) return;
    film.playing = false;
    this.auto = null;
    // (Stopped while it still opens: it runs out where it is.)
    if (this.opening) {
      this.gliding = this.opening = false;
      this.lenis?.scrollTo(this.y(this.P), { immediate: true, force: true });
      this.lastInput = performance.now();
    }
    events.emit("playing", false);
  }
  /** The reader's own pause. (On a composed frame it is the same as any rest.) */
  halt() {
    if (!film.playing) return;
    this.pause();
    this.paused = true;
    this.halted = !RESTS.some((r) => Math.abs(r - this.P) < 0.02);
  }
  toggle() {
    if (film.playing) this.halt();
    else this.play();
  }

  private play_(now: number, dt: number) {
    const a = this.auto!;
    const lenis = this.lenis!;
    if (a.phase === "hold") {
      // (Asked to play while it opens: it opens, and plays on from there.)
      if (this.opening) a.until = now + dwellAt(this.P) * 1000;
      if (now < a.until) return;
      let to = FILM_LEN;
      for (const r of RESTS) if (r > this.P + 0.02) {
        to = r;
        break;
      }
      if (this.P >= FILM_LEN - 0.02) {
        this.pause();
        return;
      }
      a.phase = "move";
      a.t0 = now;
      a.from = this.P;
      a.to = to;
      a.dur = travelDuration(this.P, to);
    }
    if (a.phase === "move") {
      // (The picture is waiting for footage: so does the journey.)
      a.t0 += dt * 1000 * film.wait;
      const k = Math.min(1, Math.max(0, (now - a.t0) / a.dur));
      const P = a.from + (a.to - a.from) * journey(k, a.dur, a.ends);
      lenis.scrollTo(this.y(P), { immediate: true, force: true });
      if (k >= 1) {
        a.phase = "hold";
        a.until = now + dwellAt(a.to) * 1000;
        a.ends = undefined;
      }
    }
  }
}

