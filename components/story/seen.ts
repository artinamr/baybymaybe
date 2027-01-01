/**
 * WHETHER ANYBODY SEES THE PAGE. One that was opened behind another, or that lies in a pocket while it loads, draws
 * nothing, its timers hardly run, and what it has asked for may never come: the line goes when the phone does. That is
 * nobody's failure. So nothing that happens then ends anything: patience is counted while the page is seen, and what came
 * to nothing meanwhile is asked for again as soon as somebody looks.
 */
const here = typeof document !== "undefined";
let gone = false;
let is = !here || !document.hidden;
let times = is ? 0 : 1;
let since = -Infinity;
const told = new Set<(yes: boolean) => void>();

function look() {
  const now = !document.hidden && !gone;
  if (now === is) return;
  is = now;
  if (now) since = performance.now();
  else times++;
  for (const tell of [...told]) tell(now);
}
if (here) {
  const left = (yes: boolean) => () => {
    gone = yes;
    look();
  };
  document.addEventListener("visibilitychange", look);
  // (Left for another page, and come back to with the browser's own button; put to sleep, and woken.)
  window.addEventListener("pagehide", left(true));
  window.addEventListener("pageshow", left(false));
  document.addEventListener("freeze", left(true));
  document.addEventListener("resume", left(false));
}

/** Nobody sees it at the moment. */
export const unseen = () => !is;
/** How often it has been put away so far (opened behind another page: once). */
export const putAway = () => times;
/** It was seen again only just now: the line may not be awake yet. */
export const lately = () => performance.now() - since < 3000;

/** `tell` is told whenever it is put away (false) or seen again (true); the answer ends that. */
export function onSeen(tell: (yes: boolean) => void): () => void {
  told.add(tell);
  return () => void told.delete(tell);
}

/** Done after so many seconds in which it was seen (none: as soon as it is), or when it is called off. */
export function seenFor(seconds: number, signal?: AbortSignal): Promise<void> {
  return new Promise((done) => {
    let n = 0;
    let beat: ReturnType<typeof setInterval> | undefined;
    const over = () => {
      clearInterval(beat);
      off();
      signal?.removeEventListener("abort", over);
      done();
    };
    const off = onSeen((yes) => yes && !seconds && over());
    if (signal?.aborted || (is && !seconds)) return over();
    signal?.addEventListener("abort", over);
    if (seconds) beat = setInterval(() => is && ++n >= seconds && over(), 1000);
  });
}

/** A file that didn't come, and the page was put away while it was on its way: that says nothing about the file. */
export class Unseen extends Error {}
/** The answer is that there is no such thing: to ask again is no use. */
export class NotThere extends Error {}

/**
 * What the film can't do without: asked for until it comes, or until somebody has waited for it for so long (`most`
 * seconds, in which the page was seen).
 */
export async function patient<T>(get: () => Promise<T>, signal: AbortSignal, most: number): Promise<T> {
  const enough = new AbortController();
  let waited = false;
  void seenFor(most, enough.signal).then(() => (waited = true));
  try {
    for (let n = 0; ; n++) {
      try {
        return await get();
      } catch (e) {
        if (signal.aborted || (is && !(e instanceof Unseen) && (waited || e instanceof NotThere))) throw e;
        // (At once, if it is seen again; and while it is, a little later each time.)
        if (!is) await seenFor(0, signal);
        else if (!(e instanceof Unseen)) await new Promise((r) => setTimeout(r, Math.min(3000, 500 * 2 ** n)));
      }
    }
  } finally {
    enough.abort();
  }
}
