import { Unseen } from "../seen";
import { spring } from "./ease";
import type { Line } from "./line";
import type { Lit, Picture } from "./picture";
import type { LampDoc } from "./reel";

/**
 * THE LAMP IN THE READER'S HAND. While the film runs it only lifts what is there
 * already (glsl.ts, SHOW). But where the film rests by night, and the hand is all
 * that moves, it is a lamp: for those pictures the studio has kept what everything
 * in them is made of, which way it faces and how far away it is, and with these
 * the finished picture is lit once more, truly: brass gleams, the wall comes out
 * of the dark, and what stands in the way throws its shadow. (The studio's own
 * model of it is what the shader is held against: docs/STORY.md.)
 *
 * It only ever adds light, before the film's curve: with no lamp the picture is
 * the finished picture. Like the sharp stills (sharp.ts) these files come after
 * everything the film itself needs; without them the simple lamp stays.
 */

/** Rows given to the card at a time (all at once would cost a frame). */
const ROWS = 162;

type One = { file: Blob | null; soft: Uint8Array | null; stop: AbortController };

export class Lamps {
  /** The files that are here, or on their way. */
  private have = new Map<number, One>();
  /** Not to be had: not asked for again. */
  private never = new Set<number>();
  /** The one that is on the card, or on its way there (there is room for one). */
  private on = -1;
  private lit: Lit | null = null;
  private img: ImageBitmap | null = null;
  private row = 0;
  private whole = false;
  /** How far away what is pointed at is (its logarithm): the lamp follows with a delay, so it travels into the room and back. */
  private z = { x: 0, v: 0 };
  /** Where it hung a frame ago. */
  private hung = [0, 0, 0];
  private closed = false;
  fetched = 0;

  constructor(
    private pic: Picture,
    private doc: LampDoc,
    private line: Line
  ) {}

  /** The rest at this place in the film (none: -1); and the picture it is of. */
  at(x: number, within = 1.5): number {
    const i = this.after(x - within, 1);
    return i < this.doc.items.length && Math.abs(this.doc.items[i][0] - x) <= within && !this.never.has(i) ? i : -1;
  }
  frame(i: number) {
    return this.doc.items[i][0];
  }
  /** The first at or beyond `x`, that way. */
  private after(x: number, dir: number): number {
    const { items } = this.doc;
    if (dir >= 0) {
      const i = items.findIndex((q) => q[0] >= x);
      return i < 0 ? items.length : i;
    }
    let i = items.length - 1;
    while (i >= 0 && items[i][0] > x) i--;
    return i;
  }

  /** Ready to be lit. */
  get(i: number): Lit | null {
    return this.on === i && this.whole ? this.lit : null;
  }

  /** Once a frame: where the film is, which way it goes, whether anything may be fetched now; and whether what is on the card is seen. */
  tick(x: number, dir: number, may: boolean, seen: boolean) {
    if (this.closed) return;
    const { items } = this.doc;
    const d = dir < 0 ? -1 : 1;
    const next = this.after(x - 1.5 * d, d);
    const here = Math.abs((items[next]?.[0] ?? Infinity) - x) <= 1.5;
    // The next one (or the one we are at); then, at rest, the one after it; and the one behind.
    const want = (here ? [next, next + d, next - d] : [next, next - d]).filter((i) => i >= 0 && i < items.length && !this.never.has(i));
    for (const [i, one] of this.have) if (!want.includes(i)) this.drop(i, one);
    if (this.img) this.lay(this.img);
    // (The next one lies ready before the film gets there.)
    const [to] = want;
    if (to !== undefined && to !== this.on && !seen && this.have.get(to)?.file) void this.unpack(to);
    if (!may || [...this.have.values()].some((o) => !o.file)) return;
    const i = want.find((k) => !this.have.has(k));
    if (i !== undefined) void this.fetch(i);
  }

  private async fetch(i: number) {
    const one: One = { file: null, soft: null, stop: new AbortController() };
    this.have.set(i, one);
    try {
      const [, name, picture, all] = this.doc.items[i];
      const data = await this.line.whole(name, one.stop.signal);
      if (data.size !== all) throw new Error("not all of it");
      this.fetched += data.size;
      one.soft = new Uint8Array(await data.slice(picture).arrayBuffer());
      one.file = data.slice(0, picture, "image/avif");
    } catch (e) {
      if (this.have.get(i) !== one) return;
      if (e instanceof Unseen) this.have.delete(i);
      else this.give(i);
    }
  }
  /** This one can't be had. */
  private give(i: number) {
    this.have.delete(i);
    this.never.add(i);
  }

