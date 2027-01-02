/**
 * THE STORY'S SHARED STATE: plain mutable objects (never React state per
 * frame), written by their owners and read anywhere. The page's own client
 * code (StoryFilm: the door, the controls) owns `ui`; the film's lazily loaded
 * chunk owns `film` and fills in `cmd` once it is running.
 */

import { FILM } from "./where";

export const film = {
  /** The scroll's film clock (screens of scroll) and the smoothed one everything draws from. */
  P: 0,
  Ps: 0,
  /** Viewport (stable: a phone's toolbars hiding don't change it). */
  vw: 1440,
  vh: 900,
  /** How tall the window is right now (`vh` stays as it is while a phone's toolbars come and go). */
  wh: 900,
  /** 0..1 how ready the film is (its script, the first stretch of footage, the decoder). */
  progress: 0,
  ready: false,
  /** Nothing here can play it: the page shows the transcript instead. */
  failed: false,
  /** The door was passed (the film runs, the page scrolls). */
  started: false,
  /** The reader would rather read it: the film stays behind its door. */
  reading: false,
  playing: false,
  /** The line on the bar is in the reader's hand, or the film still on its way to where they let go of it: no ceiling to its speed. */
  scrub: false,
  /** How much the picture holds the clock back (0: not at all, 1: it stands), while footage is on its way. */
  wait: 0,
  /** Sound wanted (the door's choice, the toggle). */
  sound: false,
  /** Counters (the film's own customers). */
  lost: { website: 0, inbox: 0, admin: 0, followup: 0 },
  kept: 0,
  reduced: false,
};

/** What the page asks of the film; the film sets these when it starts. */
export const cmd: {
  play: () => void;
  pause: () => void;
  toggle: () => void;
  next: () => void;
  prev: () => void;
  goto: (P: number) => void;
  sound: (on: boolean) => void;
} = {
  play: () => {},
  pause: () => {},
  toggle: () => {},
  next: () => {},
  prev: () => {},
  goto: () => {},
  sound: () => {},
};

/** A request that was made before anybody was there to read it. */
export type Begun = { answer: Promise<Response>; stop: AbortController };
/** The film's description is asked for (it is checked with the server every time: it names the current film's files). */
export function askReel(): Begun {
  const stop = new AbortController();
  const answer = fetch(`${FILM}film.json`, { cache: "no-cache", signal: stop.signal });
  // (Whoever reads it hears of it.)
  answer.catch(() => {});
  return { answer, stop };
}
/** ...as soon as the page's scripts run (film/reel.ts takes it from here). */
export const early: { reel: Begun | null } = { reel: null };

type Handler = (v?: unknown) => void;
const handlers = new Map<string, Set<Handler>>();

/** Discrete events between the page and the film ("ready", "near" the door's button, "start", "in": the way in is over, "playing", "sound", "chapter", "count"). */
export const events = {
  on(type: string, fn: Handler): () => void {
    let s = handlers.get(type);
    if (!s) handlers.set(type, (s = new Set()));
    s.add(fn);
    return () => s!.delete(fn);
  },
  emit(type: string, v?: unknown) {
    handlers.get(type)?.forEach((fn) => fn(v));
  },
};

/** The audio context: made behind the door, asleep, or in the click that asks for sound (which is what may wake it). */
export const audio: { ctx: AudioContext | null } = { ctx: null };

function context(): AudioContext | null {
  if (audio.ctx) return audio.ctx;
  const AC = window.AudioContext || (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
  return AC ? (audio.ctx = new AC({ latencyHint: "interactive" })) : null;
}

/**
 * An iPhone whose ring switch is off plays nothing that is made on a page (WebKit, bug 237322), and the button would say that
 * the sound is on: unless the page says that it is meant to be heard, as a film's is. So it says that, while it is on. (No
 * longer: it stops whatever else is playing there.)
 */
export function audible(yes: boolean) {
  try {
    const session = (navigator as Navigator & { audioSession?: { type: string } }).audioSession;
    const type = yes ? "playback" : "auto";
    if (session && session.type !== type) session.type = type;
  } catch {
    /* then it stays as it is */
  }
}

/** In a click: sound. (Whatever has stopped it: it was asleep behind the door; a call has "interrupted" it, as iOS says.) */
export function unlockAudio(): AudioContext | null {
  try {
    const ctx = context();
    if (!ctx) return null;
    audible(true);
    void ctx.resume().catch(() => {});
    return ctx;
  } catch {
    return null;
  }
}

/**
 * Behind the door. The first context of a page opens the way to the loudspeaker, and some browsers hold the page up
 * for it, a quarter of a second or more: right in the click that starts the film. A blink of silence, loaded and never
 * played, opens it beforehand and beside the page.
 */
export async function openAudio(): Promise<void> {
  try {
    if (audio.ctx) return;
    const hush = new Audio(`data:audio/wav;base64,UklGRmQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YUAAAACA${"gICA".repeat(21)}`);
    hush.preload = "auto";
    await new Promise<void>((done) => {
      hush.oncanplaythrough = hush.onerror = () => done();
      setTimeout(done, 900);
      hush.load();
    });
    // (It says so a little before the way is open; whoever asks then waits with the whole page, a tenth of a second.)
    await new Promise((on) => setTimeout(on, 350));
  } catch {
    /* then the context opens it itself */
  }
}
/** ...and then the context, which stays asleep until a click wants it. (To make it takes a frame or two.) */
export function sleepingAudio(): AudioContext | null {
  try {
    const ctx = context();
    void ctx?.suspend().catch(() => {});
    return ctx;
  } catch {
    return null;
  }
}
