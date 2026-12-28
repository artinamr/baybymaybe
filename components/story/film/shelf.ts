import { BASE, type Stream } from "./reel";

/**
 * THE SHELF: the film's encoded pictures, as they arrive. The stream comes in
 * chunk files (a few seconds each, cut at key frames, named by content so the
 * browser may keep them); what is round the playhead is fetched first, then
 * what lies ahead, then the rest, quietly. A chunk is of use while it is still
 * arriving: a picture can be decoded the moment its own bytes are here.
 *
 * A chunk: "NDF1", its first frame, how many, where the data starts; then each
 * picture's size (top bit: a key frame); then the pictures, back to back.
 */
type Chunk = {
  i: number;
  file: string;
  bytes: number;
  first: number;
  end: number;
  state: "none" | "coming" | "here";
  data: Uint8Array | null;
  got: number;
  /** Where each picture starts in `data` (one more than there are pictures), once the header is in. */
  at: Uint32Array | null;
  stop: AbortController | null;
  fails: number;
  again: number;
};

const LITTLE = new Uint8Array(new Uint32Array([1]).buffer)[0] === 1;

export type ShelfOptions = {
  /** Encoded bytes kept in memory. */
  budget: number;
  /** The visitor saves data: only what is needed soon. */
  spare: boolean;
  /** Never before anything else that is on its way. */
  quiet?: boolean;
};

export class Shelf {
  private chunks: Chunk[];
  private held = 0;
  private closed = false;
  private paused = false;
  /** Bytes and the seconds they took, the latest counting most. */
  private got = 0;
  private took = 0;
  private last = 0;
  /** Called when more pictures can be had. */
  onMore: () => void = () => {};
  fetched = 0;
  private x = 0;
  private dir = 0;
  private fps: number;

  constructor(
    readonly stream: Stream,
    readonly frames: number,
    fps: number,
    private o: ShelfOptions
  ) {
    this.fps = fps;
    this.chunks = stream.chunks.map(([file, bytes, first], i) => ({
      i,
      file,
      bytes,
      first,
      end: stream.chunks[i + 1]?.[2] ?? frames,
      state: "none",
      data: null,
      got: 0,
      at: null,
      stop: null,
      fails: 0,
      again: 0,
    }));
  }

  private find(frame: number): Chunk {
    let a = 0;
    let b = this.chunks.length;
    while (b - a > 1) {
      const m = (a + b) >> 1;
      if (this.chunks[m].first <= frame) a = m;
      else b = m;
    }
    return this.chunks[a];
  }

  /** Bytes a second, as they really came (0: nothing has yet). */
  get rate() {
    return this.took > 0.02 ? this.got / this.took : this.got ? Infinity : 0;
  }
  /** Enough has come to trust that number. */
  get sure() {
    return this.fetched > 260e3 && this.took > 0.12;
  }
  /** Some more has arrived. (Not counted: the wait for a file's first byte, unless another was on its way.) */
  private clock(bytes: number, first: boolean) {
    const now = performance.now();
    const dt = (now - this.last) / 1000;
    this.last = now;
    if (first && dt > 0.05) return;
    const k = Math.exp(-dt / 3);
    this.got = this.got * k + bytes;
    this.took = this.took * k + dt;
  }

  /** The encoded picture, if it has arrived. */
  unit(frame: number): Uint8Array<ArrayBuffer> | null {
    const c = this.find(frame);
    if (!c.data || !c.at) return null;
    const k = frame - c.first;
    if (c.at[k + 1] > c.got) return null;
    return c.data.subarray(c.at[k], c.at[k + 1]) as Uint8Array<ArrayBuffer>;
  }
  has(frame: number): boolean {
    const c = this.find(frame);
    return !!c.at && c.at[frame - c.first + 1] <= c.got;
  }
  /** Is everything from `a` to `b` here? */
  spans(a: number, b: number): boolean {
    for (let f = Math.max(0, a); f <= Math.min(this.frames - 1, b); ) {
      const c = this.find(f);
      const last = Math.min(b, c.end - 1);
      if (!c.at || c.at[last - c.first + 1] > c.got) return false;
      f = c.end;
    }
    return true;
  }

  /** How much of [0, frame] has arrived (0..1): the first stretch, while the door is up. */
  part(frame: number): number {
    let all = 0;
    let got = 0;
    for (const c of this.chunks) {
      if (c.first > frame) break;
      all += c.bytes;
      got += c.got;
    }
    return all ? got / all : 1;
  }

  /** Seconds between the playhead and a chunk; what is behind counts for more. */
  private far(c: Chunk): number {
    const x = this.x;
    if (x >= c.first && x < c.end) return 0;
    const ahead = x < c.first;
    const d = (ahead ? c.first - x : x - c.end + 1) / this.fps;
    return ahead === this.dir >= 0 ? d : d * (this.dir === 0 ? 1.3 : 2.5);
  }

