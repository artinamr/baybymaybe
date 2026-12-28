/**
 * THE STORY'S SHARED STATE: plain mutable objects (never React state per
 * frame), written by their owners and read anywhere. The page's own client
 * code (StoryFilm: the door, the controls) owns `ui`; the film's lazily loaded
 * chunk owns `film` and fills in `cmd` once it is running.
 */

export const film = {
  /** The scroll's film clock (screens of scroll) and the smoothed one everything draws from. */
  P: 0,
  Ps: 0,
  /** Viewport (stable: a phone's toolbars hiding don't change it). */
  vw: 1440,
  vh: 900,
  /** 0..1 how ready the film is (its script, the first stretch of footage, the decoder). */
  progress: 0,
  ready: false,
  /** Nothing here can play it: the page shows the transcript instead. */
  failed: false,
  /** The door was passed (the film runs, the page scrolls). */
  started: false,
  playing: false,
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

/** The film's description, asked for as soon as the page's scripts run (film/reel.ts takes it from here). */
export const early: { reel: Promise<Response> | null } = { reel: null };

type Handler = (v?: unknown) => void;
const handlers = new Map<string, Set<Handler>>();

/** Discrete events between the page and the film ("ready", "start", "playing", "sound", "chapter", "count"). */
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

/** The audio context, made inside the click that asked for sound (browsers only allow it there). */
export const audio: { ctx: AudioContext | null } = { ctx: null };

export function unlockAudio(): AudioContext | null {
  try {
    if (!audio.ctx) {
      const AC = window.AudioContext || (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
      if (!AC) return null;
      audio.ctx = new AC({ latencyHint: "interactive" });
    }
    if (audio.ctx.state === "suspended") void audio.ctx.resume();
    return audio.ctx;
  } catch {
    return null;
  }
}
