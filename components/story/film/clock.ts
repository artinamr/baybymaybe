import Lenis from "lenis";
import { ENDS, FILM_LEN, LETS_GO, LET_GO, RESTS, STANDS, capAt, dwellAt, paceFrom } from "../timeline";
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
/** So long after the reader's last touch it settles on a composed frame; and so long on the open hands (milliseconds). */
const SETTLES = 1150;
const SOON = 650;
/** The longest a frame may take and still go by whole for the film (seconds): on a slow machine it leaves pictures out, it isn't slower. */
export const SLOWEST = 0.1;
/** Longer than this between two frames, and the page was away (milliseconds). Less is a slow machine. */
const AWAY = 1000;
/** The browser has moved the page so far in one frame (screens), and no finger is on it: it was sent there, and the film cuts. */
const LEAPS = 0.6;
/** Sent somewhere, it is all but there from here on (screens): a key that is still held down sends it on. */
const NEARLY = 0.3;
/**
 * Which way the reader goes is the way of the last movement that is one: a finger trembles as it is lifted. So far it has to
 * go (screens). And so far off the composed frame it stood on, it is on its way to the next: a thumb's width.
 */
const TURNS = 0.025;
const LEAVES = 0.04;
/** So long after its last movement a page thrown by a finger has run out (milliseconds); and one the browser took somewhere by itself has got there. */
const RUNS_OUT = 300;
const THERE = 100;

/** The page's controls. What a finger does on one of them is between the two of them. */
const CONTROL = "a, button, input, .st-prog";
/** What scrolls by itself while the wheel is over it: a message that is longer than its field. */
const SCROLLS = (e: HTMLElement) => e instanceof HTMLTextAreaElement && e.scrollHeight > e.clientHeight + 1;
/** What lies past the film; and the ways back to the top of the page that the foot of it offers (SiteFooter, Signature). */
const PAST = ".st-end, #transcript, .site-foot";
const TOP = ".sf-bar-top, .sf-sig-mark";

/** The keys for the very top and the very end of a page: Ctrl with Home or End; on a Mac, Cmd with an arrow. (Elsewhere that key is the system's.) */
function far(e: KeyboardEvent): string | null {
  if (e.altKey || e.shiftKey || e.ctrlKey === e.metaKey) return null;
  if (e.ctrlKey) return e.key === "Home" || e.key === "End" ? e.key : null;
  return (/^(Mac|iP)/.test(navigator.platform) && { ArrowUp: "Home", ArrowDown: "End" }[e.key]) || null;
}

