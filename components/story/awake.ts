/**
 * THE SCREEN STAYS ON while the film goes by itself. "Let go of the wheel.", it says, and from there on nobody touches
 * anything for minutes; and what is drawn on a canvas is no video to a phone, which would go dark in the middle of it. So the
 * film asks for the light as long as it runs and is seen, and not a moment longer. (WebKit gives it to a page only once that
 * has asked in a click: StoryFilm.tsx, `begin`.) Where it can't be had, the screen does as it always does.
 */
let lock: WakeLockSentinel | null = null;
let wanted = false;
let asked = false;

export function awake(on: boolean) {
  const now = on && !document.hidden;
  if (now === wanted) return;
  wanted = now;
  if (now) void ask();
  else {
    void lock?.release().catch(() => {});
    lock = null;
  }
}

async function ask() {
  if (asked || lock) return;
  asked = true;
  try {
    const got = await navigator.wakeLock.request("screen");
    // (It came when the film had stopped again: it goes straight back.)
    if (!wanted) void got.release().catch(() => {});
    else {
      lock = got;
      // (The browser takes it back by itself: from a page that isn't seen, or when the battery runs low.)
      got.addEventListener("release", () => {
        if (lock === got) lock = null;
      });
    }
  } catch {
    /* (none here) */
  }
  asked = false;
}
