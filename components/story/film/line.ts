import { NotThere, Unseen, lately, onSeen, putAway, unseen } from "../seen";
import type { Begun } from "../store";
import { FILM } from "../where";

/**
 * THE LINE the film comes down, as it has shown itself: how fast what was
 * asked for came in, and how long a file took to begin. All that goes with the
 * film is fetched through here, so the one measure holds for all of it.
 */
type Pace = { keeps: number; got: number; took: number };

/** Seconds without a byte after which a file is given up... */
const DEAF = 12;
/** ...or sooner, if it was asked for when the page had only just been seen again (that request may be lost with an old line)... */
const LATELY = 6;
/** ...and if the page was put away meanwhile, and is seen again: then it is asked for anew at once. */
const DEAD = 3;

export class Line {
  /** Bytes and the seconds they took, the latest counting most: how it has been these last seconds; how it is now. */
  private long: Pace = { keeps: 2, got: 0, took: 0 };
  private short: Pace = { keeps: 0.4, got: 0, took: 0 };
  /** Files on their way; when their last bytes came; all there ever were. */
  private busy = 0;
  private last = 0;
  private all = 0;
  private heard = performance.now();
  /** Files that came to nothing. What the browser may have kept of them isn't asked again: it would say the same for ever. */
  private bad = new Set<string>();
  /** Seconds from asking for a file to its first byte. */
  lag = 0.4;

  private speed(m: Pace) {
    // (Something is on its way, but nothing comes: that is slow as well.)
    const took = m.took + (this.busy ? Math.max(0, (performance.now() - this.last) / 1000 - 0.3) : 0);
    return took > 0.02 ? m.got / took : m.got ? Infinity : 0;
  }
  /** Bytes a second, as they really came over the last seconds (0: nothing has yet)... */
  get rate() {
    return this.speed(this.long);
  }
  /** ...or come at the moment, where that is less. */
  get least() {
    return Math.min(this.rate, this.speed(this.short));
  }
  /** Seconds since a byte came, however often one was asked for. */
  get silence() {
    return (performance.now() - this.heard) / 1000;
  }
  /** Enough has come to trust those numbers. */
  get sure() {
    return this.all > 400e3 && this.long.took > 0.2;
  }

  private came(bytes: number, asked: number) {
    const now = performance.now();
    const dt = (now - this.last) / 1000;
    this.last = this.heard = now;
    this.all += bytes;
    // (While nobody looks the page may sleep between two pieces: that is no measure of the speed.)
    if (unseen()) return;
    if (asked) {
      this.lag += (Math.min(1, (now - asked) / 1000) - this.lag) * 0.4;
      // (The wait for a file's first byte says nothing about the speed, unless another was coming in meanwhile.)
      if (dt > 0.05) return;
    }
    for (const m of [this.long, this.short]) {
      const k = Math.exp(-dt / m.keeps);
      m.got = m.got * k + bytes;
      m.took = m.took * k + dt;
    }
  }

  /**
   * A file, piece by piece as it comes in. (It throws if that ends early: called off, not there, cut short, silent; `Unseen`
   * if the page was put away meanwhile.) `begun`: it has been asked for already.
   */
  async read(file: string, signal: AbortSignal, urgent: boolean, more: (part: Uint8Array<ArrayBuffer>) => void, begun?: Begun | null) {
    const asked = performance.now();
    if (!this.busy++) this.last = asked;
    const stop = begun?.stop ?? new AbortController();
    const off = () => stop.abort();
    signal.addEventListener("abort", off);
    if (signal.aborted) off();
    // (Seconds of the page's own life, while it is seen: a machine that sleeps hears nothing either.)
    const most = lately() ? LATELY : DEAF;
    let deaf = 0;
    const watch = setInterval(() => !unseen() && ++deaf > most && off(), 1000);
    const away = putAway();
    let heard = asked;
    const back = onSeen((yes) => {
      if (!yes) return;
      this.last = performance.now();
      if (this.last - heard > DEAD * 1000) off();
    });
    try {
      const res = await (begun?.answer ?? fetch(FILM + file, { signal: stop.signal, cache: this.bad.has(file) ? "reload" : "force-cache", priority: urgent ? "high" : "low" } as RequestInit));
      if (res.status === 404 || res.status === 410) throw new NotThere(`${file}: ${res.status}`);
      if (!res.ok || !res.body) throw new Error(`${file}: ${res.status}`);
      const body = res.body.getReader();
      try {
        for (let first = asked; ; first = 0) {
          const { done, value } = await body.read();
          if (done) break;
          deaf = 0;
          heard = performance.now();
          this.came(value.length, first);
          more(value);
        }
      } catch (e) {
        void body.cancel().catch(() => {});
        throw e;
      }
      this.bad.delete(file);
    } catch (e) {
      if (signal.aborted) throw e;
      this.bad.add(file);
      throw unseen() || putAway() !== away ? new Unseen(file) : e;
    } finally {
      clearInterval(watch);
      back();
      signal.removeEventListener("abort", off);
      this.busy--;
    }
  }
  /** All of it came, but it isn't what it should be. */
  spoilt(file: string) {
    this.bad.add(file);
  }
  /** ...or all of it, when nobody is waiting for it. */
  async whole(file: string, signal: AbortSignal, type = "", begun?: Begun | null): Promise<Blob> {
    const parts: Uint8Array<ArrayBuffer>[] = [];
    await this.read(file, signal, false, (p) => parts.push(p), begun);
    return new Blob(parts, { type });
  }
}

/** The kind of picture a file says it is. */
export const kind = (file: string) => `image/${file.slice(file.lastIndexOf(".") + 1)}`;