/**
 * THE FILM'S CLOCK. The page scrolls (Lenis smooths the wheel); P is how many
 * screens down the film's track you are, and the film runs on Ps, which
 * follows P with a little weight of its own, so a flick of the wheel is a
 * glide, never a jolt. The film has a ceiling speed (timeline.ts capAt): a
 * hard flick runs it briskly, never past what can be seen, and the page is
 * kept no more than a short lead ahead of the film, so when you stop, the
 * film coasts a moment and stops too (you steer it; it keeps its pace).
 * Rest a moment and it settles on a composed frame:
 * the next one the way you were going, however short your stroke was, never
 * the one you have just left. Press play and it runs like a film, in
 * its own time (ride.ts: a second of it in a second, on the screen's own beat):
 * it travels from one composed frame to the next and holds on each long
 * enough to read; press pause and it stands on the very picture you stopped it
 * at. The arrow keys, space and page keys step between frames (while it plays,
 * space is pause); a drag on the picture scrolls it, and the line on the bar can
 * be taken anywhere, as a scrollbar can (seek.ts). Any input of yours stops the
 * playing. (A tap on one of the page's controls is no such input: that control says
 * itself what is to happen.)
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
  /** When the reader last had a hand in it. (`lastInput` also counts what the film did by itself.) */
  private hands = -1e9;
  private dir = 1;
  /** ...how far that has come; and the composed frame it last stood on. */
  private turn = 0;
  private left: number | null = null;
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
  /** There is nothing here but fingers: no wheel, no mouse. */
  private bare = false;
  /** A finger has thrown the page, and it may still be running from that; when the page last moved. */
  private thrown = false;
  private stirred = -1e9;
  /** The browser is gliding somewhere with it, all by itself. */
  private carried = false;
  /** Sent back into the film from what lies past it, and the focus is still there. */
  private comes = false;
  private offs: (() => void)[] = [];
  private top = 0;
  /** Past the film: what stands at the top of the window, how far down the page it was, and how tall; looked up now and then. */
  private mark: { el: Element; y: number; h: number; at: number } | null = null;
  /** The window's size is known; and when the window was last come back to. */
  private measured = false;
  private woken = -1e9;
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

  /** What the reader has made of it so far; taken over by the clock of a film that had to be made anew (run.ts, `fail`). */
  get mood() {
    return { used: this.used, halted: this.halted, paused: this.paused };
  }
  take(mood: Clock["mood"]) {
    Object.assign(this, mood);
  }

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
    const lenis = (this.lenis = new Lenis({ lerp: 0.09, wheelMultiplier: 0.85, smoothWheel: true, syncTouch: false, autoRaf: false, prevent: SCROLLS }));
    lenis.stop();
    this.measure();
    this.bare = matchMedia("(hover: none) and (pointer: coarse)").matches;
    const resize = () => this.resized();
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
    // A finger on a control is for that. (Taken for a hand on the film it would pause it before the tap on "Pause" has come to
    // be a click, and the click would play it again.) If it goes on to scroll the page after all, the browser takes it away
    // from the control (`cancel`).
    let elsewhere = false;
    const hand = () => {
      elsewhere = false;
      this.touching = this.thrown = true;
      touched();
    };
    const touch = (e: TouchEvent) => {
      if (e.target instanceof Element && e.target.closest(CONTROL)) elsewhere = true;
      else hand();
    };
    const touchEnd = (e: TouchEvent) => {
      elsewhere = false;
      if (!this.touching) return;
      this.touching = e.touches.length > 0;
      this.hands = this.lastInput = performance.now();
    };
    const key = (e: KeyboardEvent) => {
      // (With another key held down they are the browser's: back, find, print. Only its own ways to the very top and the very
      // end are the film's too: it would glide there, and the film holds a page that runs ahead of it.)
      const ends = far(e);
      if (!film.started || this.held || (!ends && (e.ctrlKey || e.altKey || e.metaKey))) return;
      const k = ends ?? e.key;
      const t = e.target as HTMLElement | null;
      if (t && (t.closest("input:not(.st-seek), textarea, select, dialog") || t.isContentEditable)) return;
      const space = k === " " && !t?.closest("button, a");
      const next = ["ArrowDown", "ArrowRight", "PageDown"].includes(k) || (space && !e.shiftKey);
      const prev = ["ArrowUp", "ArrowLeft", "PageUp"].includes(k) || (space && e.shiftKey);
      // Where the film ends the page goes on, and is any page: what leads down it is the browser's. (The way to the start is not.)
      const over = this.P > FILM_LEN + 0.2 || ((next || k === "End") && (this.goal ?? this.P) > FILM_LEN - 0.02);
      if (over && k !== "Home") return;
      if (space && film.playing) {
        e.preventDefault();
        this.halt();
        return;
      }
      if (next || prev) {
        e.preventDefault();
        if (!(e.repeat && this.sent)) this.step(next ? 1 : -1);
      } else if (k === "Home") {
        e.preventDefault();
        touched();
        this.goto(0);
      } else if (k === "End") {
        e.preventDefault();
        touched();
        this.goto(FILM_LEN);
      } else if (k === "k" || k === "K" || k === "p" || k === "P") {
        this.toggle();
      }
    };
    // A drag on the picture scrolls the film. (A mouse's: under a finger, or a pen, the browser scrolls by itself, and takes the
    // pointer away for it.)
    const down = (e: PointerEvent) => {
      if (e.button !== 0 || e.pointerType !== "mouse" || this.held) return;
      this.drag = { y: e.clientY, moved: false };
      stage.setPointerCapture?.(e.pointerId);
    };
    const move = (e: PointerEvent) => {
      const d = this.drag;
      if (!d || e.pointerType !== "mouse") return;
      // (Let go of where nobody could hear it.)
      if (!(e.buttons & 1)) return up();
      const dy = e.clientY - d.y;
      if (Math.abs(dy) > 6) d.moved = true;
      if (d.moved && dy) {
        touched();
        // (It adds up: the page goes as far as the hand does, whatever it has still to go.)
        this.lenis?.scrollTo(this.lenis.targetScroll - dy * 2.2, { programmatic: false, lerp: 0.12 });
        d.y = e.clientY;
      }
    };
    const up = () => {
      this.drag = null;
    };
    const cancel = (e: PointerEvent) => {
      up();
      if (elsewhere && e.pointerType !== "mouse") hand();
    };
    // The browser is about to take the page somewhere itself: to where a link in it leads, to what the Tab key has found.
    // (Whoever comes back to the window finds the focus where they left it: that is not going anywhere.)
    const link = (e: MouseEvent) => {
      if (!(e.target instanceof Element)) return;
      if (e.target.closest("a[href^='#']")) return this.yields();
      if (!e.target.closest(TOP)) return;
      // (The foot of the page would glide to its top, as it does on every other page. Here all of the film lies on the way,
      // and holds a page that runs ahead of it: the film cuts to its start instead, as it does to anywhere far.)
      e.preventDefault();
      e.stopPropagation();
      touched();
      this.goto(0);
    };
    const focus = (e: FocusEvent) => {
      if (performance.now() - this.woken > 100 && e.target instanceof Element && e.target.closest(PAST)) this.yields();
    };
    const woke = () => {
      this.woken = performance.now();
    };
    window.addEventListener("wheel", touched, { passive: true });
    window.addEventListener("touchstart", touch, { passive: true });
    window.addEventListener("touchend", touchEnd, { passive: true });
    window.addEventListener("touchcancel", touchEnd, { passive: true });
    window.addEventListener("keydown", key);
    stage.addEventListener("pointerdown", down);
    window.addEventListener("pointermove", move, { passive: true });
    window.addEventListener("pointerup", up);
    window.addEventListener("pointercancel", cancel);
    window.addEventListener("click", link, true);
    window.addEventListener("focusin", focus);
    window.addEventListener("focus", woke);
    this.offs.push(() => {
      window.removeEventListener("wheel", touched);
      window.removeEventListener("touchstart", touch);
      window.removeEventListener("touchend", touchEnd);
      window.removeEventListener("touchcancel", touchEnd);
      window.removeEventListener("keydown", key);
      stage.removeEventListener("pointerdown", down);
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", up);
      window.removeEventListener("pointercancel", cancel);
      window.removeEventListener("click", link, true);
      window.removeEventListener("focusin", focus);
      window.removeEventListener("focus", woke);
    });
  }

  /** The reader has done something: whatever the film was doing by itself is over. */
  touched() {
    if (this.held) return;
    this.hands = this.lastInput = performance.now();
    this.gliding = this.opening = this.halted = this.carried = false;
    this.ride = null;
    this.used = true;
    this.stood = this.goal = null;
    if (film.playing) this.pause();
  }
  /** The browser moves the page now. (Whatever still moves it here would bring it back.) */
  private yields() {
    if (this.held) return;
    this.touched();
    this.lenis?.stop();
    this.lenis?.start();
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
    lenis.scrollTo(this.y(to), { immediate: true, force: true });
    this.P = to;
    this.heads();
    if (press && Math.abs(to - this.Ps) > 3) {
      this.sp.x = to;
      this.sp.v = 0;
    }
    this.gripped = film.scrub = true;
  }
  /** ...and let go of: it settles as it does after any scroll. */
  free() {
    if (this.gripped) this.hands = this.lastInput = performance.now();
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
  private measure() {
    const vw = window.innerWidth;
    // Keep the height steady while a phone's toolbars come and go.
    if (!this.measured || vw !== film.vw || Math.abs(window.innerHeight - film.vh) > 120) film.vh = window.innerHeight;
    this.measured = true;
    film.vw = vw;
    film.wh = window.innerHeight;
    const track = document.querySelector<HTMLElement>(".st-track");
    if (track) {
      const vh = `${film.vh}px`;
      if (track.style.getPropertyValue("--st-vh") !== vh) track.style.setProperty("--st-vh", vh);
      this.top = track.getBoundingClientRect().top + window.scrollY;
    }
  }
  /** The window has another size: the film stays where it is; past its end, what stands at the top of the window does. */
  private resized() {
    const { lenis, P, mark } = this;
    const was = film.vh;
    const from = lenis?.scroll ?? 0;
    this.measure();
    if (!lenis || !film.started) return;
    let to = this.y(P);
    if (mark) {
      const r = mark.el.getBoundingClientRect();
      const y = r.top + window.scrollY;
      // (Its first line stays where it is; or the line that is being read, if the first is out of sight.)
      const read = Math.max(0, from - mark.y);
      to = from + y - mark.y + (mark.h > 0 ? read * (r.height / mark.h - 1) : 0);
      if (Math.abs(to - from) < 1) return;
      this.mark = null;
    } else if (film.vh === was) return;
    lenis.resize();
    lenis.scrollTo(to, { immediate: true, force: true });
    if (!this.gliding || this.itself) return;
    // (On its way: it goes on from here.)
    this.gliding = false;
    if (this.goal !== null) this.goto(this.goal);
  }
  /** What stands at the top of the window, under the bar: the first thing there that is not taller than what one sees. (Twice a second.) */
  private marks(now: number) {
    if (this.P < FILM_LEN + 0.5) this.mark = null;
    else if (!this.mark || now - this.mark.at > 500) {
      let el: Element | null = null;
      for (let k = 0; k < 4; k++) {
        const e = document.elementFromPoint(window.innerWidth / 2, 120 + k * 60);
        el ??= e;
        if (e && e.getBoundingClientRect().height < window.innerHeight * 0.7) {
          el = e;
          break;
        }
      }
      const r = el?.getBoundingClientRect();
      this.mark = el && r ? { el, y: r.top + window.scrollY, h: r.height, at: now } : null;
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
    // (While the page was away, in another tab, no time went by for the film.)
    const lost = this.last ? now - this.last - dt * 1000 : 0;
    this.last = now;
    // (A film on its way goes on from where it was, if it was held up. How long it stands goes by the reader's own clock.)
    if (lost > 100) this.off += lost;
    if (lost > AWAY) {
      this.lastInput += lost;
      this.until += lost;
      if (this.stood) this.stood.until += lost;
    }
    // (The browser has taken the page somewhere: a link, the focus, a script. Lenis may not know: just after it has moved the
    // page itself it doesn't listen. And whatever moves the page here gives way.)
    const taken = !!lenis && film.started && !this.held && !this.touching && !this.gripped && Math.abs(window.scrollY - lenis.scroll) > LEAPS * film.vh;
    if (taken) {
      const to = window.scrollY;
      this.yields();
      lenis!.scrollTo(to, { immediate: true, force: true });
    }
    if (lenis) lenis.raf(now);
    if (this.itself) this.runs(dt, now);
    else this.follows(dt, now, taken);
    this.Ps = this.sp.x;
    const most = capAt(this.Ps);
    const speed = Math.abs(this.sp.v);
    if (film.scrub && !this.gripped && speed <= most && Math.abs(this.P - this.Ps) < 0.35) film.scrub = false;
    this.racing = film.scrub && speed > (this.racing ? 1.1 : 1.6) * most;
    if (this.goal !== null && !this.gliding && Math.abs(this.goal - this.Ps) < 0.01) this.goal = null;
    // The page keeps a short lead on the film: scroll on past it and the page
    // is held there, so the film never has a long way to catch up when you
    // stop (a finger on the screen scrolls natively; the lead is kept after).
    // Sent somewhere the page is there first, and the film comes after. And
    // once the film is over the page is free: the offer, the words, the form.
    if (lenis && !this.gliding && this.goal === null && !film.playing && !this.touching && !film.scrub && this.Ps < FILM_LEN - 0.05) {
      // (A shorter one towards the end, for there the page's last words lie on the film's last picture. On the way back they may go.)
      const ahead = Math.min(1, Math.max(0.12, FILM_LEN - 0.7 - this.Ps));
      const to = Math.min(this.Ps + ahead, Math.max(this.Ps - 1, this.P));
      // (A phone has ways of its own to glide through a page, with no finger on it: a tap on the clock above it leads to its
      // top. Then the page isn't held, and the film is there as soon as it is.)
      if (to !== this.P && this.bare && !this.thrown && lenis.isScrolling === "native") this.carried = true;
      if (to !== this.P && !this.carried) {
        this.P = this.turn = to;
        lenis.scrollTo(this.y(to), { immediate: true, force: true });
      }
    }
    if (this.comes) this.brings();
    this.goes(now);
    this.marks(now);
    film.P = this.P;
    film.Ps = this.Ps;
  }

  /** The film goes where the page is scrolled to, with a weight of its own; and once that rests, to the nearest composed frame. */
  private follows(dt: number, now: number, taken: boolean) {
    const { lenis } = this;
    const was = this.P;
    this.P = Math.max(0, ((lenis ? lenis.scroll : window.scrollY) - this.top) / film.vh);
    this.heads();
    if (this.touching || Math.abs(this.P - was) > 1e-4) this.stirred = now;
    if (now - this.stirred > RUNS_OUT) this.thrown = false;
    // (The browser moves the page as well: under a finger; or all at once.)
    let leapt = (taken || lenis?.isScrolling === "native") && Math.abs(this.P - was) > LEAPS && !this.touching;
    if (this.carried) {
      if (now - this.stirred < THERE) return;
      this.carried = false;
      leapt = true;
    }
    // (Never for a reader who asked for less motion: where they leave it, it stands.)
    if (this.settles && !film.reduced && !this.halted && lenis && film.started && !this.gliding && this.goal === null && !this.touching && !this.gripped && !this.drag?.moved && now - this.lastInput > SOON && this.P < FILM_LEN - 0.02) {
      // At rest (and nothing holds the picture): settle on the nearest composed frame, biased the way you were going.
      // (Sooner on the open hands: there it is waited for that nobody does anything any more.)
      const v = Math.abs(lenis.velocity ?? 0);
      const r = this.nearest(this.P, this.dir);
      if (v < 0.4 && now - this.lastInput > (this.alone && r === LET_GO ? SOON : SETTLES)) {
        // (What is left of the wheel's own way may lead there already.)
        const ends = lenis.isScrolling === "smooth" ? (lenis.targetScroll - this.top) / film.vh : this.P;
        if (Math.abs(r - ends) > 0.004) {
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
    const target = Math.min(this.P, FILM_LEN);
    if (film.reduced || leapt || (!film.scrub && Math.abs(target - this.sp.x) > 2.5)) {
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

  /** Which way the page goes (whoever moves it, and with what). */
  private heads() {
    const by = (this.P - this.turn) * this.dir;
    if (by >= 0) this.turn = this.P;
    else if (by < -TURNS) {
      this.dir = -this.dir;
      this.turn = this.P;
    }
  }

  /**
   * "Let go of the wheel." From there on, once it has stood its time on a composed frame and nobody has touched it since,
   * it goes on by itself. (Never for a reader who asked for less motion, or who paused it.)
   */
  private goes(now: number) {
    const at = RESTS.find((r) => Math.abs(r - this.P) < 0.012) ?? -1;
    if (at >= 0 && !this.touching && Math.abs(this.P - this.Ps) < 0.003) this.left = at;
    const free = this.alone && film.started && !film.reduced && !film.playing && !this.paused && !this.held && !this.gliding && !this.touching && !this.gripped && !this.drag;
    if (!free || at < LET_GO || at > FILM_LEN - 0.05 || Math.abs(this.P - this.Ps) > 0.003) {
      this.stood = null;
      return;
    }
    // (At the open hands its time began when theirs were taken away.)
    if (this.stood?.at !== at) this.stood = { at, until: at === LET_GO ? Math.max(this.hands + 1000 * LETS_GO, now + 1000 * STANDS) : now + 1000 * dwellAt(at) };
    if (this.reading) this.stood.until = Math.max(this.stood.until, now + 1000);
    if (now >= this.stood.until) this.play(true);
  }

  /**
   * The composed frame to settle on: the next one the way you were going. (Come past one on your way by less than a fifth
   * of what lies ahead, and that one is it.) The one you left never pulls you back, once you are off it at all. At the
   * film's end it does: there the page's last words are read, and a little to and fro is no wish to leave them.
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
    const off = (r: number) => r === this.left && r < FILM_LEN && Math.abs(P - r) > LEAVES;
    return dir > 0 ? (k > 0.2 || off(a) ? b : a) : k < 0.8 || off(b) ? a : b;
  }

  /** It stands, and not because anybody holds it: nothing will move until somebody does something. */
  get waits() {
    return !this.held && !this.gliding && !film.playing && Math.abs(this.P - this.Ps) < 0.002;
  }

  /** It was sent somewhere, and isn't nearly there yet. */
  get sent() {
    return this.goal !== null && Math.abs(this.goal - this.Ps) > NEARLY;
  }

  /** Step to the next / previous composed frame: from where it was sent, if it is still on its way there (three quick taps are three frames). */
  step(dir: 1 | -1) {
    const P = this.goal ?? this.P;
    this.touched();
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
    this.goto(to);
  }

  /** Land on P at once (look-dev, and the far jumps). */
  jump(P: number) {
    this.lenis?.scrollTo(this.y(P), { immediate: true, force: true });
    this.sp.x = P;
    this.sp.v = 0;
    this.P = this.Ps = this.turn = P;
    this.left = null;
    this.halted = this.gliding = this.opening = this.gripped = film.scrub = false;
    this.ride = this.goal = null;
    this.hands = this.lastInput = performance.now();
    if (film.playing) this.rests(this.lastInput + TAKES);
  }

  goto(P: number) {
    const { lenis } = this;
    if (!lenis || this.held) return;
    this.pause();
    this.halted = this.opening = this.gripped = this.carried = film.scrub = false;
    this.ride = null;
    this.goal = P;
    this.comes = P < FILM_LEN && !!document.activeElement?.closest(PAST);
    const d = Math.abs(P - this.P);
    if (d > 0.01) this.dir = Math.sign(P - this.P);
    this.turn = this.P;
    // (On its way there already: it doesn't set off anew.)
    const runs = this.sp.v * this.dir > 0.1;
    this.gliding = true;
    if (d > 3) {
      // Far: cut there (the film lands on the new frame at once).
      lenis.scrollTo(this.y(P), { immediate: true, force: true });
      this.gliding = false;
    } else
      lenis.scrollTo(this.y(P), {
        duration: Math.min(3.2, 0.9 + d * 1.1),
        easing: runs ? (t: number) => 1 - Math.pow(1 - t, 3) : (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2),
        force: true,
        onComplete: () => (this.gliding = false),
      });
    this.hands = this.lastInput = performance.now();
  }

  /**
   * Sent back into the film from what lies past it (by a button there, by a key), the focus comes along: to the film's
   * controls, as soon as they can be seen again. Left behind on "Watch it again", it would have Space start the film over, and
   * the closing sheet come up opaque, as it does for whoever tabs to it. (Not to the picture: no screen reader is told of that.)
   */
  private brings() {
    const root = document.documentElement;
    if (!document.activeElement?.closest(PAST)) this.comes = false;
    else if (!root.hasAttribute("data-st-last") && !root.hasAttribute("data-st-paper")) document.querySelector<HTMLElement>(".st-hud")?.focus({ preventScroll: true });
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
    this.P = this.turn = reel.P(Math.min(to, x + (2 * v) / WEIGHT));
    this.dir = 1;
    lenis.scrollTo(this.y(this.P), { immediate: true, force: true });
  }
}