  private async unpack(i: number) {
    this.on = i;
    this.row = 0;
    this.whole = false;
    this.img?.close();
    this.img = null;
    try {
      const img = await createImageBitmap(this.have.get(i)!.file!, { colorSpaceConversion: "none", premultiplyAlpha: "none" });
      const [w, h] = this.doc.size;
      const right = img.width === w && img.height === 4 * h;
      if (this.closed || this.on !== i || this.img || !right) {
        img.close();
        if (!right) throw new Error("not what it should be");
        return;
      }
      this.img = img;
    } catch {
      if (this.on === i) this.on = -1;
      this.give(i);
    }
  }
  /** A few rows of it to the card. */
  private lay(img: ImageBitmap) {
    const [w, h] = this.doc.size;
    this.lit ??= this.pic.surfaces(w, h);
    const at = this.row % h;
    const n = Math.min(ROWS, h - at);
    this.pic.lay(this.lit, img, Math.floor(this.row / h), at, n, this.doc);
    this.row += n;
    if (this.row < 4 * h) return;
    img.close();
    this.img = null;
    this.pic.meet(this.lit);
    this.whole = true;
    this.lit.of = this.on;
  }

  /** How far away what is at (u, v) in the picture is, softly: the logarithm of its metres. */
  private far(i: number, u: number, v: number): number {
    const [w, h] = this.doc.soft;
    const { near, far } = this.doc;
    const soft = this.have.get(i)?.soft;
    if (!soft || soft.length < w * h) return Math.log(Math.sqrt(near * far));
    const x = Math.min(w - 1, Math.max(0, u * w - 0.5));
    const y = Math.min(h - 1, Math.max(0, v * h - 0.5));
    const [i0, j0] = [Math.min(w - 2, Math.floor(x)), Math.min(h - 2, Math.floor(y))];
    const [f, g] = [x - i0, y - j0];
    const at = (a: number, b: number) => soft[(j0 + b) * w + i0 + a];
    const e = ((at(0, 0) * (1 - f) + at(1, 0) * f) * (1 - g) + (at(0, 1) * (1 - f) + at(1, 1) * f) * g) / 255;
    return Math.log(far) - e * Math.log(far / near);
  }

  /**
   * The lamp, held up before what is at (u, v) in the picture: where it hangs then (metres: right, up, towards us), and the
   * square of how far that is from what it is held to; the view (half its width and height, a metre away), and how far
   * away that thing is. `dt`: none, and it is there at once. Back comes how much of its shadows still holds: most of
   * them, as long as it hardly moves.
   */
  hold(i: number, u: number, v: number, dt: number | null, held: Float32Array, lens: Float32Array): number {
    const to = this.far(i, u, v);
    if (dt === null) {
      this.z.x = to;
      this.z.v = 0;
    } else spring(this.z, to, 9, dt);
    const { at, off, size } = this.doc;
    const wide = this.doc.items[i][4];
    const tall = (wide * size[1]) / size[0];
    const z = Math.exp(this.z.x);
    const x = (u * 2 - 1) * wide * z;
    const y = (1 - v * 2) * tall * z;
    const to3 = [x * at + off[0] * z, y * at + off[1] * z, -z * at];
    const moved = Math.hypot(...to3.map((q, k) => q - this.hung[k])) / z;
    this.hung = to3;
    held.set(to3);
    held[3] = (x - held[0]) ** 2 + (y - held[1]) ** 2 + (z * (1 - at)) ** 2;
    lens[0] = wide;
    lens[1] = tall;
    lens[2] = z;
    if (dt === null) return moved > 1e-4 ? 0 : 0.92;
    return Math.exp(-dt / (0.18 - 0.13 * Math.min(1, moved / Math.max(dt, 1e-3))));
  }

  private drop(i: number, one: One) {
    this.have.delete(i);
    one.stop.abort();
  }

  /** For the checks: which are here, and which is on the card. */
  get here(): number[] {
    return [...this.have].filter(([, o]) => o.file).map(([i]) => i);
  }
  get ready(): number {
    return this.whole ? this.on : -1;
  }

  close() {
    if (this.closed) return;
    this.closed = true;
    for (const [i, one] of [...this.have]) this.drop(i, one);
    this.img?.close();
    this.img = null;
    if (this.lit) this.pic.leave(this.lit);
    this.lit = null;
  }
}
