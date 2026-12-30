/**
 * THE HALL'S ECHO, added up on the sound's own thread (the browser runs this there: components/story/film/audio.ts).
 *
 * What the hall does to a sound is worked out in room.ts: four seconds of it, for each ear. To play a sound in it is one
 * long sum, and every browser has a node that does it; but for an echo as long as this that one takes a fifth of a core
 * of a busy laptop, and it holds the page up when it is made. This is the same sum (the two differ by less than a ten
 * thousandth: tools/sound/hall.mjs) for a tenth of that. It can be, because the hall is large: its first echo comes 61 ms
 * after the sound itself. So the sound may be taken in blocks of 43 ms, and the work on each is spread over the next.
 *
 * The sum: the echo is cut into blocks as well, and all of them are taken apart into pitches once. Each block of sound is
 * taken apart as soon as it is complete. What is heard next is, pitch by pitch, the last block times the echo's first, the
 * one before it times the echo's second, and so on; put together again. (Overlap-save, uniform parts.)
 */
const PART = 128;

/**
 * Nearly all of the work is one loop: S += A x C, for complex numbers, four pitches at a time. It is written here in
 * WebAssembly, by hand, line by line (0 to 5: where S, T, a, b, c, d lie, in bytes; 6: how many fours; 7 to 10: a, b, c, d).
 * Where a browser can't take it, the same loop in JavaScript does: seven times as slow, and right as well.
 */
const LOOP = [
  "01 04 7b", // four numbers of four parts each
  "03 40", // again:
  "20 02 fd 00 04 00 21 07", // a, of the sound
  "20 03 fd 00 04 00 21 08", // b
  "20 04 fd 00 04 00 21 09", // c, of the echo
  "20 05 fd 00 04 00 21 0a", // d
  "20 00 20 00 fd 00 04 00 20 07 20 09 fd e6 01 20 08 20 0a fd e6 01 fd e5 01 fd e4 01 fd 0b 04 00", // S = S + (a c - b d)
  "20 01 20 01 fd 00 04 00 20 07 20 0a fd e6 01 20 08 20 09 fd e6 01 fd e4 01 fd e4 01 fd 0b 04 00", // T = T + (a d + b c)
  "20 00 41 10 6a 21 00 20 01 41 10 6a 21 01 20 02 41 10 6a 21 02", // the next four of each
  "20 03 41 10 6a 21 03 20 04 41 10 6a 21 04 20 05 41 10 6a 21 05",
  "20 06 41 01 6b 22 06 0d 00", // as long as there are any
  "0b 0b",
];
function loop(memory) {
  const bytes = (...text) => text.join(" ").split(" ").map((h) => parseInt(h, 16));
  const size = (n) => (n < 128 ? [n] : [(n & 127) | 128, n >> 7]);
  const part = (id, body) => [id, ...size(body.length), ...body];
  const code = bytes(...LOOP);
  const all = [
    ...bytes("00 61 73 6d 01 00 00 00"),
    ...part(1, bytes("01 60 07 7f 7f 7f 7f 7f 7f 7f 00")),
    ...part(2, bytes("01 01 61 01 6d 02 00 01")),
    ...part(3, bytes("01 00")),
    ...part(7, bytes("01 01 66 00 00")),
    ...part(10, [1, ...size(code.length), ...code]),
  ];
  return new WebAssembly.Instance(new WebAssembly.Module(new Uint8Array(all)), { a: { m: memory } }).exports.f;
}

