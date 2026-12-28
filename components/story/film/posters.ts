import { share } from "./creep";
import type { Picture, Slot } from "./picture";
import { BASE, type FilmDoc } from "./reel";

/**
 * THE STAND-INS: the whole film as small pictures, one for every half second,
 * on a few sheets that arrive early. Wherever the reader goes before the film
 * itself is there, one of them is (large and soft, two at a time, one turning
 * into the next). Only the sheets round the playhead are kept unpacked.
 */
type Sheet = { file: string; blob: Blob | null; tex: WebGLTexture | null; busy: boolean; used: number; fails: number };

export class Posters {
  private sheets: Sheet[];
  private per: number;
  private d: NonNullable<FilmDoc["posters"]>;
  private at: [number, number] = [-1, -1];
  private n = 0;
  private closed = false;

  constructor(
    private pic: Picture,
    doc: FilmDoc,
    private signal: AbortSignal
  ) {
    this.d = doc.posters!;
    this.per = this.d.cols * this.d.rows;
    this.sheets = this.d.sheets.map((file) => ({ file, blob: null, tex: null, busy: false, used: 0, fails: 0 }));
  }

  /** Fetch them, the ones round the playhead first; one at a time (`all` false: only the one it is on). */
  tick(frame: number, all = true) {
    if (this.closed) return;
    const s = this.sheetOf(frame);
    this.unpack(s);
    if (this.sheets.some((q) => q.busy)) return;
    let best: Sheet | null = null;
    let near = Infinity;
    this.sheets.forEach((q, i) => {
      const d = Math.abs(i - s);
      if (!q.blob && q.fails < 3 && d < near && (all || !d)) {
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
      const res = await fetch(BASE + q.file, { signal: this.signal, cache: "force-cache", priority: "low" } as RequestInit);
      if (!res.ok) throw new Error();
      q.blob = await res.blob();
    } catch {
      q.fails++;
    }
    q.busy = false;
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
        const open = this.sheets.filter((o) => o.tex);
        if (open.length > 2) {
          const old = open.reduce((a, b) => (a.used < b.used ? a : b));
          this.pic.free(old.tex!);
          old.tex = null;
        }
      })
      .catch(() => {
        q.busy = false;
        q.blob = null;
        q.fails++;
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
