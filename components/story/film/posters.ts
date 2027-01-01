import { Unseen } from "../seen";
import { share } from "./creep";
import { kind, type Line } from "./line";
import type { Picture, Slot } from "./picture";
import type { FilmDoc } from "./reel";

/**
 * THE STAND-INS: the whole film as small pictures, one for every half second,
 * on a few sheets that arrive early. Wherever the reader goes before the film
 * itself is there, one of them is (large and soft, two at a time, one turning
 * into the next). Only the sheets round the playhead are kept unpacked.
 */
type Sheet = { file: string; blob: Blob | null; tex: WebGLTexture | null; busy: boolean; used: number; fails: number; again: number };

/** So often a sheet is asked for; after a while, a longer one each time. */
const TRIES = 6;

export class Posters {
  private sheets: Sheet[];
  private per: number;
  private d: NonNullable<FilmDoc["posters"]>;
  private at: [number, number] = [-1, -1];
  private n = 0;
  /** How many of them may lie unpacked. */
  private most = 2;
  private closed = false;

  constructor(
    private pic: Picture,
    doc: FilmDoc,
    private line: Line,
    private signal: AbortSignal
  ) {
    this.d = doc.posters!;
    this.per = this.d.cols * this.d.rows;
    this.sheets = this.d.sheets.map((file) => ({ file, blob: null, tex: null, busy: false, used: 0, fails: 0, again: 0 }));
  }

  /**
   * Fetch them, the ones round the playhead first; one at a time (`all` false: only the one it is on). `goal`: where
   * the film is being taken at a pace that leaves no time to unpack one on the way: the next, and the one it ends on.
   */
  tick(frame: number, all = true, goal = frame) {
    if (this.closed) return;
    const s = this.sheetOf(frame);
    const g = this.sheetOf(goal);
    this.unpack(s);
    this.most = g === s ? 2 : 4;
    if (g !== s) {
      this.unpack(s + Math.sign(g - s));
      this.unpack(g);
    }
    if (this.sheets.some((q) => q.busy)) return;
    let best: Sheet | null = null;
    let near = Infinity;
    const now = performance.now();
    this.sheets.forEach((q, i) => {
      const d = Math.abs(i - s);
      if (!q.blob && q.fails < TRIES && now >= q.again && d < near && (all || !d)) {
        near = d;
        best = q;
      }
    });
    if (best) void this.fetch(best);
  }

  private sheetOf(frame: number) {
    return Math.min(this.sheets.length - 1, Math.max(0, Math.floor(frame / this.d.step / this.per)));
  }

  private async fetch(q: Sheet) {
    q.busy = true;
    try {
      q.blob = await this.line.whole(q.file, this.signal, kind(q.file));
    } catch (e) {
      if (!(e instanceof Unseen)) this.fail(q);
    }
    q.busy = false;
  }
  /** The page is seen again: those that couldn't be had are asked for as if they never had been. */
  anew() {
    for (const q of this.sheets) q.fails = q.again = 0;
  }
  private fail(q: Sheet) {
    q.again = performance.now() + 500 * 2 ** ++q.fails;
  }

  /** Bring a sheet onto the card (beside the page), and let go of the one used longest ago. */
  private unpack(i: number) {
    const q = this.sheets[i];
    q.used = ++this.n;
    if (q.tex || !q.blob || q.busy) return;
    q.busy = true;
    createImageBitmap(q.blob)
      .then((img) => {
        q.busy = false;
        if (this.closed) return img.close();
        q.tex = this.pic.sheet(img);
        img.close();
        const open = this.sheets.filter((o) => o.tex).sort((a, b) => a.used - b.used);
        for (const old of open.slice(0, Math.max(0, open.length - this.most))) {
          this.pic.free(old.tex!);
          old.tex = null;
        }
      })
      .catch(() => {
        q.busy = false;
        q.blob = null;
        this.line.spoilt(q.file);
        this.fail(q);
      });
  }

  has(frame: number): boolean {
    const i = Math.min(this.d.count - 1, Math.floor(Math.max(0, frame) / this.d.step));
    const a = this.sheets[Math.floor(i / this.per)];
    const b = this.sheets[Math.floor(Math.min(this.d.count - 1, i + 1) / this.per)];
    if (a.tex && b.tex) return true;
    this.unpack(this.sheets.indexOf(a.tex ? b : a));
    return false;
  }

  /** The two small pictures round a frame, and how far it is from the first to the second. */
  pair(frame: number, pace: number): { a: Slot; b: Slot; mix: number } | null {
    if (!this.has(frame)) return null;
    const x = Math.min(this.d.count - 1, Math.max(0, frame) / this.d.step);
    const i = Math.floor(x);
    const j = Math.min(this.d.count - 1, i + 1);
    const slot = (k: number, other: number): number => {
      const s = this.at.indexOf(k);
      if (s >= 0) return s;
      const free = this.at[0] === other ? 1 : 0;
      const q = this.sheets[Math.floor(k / this.per)];
      q.used = ++this.n;
      const c = k % this.per;
      this.pic.fromSheet(this.pic.stand[free], q.tex!, (c % this.d.cols) * this.d.w, Math.floor(c / this.d.cols) * this.d.h, this.d.w, this.d.h);
      this.at[free] = k;
      return free;
    };
    const a = slot(i, j);
    const b = slot(j, i);
    return { a: this.pic.stand[a], b: this.pic.stand[b], mix: share(x - i, pace / this.d.step, 0.3) };
  }

  close() {
    this.closed = true;
    for (const q of this.sheets) {
      if (q.tex) this.pic.free(q.tex);
      q.tex = null;
      q.blob = null;
    }
  }
}
