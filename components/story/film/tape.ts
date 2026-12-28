import { BASE, type FilmDoc } from "./reel";

/**
 * THE TAPE: for browsers that can only play a video. The same film as one
 * plain MP4 with a key frame every half second, made to follow the film's
 * clock: played at whatever speed the clock runs while it runs forward, and
 * placed frame by frame when it runs back, jumps or stands still.
 */
export class Tape {
  readonly el: HTMLVideoElement;
  private seeking = false;
  private seekAt = 0;
  private want = 0;
  private fps: number;
  /** The system won't let it play (a phone saving its battery): it is only ever sought through. */
  private barred = false;
  /** The film time of the picture it shows. */
  shown = 0;
  /** A new picture since it was last asked. */
  fresh = false;

  constructor(doc: FilmDoc) {
    this.fps = doc.fps;
    const v = (this.el = document.createElement("video"));
    v.muted = true;
    v.playsInline = true;
    v.preload = "auto";
    v.disablePictureInPicture = true;
    v.setAttribute("aria-hidden", "true");
    v.tabIndex = -1;
    v.src = BASE + doc.tape!.file;
    v.addEventListener("seeked", () => {
      this.seeking = false;
      this.fresh = true;
      this.shown = v.currentTime;
    });
    const each = (_: number, m?: { mediaTime: number }) => {
      this.fresh = true;
      this.shown = m?.mediaTime ?? v.currentTime;
      v.requestVideoFrameCallback?.(each);
    };
    v.requestVideoFrameCallback?.(each);
  }

  /** The first pictures are in (or it can't be played at all). */
  ready(): Promise<void> {
    const v = this.el;
    return new Promise((ok, no) => {
      if (v.readyState >= 3) return ok();
      v.addEventListener("canplay", () => ok(), { once: true });
      v.addEventListener("error", () => no(new Error("the video can't be played")), { once: true });
      v.load();
    });
  }

  /** Once a frame: the film time wanted, and how fast it runs (seconds of film a second). */
  follow(t: number, speed: number, now: number) {
    const v = this.el;
    this.want = t;
    const off = t - v.currentTime;
    // (Half a frame in, so rounding never lands on the one before.)
    const at = Math.max(0, t + 0.5 / this.fps);
    if (!this.barred && speed > 0.12 && off > -0.12 && off < 0.6) {
      const rate = Math.min(4, Math.max(0.1, speed + off * 3));
      if (Math.abs(v.playbackRate - rate) > 0.04) v.playbackRate = rate;
      if (v.paused) void v.play().catch((e: DOMException) => (this.barred ||= e.name === "NotAllowedError"));
    } else {
      if (!v.paused) v.pause();
      if (Math.abs(off) > 0.6 / this.fps && (!this.seeking || now - this.seekAt > 600)) {
        this.seeking = true;
        this.seekAt = now;
        v.currentTime = at;
      }
    }
    if (!v.requestVideoFrameCallback && !this.seeking && !v.paused) {
      this.fresh = true;
      this.shown = v.currentTime;
    }
  }

  /** How far it lags (seconds): the clock waits for it. */
  get lag() {
    return Math.abs(this.want - this.shown);
  }
  stop() {
    if (!this.el.paused) this.el.pause();
  }
  close() {
    this.stop();
    this.el.removeAttribute("src");
    this.el.load();
    this.el.remove();
  }
}