class Hall extends AudioWorkletProcessor {
  /** `echo`: a Float32Array for each ear; `block`: how many samples to a block (a power of two). */
  constructor({ processorOptions: { echo, block: B } }) {
    super();
    this.B = B;
    this.parts = B / PART;
    this.echo = echo;
    // (Heard so many samples after it went in: so many of the echo's own, in which there is nothing, are left out.)
    this.late = B + 2 * PART;
    const many = (this.many = Math.ceil((echo[0].length - this.late) / B));

    /* ---- one long list of numbers: the sound's last blocks, by pitch; the echo's, for each ear; what they come to ---- */
    const row = (this.row = B + 4);
    const all = (6 * many + 4) * row;
    let list;
    try {
      const memory = new WebAssembly.Memory({ initial: Math.ceil((4 * all) / 65536) });
      this.quick = loop(memory);
      list = new Float32Array(memory.buffer, 0, all);
    } catch {
      this.quick = null;
      list = new Float32Array(all);
    }
    this.list = list;
    this.sound = 0;
    this.hall = [2 * many * row, 4 * many * row];
    this.sum = [6 * many * row, (6 * many + 2) * row];
    /** From the first of two numbers that belong together to the second. */
    this.over = many * row;
    /** Which of the sound's blocks have anything in them; how high up each of the echo's goes; how many of those are ready. */
    this.loud = new Uint8Array(many);
    this.top = echo.map(() => new Uint16Array(many));
    this.made = 0;
    this.most = 0;
    this.some = [false, false];

    this.window = new Float32Array(2 * B);
    this.now = echo.map(() => new Float32Array(B));
    this.next = echo.map(() => new Float32Array(B));
    this.piece = new Float32Array(2 * B);
    /** Which part of a block this is; which of the sound's blocks is filled next; how far the sum for the next one has come. */
    this.part = 0;
    this.slot = 0;
    this.done = 0;
    // (The first half second is worked through even if nothing sounds: by the time something does, this code is at its speed.)
    this.warm = Math.ceil((0.5 * sampleRate) / B);
    this.was = false;
    this.on = true;
    this.port.onmessage = () => (this.on = false);

    /* ---- taking apart: the usual way, two real numbers to a complex one ---- */
    this.re = new Float64Array(B);
    this.im = new Float64Array(B);
    this.cos = Float64Array.from({ length: B }, (_, k) => Math.cos((Math.PI * k) / B));
    this.sin = Float64Array.from({ length: B }, (_, k) => Math.sin((Math.PI * k) / B));
    const bits = Math.log2(B);
    this.order = Uint16Array.from({ length: B }, (_, i) => {
      let j = 0;
      for (let b = 0; b < bits; b++) j |= ((i >> b) & 1) << (bits - 1 - b);
      return j;
    });
  }

  /** The transform itself, of what is in `re` and `im` (already in its order). */
  transform() {
    const { B, re, im, cos, sin } = this;
    for (let half = 1, step = B; half < B; half *= 2, step >>= 1)
      for (let a = 0; a < B; a += 2 * half)
        for (let p = a, k = 0; p < a + half; p++, k += step) {
          const q = p + half;
          const c = cos[k];
          const s = sin[k];
          const x = re[q] * c + im[q] * s;
          const y = im[q] * c - re[q] * s;
          re[q] = re[p] - x;
          im[q] = im[p] - y;
          re[p] += x;
          im[p] += y;
        }
  }

  /** Takes two blocks of samples apart into pitches: they go into the list, at `r` and at `i`. */
  apart(x, r, i) {
    const { B, re, im, cos, sin, order, list } = this;
    for (let n = 0; n < B; n++) {
      re[order[n]] = x[2 * n];
      im[order[n]] = x[2 * n + 1];
    }
    this.transform();
    for (let k = 0; k <= B / 2; k++) {
      const m = (B - k) & (B - 1);
      const a = 0.5 * (re[k] + re[m]);
      const b = 0.5 * (im[k] - im[m]);
      const c = 0.5 * (im[k] + im[m]);
      const d = 0.5 * (re[m] - re[k]);
      const u = c * cos[k] + d * sin[k];
      const v = d * cos[k] - c * sin[k];
      list[r + k] = a + u;
      list[i + k] = b + v;
      list[r + B - k] = a - u;
      list[i + B - k] = v - b;
    }
  }

  /** ...and puts them together again: the second of the two blocks. */
  together(r, i, out) {
    const { B, re, im, cos, sin, order, list } = this;
    for (let k = 0; k < B; k++) {
      const m = B - k;
      const a = list[r + k] + list[r + m];
      const b = list[i + k] - list[i + m];
      const c = list[r + k] - list[r + m];
      const d = list[i + k] + list[i + m];
      const j = order[k];
      // (Backwards: with its two halves changed over.)
      im[j] = a - (c * sin[k] + d * cos[k]);
      re[j] = b + (c * cos[k] - d * sin[k]);
    }
    this.transform();
    const by = 0.5 / B;
    for (let k = 0, n = B / 2; k < B; k += 2, n++) {
      out[k] = im[n] * by;
      out[k + 1] = re[n] * by;
    }
  }