  /** Where the playhead is and which way it goes. `reach`: how many seconds round it may be fetched. */
  tick(x: number, dir: number, reach: number) {
    if (this.closed || this.paused) return;
    this.x = x;
    this.dir = dir;
    const now = performance.now();
    let coming = 0;
    let next: Chunk | null = null;
    let nextFar = Infinity;
    let worst: Chunk | null = null;
    let worstFar = -1;
    for (const c of this.chunks) {
      const d = this.far(c);
      if (c.state === "coming") {
        coming++;
        if (d > worstFar) {
          worst = c;
          worstFar = d;
        }
      } else if (c.state === "none" && now >= c.again && d < nextFar) {
        next = c;
        nextFar = d;
      }
    }
    if (!next || nextFar > (this.o.spare ? Math.min(reach, 30) : reach)) return;
    // One at a time, two for what is needed soon (the second is on its way by the time the first is in), three for what is needed now.
    const near = nextFar < 14;
    if (coming >= (nextFar < 2 ? 3 : near ? 2 : 1)) {
      // The playhead has jumped: what was on its way to the old place makes room.
      if (near && worst && worstFar > nextFar + 15) this.drop(worst);
      else return;
    }
    if (!this.room(next.bytes, nextFar)) return;
    void this.fetch(next, near && nextFar < 6 && !this.o.quiet);
  }

  /** Make room for so many bytes by letting go of what is farther than `d`. */
  private room(bytes: number, d: number): boolean {
    while (this.held + bytes > this.o.budget) {
      let worst: Chunk | null = null;
      // (A few seconds farther, or two chunks could go on trading places.)
      let far = d + 4;
      for (const c of this.chunks) {
        if (c.state !== "here") continue;
        const q = this.far(c);
        if (q > far) {
          far = q;
          worst = c;
        }
      }
      if (!worst) return false;
      this.drop(worst);
    }
    return true;
  }

  private drop(c: Chunk) {
    c.stop?.abort();
    c.stop = null;
    if (c.data) this.held -= c.data.length;
    c.data = null;
    c.at = null;
    c.got = 0;
    c.state = "none";
  }

  private async fetch(c: Chunk, urgent: boolean) {
    c.state = "coming";
    const stop = (c.stop = new AbortController());
    const data = (c.data = new Uint8Array(c.bytes));
    this.held += c.bytes;
    const mine = () => c.data === data && !this.closed;
    try {
      const res = await fetch(BASE + c.file, { signal: stop.signal, cache: "force-cache", priority: urgent ? "high" : "low" } as RequestInit);
      if (!res.ok || !res.body) throw new Error(`${res.status}`);
      const read = res.body.getReader();
      let first = true;
      for (;;) {
        const { done, value } = await read.read();
        if (done || !mine()) break;
        if (c.got + value.length > data.length) throw new Error("longer than it should be");
        data.set(value, c.got);
        c.got += value.length;
        this.fetched += value.length;
        this.clock(value.length, first);
        first = false;
        if (!c.at) this.open(c, data);
        if (c.at) this.onMore();
      }
      if (!mine()) return;
      if (c.got !== data.length || !c.at) throw new Error("cut short");
      c.state = "here";
      c.stop = null;
      c.fails = 0;
      this.onMore();
    } catch {
      if (!mine()) return;
      this.drop(c);
      // Again in a moment, and more slowly each time.
      c.fails++;
      c.again = performance.now() + Math.min(8000, 400 * 2 ** c.fails);
    }
  }

  private open(c: Chunk, data: Uint8Array) {
    if (c.got < 16) return;
    const v = new DataView(data.buffer);
    if (v.getUint32(0, false) !== 0x4e444631) throw new Error("not a chunk of the film");
    const n = v.getUint32(8, true);
    const start = v.getUint32(12, true);
    if (n !== c.end - c.first) throw new Error("not the frames it should hold");
    if (c.got < start) return;
    const at = new Uint32Array(n + 1);
    at[0] = start;
    if (LITTLE) {
      const size = new Uint32Array(data.buffer, 16, n);
      for (let i = 0; i < n; i++) at[i + 1] = at[i] + (size[i] & 0x7fffffff);
    } else for (let i = 0; i < n; i++) at[i + 1] = at[i] + (v.getUint32(16 + 4 * i, true) & 0x7fffffff);
    c.at = at;
  }

  /** The tab is hidden: nothing new is asked for. */
  pause(on: boolean) {
    this.paused = on;
  }
  get memory() {
    return this.held;
  }
  /** Seconds of film held from `x` on, one way. */
  ahead(x: number, dir: number): number {
    let f = Math.round(x);
    const from = f;
    while (f >= 0 && f < this.frames && this.has(f)) {
      const c = this.find(f);
      if (c.state === "here") f = dir >= 0 ? c.end : c.first - 1;
      else f += dir >= 0 ? 1 : -1;
    }
    return Math.abs(f - from) / this.fps;
  }
  close() {
    this.closed = true;
    for (const c of this.chunks) this.drop(c);
  }
}
