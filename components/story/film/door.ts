import { Intake, type Projector } from "./decode";
import { clamp01 } from "./ease";
import type { Line } from "./line";
import type { Picture, Slot } from "./picture";
import type { DoorDoc, Stream } from "./reel";
import { Shelf } from "./shelf";
import { Sway } from "./sway";

/**
 * THE START SCREEN: the hall at night, one lamp lit over the person at the
 * wheel, and the reader's hand swings it (sway.ts). Every angle of the lamp is
 * a picture of its own, all its shadows really cast; they come behind the
 * film's first stretch, the coarse steps first (so the lamp can answer early),
 * and are all kept decoded, in textures borrowed from the film's projector.
 * Two of them are on the screen at a time, moved to where the lamp is between
 * them (glsl.ts, MOVE); while only the coarse steps are here they are mixed,
 * and the lamp itself is moved the last little bit (HANG), for what is small
 * and bright would be seen twice.
 */

/** Steps between the pictures in use, as they arrive: every eighth, every fourth, all. */
const STEPS = [8, 4, 1];

export class Door {
  readonly sway: Sway;
  private have = new Map<number, Slot>();
  private dec: VideoDecoder | null = null;
  private shelf: Shelf;
  private intake: Intake;
  /** The next picture of the stream to decode, how many are being decoded, how many are done. */
  private next = 0;
  private inside = 0;
  private done = 0;
  private mid: number;
  /** How many of STEPS have come. */
  private level = 0;
  private rows = new Float32Array(18);
  private closed = false;
  /** Its decoder has failed. */
  lame = false;

  constructor(
    pic: Picture,
    private proj: Projector,
    line: Line,
    private doc: DoorDoc,
    private stream: Stream,
    /** Every so many of them are kept (a phone: every second). */
    private every: number
  ) {
    this.mid = doc.count >> 1;
    this.sway = new Sway(doc.reach);
    this.intake = new Intake(pic);
    this.shelf = new Shelf(line, stream, doc.count, 1, { budget: Infinity, spare: false, quiet: true });
    const [codedWidth, codedHeight] = stream.coded;
    this.dec = new VideoDecoder({ output: (f) => this.take(f), error: () => this.fails() });
    this.dec.configure({ codec: stream.codec, codedWidth, codedHeight, optimizeForLatency: false });
  }

  /** Once a frame: fetch what is missing, and decode a few of what has come (never enough to be felt). */
  tick() {
    const { dec, shelf, doc } = this;
    if (!dec || this.closed || dec.state !== "configured") return;
    shelf.tick(this.next, 1, Infinity);
    while (this.inside < 3 && this.next < doc.count) {
      const data = shelf.unit(this.next);
      if (!data) return;
      this.inside++;
      try {
        dec.decode(new EncodedVideoChunk({ type: this.next ? "delta" : "key", timestamp: this.next++ * 1000, data }));
      } catch {
        return this.fails();
      }
      // (Decoders keep the last few back until they are told that there are no more.)
      if (this.next === doc.count) dec.flush().catch(() => {});
    }
  }

  private take(frame: VideoFrame) {
    const { doc } = this;
    const i = doc.order[Math.round(frame.timestamp / 1000)];
    const slot = this.closed || (i - this.mid) % this.every ? null : this.proj.lend();
    if (!slot) {
      frame.close();
      return this.count();
    }
    this.intake.take(slot, frame, this.stream, (how) => {
      if (this.closed || how !== "in") this.proj.give(slot);
      else this.have.set(i, slot);
      this.count();
    });
  }
  private count() {
    this.inside--;
    this.done++;
    if (this.closed) return;
    const { count } = this.doc;
    while (this.level < STEPS.length) {
      const s = Math.max(STEPS[this.level], this.every);
      let all = true;
      for (let i = this.mid % s; i < count; i += s) all &&= this.have.has(i);
      if (!all) break;
      this.level++;
    }
    if (this.done === count) this.stop();
  }
  private fails() {
    this.lame = !this.closed && !!this.dec;
    this.stop();
  }
  /** All in; or it can't be done (what is here is made do with: none of it, and the lamp hangs still). */
  private stop() {
    try {
      if (this.dec && this.dec.state !== "closed") this.dec.close();
    } catch {
      /* already gone */
    }
    this.dec = null;
    this.shelf.close();
    this.intake.close();
  }

  /** The page is seen again. */
  anew() {
    this.shelf.anew();
  }

  /** The lamp can move. */
  get ready() {
    return this.level > 0;
  }
  get finest() {
    return this.level;
  }
  /** Every picture of it that will come has come. */
  get full() {
    return !this.dec;
  }

  /**
   * What to show: the two pictures round the lamp's place, how far it is from the first to the second, how many
   * steps of the lamp lie between them (none: they are not to be moved, for they are too far apart), and
   * where the lamp itself is, now and on each of them (`hang`: six rows; `wide`: metres round it that go with it).
   */
  pair(): { a: Slot; b: Slot; mix: number; at: number; steps: number; hang: Float32Array | null; wide: number } | null {
    if (!this.level) return null;
    const { count, reach } = this.doc;
    const s = Math.max(STEPS[this.level - 1], this.every);
    const p = clamp01(this.sway.a / reach / 2 + 0.5) * (count - 1);
    const lo = this.mid % s;
    const i = Math.min(count - 1 - lo, lo + Math.floor((p - lo) / s + 1e-6) * s);
    const j = Math.min(count - 1 - lo, i + s);
    const a = this.have.get(i);
    const b = this.have.get(j);
    if (!a || !b) return null;
    const mix = j > i ? clamp01((p - i) / (j - i)) : 0;
    return { a, b, mix, at: p, steps: this.level === STEPS.length ? j - i : 0, hang: this.hang(p, i, j), wide: Math.max(0.2, 0.16 * s) };
  }

  private hang(p: number, i: number, j: number): Float32Array | null {
    const T = this.doc.track;
    if (!T) return null;
    const k = Math.min(T.length - 2, Math.floor(p));
    const f = p - k;
    const [u, v, ux, vx, uy, vy] = T[k].map((x, n) => x + (T[k + 1][n] - x) * f);
    const d = ux * vy - uy * vx;
    const r = this.rows;
    r.set([vy / d, -uy / d, (uy * v - vy * u) / d, -vx / d, ux / d, (vx * u - ux * v) / d]);
    const row = (q: number[], at: number) => r.set([q[2], q[4], q[0], q[3], q[5], q[1]], at);
    row(T[i], 6);
    row(T[j], 12);
    return r;
  }

  /** The film is about to begin: the lamp goes straight, and what it has passed the film gets back. */
  leave() {
    this.sway.settle();
    const { count, reach } = this.doc;
    const p = clamp01(this.sway.a / reach / 2 + 0.5) * (count - 1);
    const lo = Math.min(p, this.mid) - 8;
    const hi = Math.max(p, this.mid) + 8;
    for (const [i, slot] of this.have) {
      if (i >= lo && i <= hi) continue;
      this.have.delete(i);
      this.proj.give(slot);
    }
  }

  close() {
    if (this.closed) return;
    this.closed = true;
    this.stop();
    for (const slot of this.have.values()) this.proj.give(slot);
    this.have.clear();
    this.level = 0;
  }
}