  /** One block of sound times one of the echo's, for one ear. */
  add(ear, p, slot) {
    if (!this.loud[slot] || p >= this.made) return;
    const { list, row, over } = this;
    const fours = (this.top[ear][p] + 3) >> 2;
    if (!fours) return;
    this.some[ear] = true;
    const s = this.sum[ear];
    const a = this.sound + slot * row;
    const c = this.hall[ear] + p * row;
    if (this.quick) return this.quick(4 * s, 4 * (s + row), 4 * a, 4 * (a + over), 4 * c, 4 * (c + over), fours);
    for (let k = 0; k < 4 * fours; k++) {
      const [x, y] = [a + k, c + k];
      list[s + k] += list[x] * list[y] - list[x + over] * list[y + over];
      list[s + row + k] += list[x] * list[y + over] + list[x + over] * list[y];
    }
  }

  /** The echo's own blocks are taken apart one after the other, as it goes along. */
  prepare() {
    const { B, late, echo, made, piece, list, over } = this;
    for (let ear = 0; ear < 2; ear++) {
      const from = late + made * B;
      for (let i = 0; i < B; i++) piece[i] = echo[ear][from + i] || 0;
      const r = this.hall[ear] + made * this.row;
      this.apart(piece, r, r + over);
      // (High up the hall is soon silent: what is ten thousand times weaker than its strongest isn't worth adding.)
      let top = 0;
      for (let k = 0; k <= B; k++) {
        const v = Math.abs(list[r + k]) + Math.abs(list[r + over + k]);
        if (v > this.most) this.most = v;
        if (v > 1e-4 * this.most) top = k + 1;
      }
      this.top[ear][made] = top;
    }
    if (++this.made === this.many) this.echo = null;
  }

  process([[x]], [out]) {
    const { B, window, many, part } = this;
    // What is heard now: two parts behind the beginning of a block.
    if (part === 2) {
      const was = this.now;
      this.now = this.next;
      this.next = was;
    }
    const from = ((part + this.parts - 2) % this.parts) * PART;
    for (let e = 0; e < out.length; e++) {
      const now = this.now[e % 2];
      const y = out[e];
      for (let i = 0; i < PART; i++) y[i] = now[from + i];
    }

    // What has come in.
    const to = B + part * PART;
    if (x) window.set(x, to);
    else window.fill(0, to, to + PART);

    if (part < 2) {
      // The block before this one is complete, and its first echo is due: one ear, then the other.
      const s = this.sum[part];
      this.add(part, 0, (this.slot + many - 1) % many);
      if (this.some[part]) this.together(s, s + this.row, this.next[part]);
      else this.next[part].fill(0);
      this.list.fill(0, s, s + 2 * this.row);
      this.some[part] = false;
      this.done = 0;
    } else {
      // All its later echoes can wait for each other: so many in every part.
      const due = Math.ceil((2 * (many - 1) * (part - 1)) / (this.parts - 2));
      for (; this.done < due; this.done++) {
        const p = 1 + (this.done >> 1);
        this.add(this.done & 1, p, (this.slot + many - p) % many);
      }
      if (this.echo) this.prepare();
    }

    this.part = (part + 1) % this.parts;
    if (!this.part) {
      // A block is complete.
      let loud = this.warm > 0;
      if (loud) this.warm--;
      for (let i = B; i < 2 * B && !loud; i++) loud = Math.abs(window[i]) > 1e-7;
      // (The one before it counts as well: both are in the window.)
      const yes = loud || this.was;
      this.was = loud;
      this.loud[this.slot] = yes ? 1 : 0;
      const r = this.sound + this.slot * this.row;
      if (yes) this.apart(window, r, r + this.over);
      this.slot = (this.slot + 1) % many;
      window.copyWithin(0, B);
    }
    return this.on;
  }
}

registerProcessor("hall", Hall);
