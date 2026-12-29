import { FILM } from "../where";

/**
 * THE LINE the film comes down, as it has shown itself: how fast what was
 * asked for came in, and how long a file took to begin. All that goes with the
 * film is fetched through here, so the one measure holds for all of it.
 */
type Pace = { keeps: number; got: number; took: number };

export class Line {
  /** Bytes and the seconds they took, the latest counting most: how it has been these last seconds; how it is now. */
  private long: Pace = { keeps: 2, got: 0, took: 0 };
  private short: Pace = { keeps: 0.4, got: 0, took: 0 };
  /** Files on their way; when their last bytes came; all there ever were. */
  private busy = 0;
  private last = 0;
  private all = 0;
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
  /** Enough has come to trust those numbers. */
  get sure() {
    return this.all > 400e3 && this.long.took > 0.2;
  }

  private came(bytes: number, asked: number) {
    const now = performance.now();
    const dt = (now - this.last) / 1000;
    this.last = now;
    this.all += bytes;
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

  /** A file, piece by piece as it comes in. (It throws if that ends early: called off, not there, cut short.) */
  async read(file: string, signal: AbortSignal, urgent: boolean, more: (part: Uint8Array<ArrayBuffer>) => void) {
    const asked = performance.now();
    if (!this.busy++) this.last = asked;
    try {
      const res = await fetch(FILM + file, { signal, cache: "force-cache", priority: urgent ? "high" : "low" } as RequestInit);
      if (!res.ok || !res.body) throw new Error(`${file}: ${res.status}`);
      const body = res.body.getReader();
      try {
        for (let first = asked; ; first = 0) {
          const { done, value } = await body.read();
          if (done) return;
          this.came(value.length, first);
          more(value);
        }
      } catch (e) {
        void body.cancel().catch(() => {});
        throw e;
      }
    } finally {
      this.busy--;
    }
  }
  /** ...or all of it, when nobody is waiting for it. */
  async whole(file: string, signal: AbortSignal, type = ""): Promise<Blob> {
    const parts: Uint8Array<ArrayBuffer>[] = [];
    await this.read(file, signal, false, (p) => parts.push(p));
    return new Blob(parts, { type });
  }
}

/** The kind of picture a file says it is. */
export const kind = (file: string) => `image/${file.slice(file.lastIndexOf(".") + 1)}`;
