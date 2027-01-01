import { Unseen } from "../seen";
import { kind, type Line } from "./line";
import type { Fine, Picture } from "./picture";
import type { RestDoc } from "./reel";

/**
 * THE SHARP STILLS. The film is 1920 pixels wide and packed to move: on a large
 * or dense screen a picture of it that stands still looks a little soft, on any
 * screen its edges are a little less clean than they were drawn, and it stands
 * still whenever the reader reads. So for the places where it comes to rest there
 * may be the same picture once more, half as large again and packed as a picture.
 * Each comes in two sizes, that and the film's own, for where the screen has no use
 * for more. The one that is needed next is fetched when the film itself has all it
 * wants, unpacked beside the page, and laid over the film's own picture once that
 * has come to rest (player.ts). If it is late, or never comes, nothing is missing.
 */

/** Rows given to the card at a time (all at once would cost a frame). */
const ROWS = 180;

type One = { fine: Fine | null; img: ImageBitmap | null; row: number; stop: AbortController | null; here: boolean };

export class Stills {
  private have = new Map<number, One>();
  /** Not to be had: not asked for again. */
  private never = new Set<number>();
  private closed = false;
  fetched = 0;

  constructor(
    private pic: Picture,
    private doc: RestDoc,
    private line: Line,
    /** How large they are wanted: as large as there are, or smaller. */
    readonly size: [number, number]
  ) {}

  /** The rest at this place in the film (none: -1). */
  at(x: number, within = 1.5): number {
    const i = this.after(x - within, 1);
    return i < this.doc.items.length && Math.abs(this.doc.items[i][0] - x) <= within && !this.never.has(i) ? i : -1;
  }
  /** The picture it is of, and how far everything in it goes to the next (pixels of the film). */
  frame(i: number) {
    return this.doc.items[i][0];
  }
  stride(i: number) {
    return this.doc.items[i][3];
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

  /** Ready to be shown. */
  get(i: number): Fine | null {
    const one = this.have.get(i);
    return one?.here ? one.fine : null;
  }

  /** Once a frame: where the film is, which way it goes, and whether anything may be fetched now. */
  tick(x: number, dir: number, may: boolean) {
    if (this.closed) return;
    const d = dir < 0 ? -1 : 1;
    const next = this.after(x - 1.5 * d, d);
    const here = Math.abs((this.doc.items[next]?.[0] ?? Infinity) - x) <= 1.5;
    // The next one (or the one we are at); then, at rest, the one after it; and the one behind.
    const want = (here ? [next, next + d, next - d] : [next, next - d]).filter((i) => i >= 0 && i < this.doc.items.length && !this.never.has(i));
    for (const [i, one] of this.have) if (!want.includes(i)) this.drop(i, one);
    let busy = false;
    for (const i of want) {
      const one = this.have.get(i);
      if (one?.img && !busy) this.lay(one);
      busy ||= !!one && !one.here;
    }
    if (!may || busy) return;
    const i = want.find((k) => !this.have.has(k));
    if (i !== undefined) void this.fetch(i);
  }

  /** A few rows of it to the card. */
  private lay(one: One) {
    one.fine ??= this.pic.fine(...this.size);
    const [, h] = this.size;
    const n = Math.min(ROWS, h - one.row);
    this.pic.strip(one.fine, one.img!, one.row, n);
    one.row += n;
    if (one.row < h) return;
    one.img!.close();
    one.img = null;
    one.here = true;
  }

  private async fetch(i: number) {
    const stop = new AbortController();
    const one: One = { fine: null, img: null, row: 0, stop, here: false };
    this.have.set(i, one);
    try {
      const [w, h] = this.size;
      const full = w === this.doc.size[0];
      const own = this.doc.items[i][4];
      const file = full || !own ? this.doc.items[i][1] : own;
      const data = await this.line.whole(file, stop.signal, kind(file));
      this.fetched += data.size;
      // (Made smaller here only where there is no smaller one: that is done by the page itself, fifty milliseconds of it.)
      const less = full || own ? null : ({ resizeWidth: w, resizeHeight: h, resizeQuality: "high" } as const);
      const img = await createImageBitmap(data, { colorSpaceConversion: "none", premultiplyAlpha: "none", ...less });
      if (stop.signal.aborted || img.width !== w || img.height !== h) {
        img.close();
        throw new Error("not the still it should be");
      }
      one.img = img;
    } catch (e) {
      if (this.have.get(i) !== one) return;
      this.have.delete(i);
      if (!(e instanceof Unseen)) this.never.add(i);
    }
  }

  private drop(i: number, one: One) {
    this.have.delete(i);
    one.stop?.abort();
    one.img?.close();
    if (one.fine) this.pic.drop(one.fine);
  }

  /** Something is still on its way. */
  get busy(): boolean {
    for (const o of this.have.values()) if (!o.here) return true;
    return false;
  }
  /** For the checks: which are here. */
  get here(): number[] {
    return [...this.have].filter(([, o]) => o.here).map(([i]) => i);
  }
  get memory() {
    const [w, h] = this.size;
    return [...this.have.values()].reduce((n, o) => n + (o.fine ? w * h * 1.5 : 0), 0);
  }

  close() {
    if (this.closed) return;
    this.closed = true;
    for (const [i, one] of [...this.have]) this.drop(i, one);
  }
}
