import type { FilmDoc, LampDoc, Layout } from "./reel";
import { CAST, DUST_F, DUST_V, EASE, FROM_SHEET, FROM_STILL, FULL, GLOW, KEEP, MEET, MOVE, NEAR, SHOW, SLIDE, SOFTEN, SURFACE, TO_COLOUR, TO_DEPTH, TO_LIGHT, TO_MOVE, TO_NEAR, WIDEN } from "./glsl";
import { MOTE_FLOATS, type Motes } from "./motes";
import { MEAN, OFF, spread, taken, TRY, weak } from "./spread";

/**
 * THE PICTURE, on the graphics card: decoded frames go into its textures
 * (light at full size, colour at half, small how near things are and how they
 * move: three bytes and a bit for every two pixels, so a whole second fits
 * beside the browser's own needs), and what is on the screen is drawn from
 * them, every frame: any moment of the film, also those between its pictures.
 */

/** One decoded frame: its light, its colour; how near everything is (`dw` x `dh`), and how far each thing goes by itself (if the film says so, and this one's strip has been read: `goes`). */
export type Slot = {
  y: WebGLTexture;
  c: WebGLTexture;
  d: WebGLTexture;
  m: WebGLTexture | null;
  fy: WebGLFramebuffer;
  fc: WebGLFramebuffer;
  fd: WebGLFramebuffer;
  fm: WebGLFramebuffer | null;
  w: number;
  h: number;
  dw: number;
  dh: number;
  goes: boolean;
};

/** A sharp still (sharp.ts): light and colour, as a frame has them. */
export type Fine = Pick<Slot, "y" | "c" | "fy" | "fc" | "w" | "h">;

/** What a picture is made of, for the lamp in the hand (lamp.ts): its matt colour, and how rough it is; its shine, and which way it faces; how far away it is. */
export type Lit = { matt: WebGLTexture; make: WebGLTexture; far: WebGLTexture; fm: WebGLFramebuffer; fk: WebGLFramebuffer; ff: WebGLFramebuffer; w: number; h: number; of: number };

export type Look = {
  /** The two film frames, and the second one's share. */
  a: Slot;
  b: Slot;
  mix: number;
  /** They are moved to that moment, not faded: how the camera goes from the first's to the second's, and back; half of what it sees across a metre away, at each; and how many of the moves' own steps lie between the two. */
  moved: boolean;
  go: Float32Array;
  wide2: [number, number];
  steps: number;
  /** How much of the picture before the cut is still seen. */
  was: number;
  /** What must stay in view, 0..1 of the picture. */
  fx: number;
  fy: number;
  /** How far a window near the picture's own shape keeps to its middle instead (0..1). */
  even: number;
  /** How tall the canvas stands on the page, of its own height (less: it shows more of the picture's width; player.ts, `stands`). */
  tall: number;
  /** The pointer's push on the picture, -1..1, and how much the film allows. */
  px: number;
  py: number;
  /** The lamp: where in the window (0..1), how strong. */
  lx: number;
  ly: number;
  lamp: number;
  dust: number;
  paper: number;
  /** Seconds, for what moves by itself (grain). */
  time: number;
  /** How much of the night's grain there is on it (0..1). */
  grain: number;
  still: boolean;
  /** Its shadows were never lifted (the tape). */
  plain: boolean;
  /** The start screen's lamp, between the two pictures (door.ts), and how much round it goes with it (0: there is none). */
  hang: Float32Array;
  wide: number;
  /** The sharp still over them, and how much of it is seen. */
  fine: Fine | null;
  clear: number;
  /** The lamp as true light: on what; how much of it is seen in place of the simple one; where it hangs, and the view (Lamps.hold). */
  lit: Lit | null;
  truth: number;
  held: Float32Array;
  lens: Float32Array;
  /** How much of the shadows found before still holds (it hasn't moved much since). */
  keep: number;
  /** How far the lamp's light keeps off the words (0..1). */
  hush: number;
};

type Program = { p: WebGLProgram; u: Record<string, WebGLUniformLocation | null> };
type Making = { key: string; p: WebGLProgram; vs: WebGLShader; fs: WebGLShader };
/** What the browser has done to a kind of pictures on their way here, as far as is known, and how many of them have come. */
type Way = { lost: number | null; spread: ReturnType<typeof spread>; seen: number };
/** Some of a picture's pixels: where from, how many across and down. */
type Patch = [number, number, number, number];

/**
 * WHAT THE PAGE ADDS TO THE FILM stays under what is noticed at first sight: nothing it lays over the picture asks to be
 * looked at, nothing glitters by itself, one thing at a time. These four are the measure of it (docs/STORY.md, "Quiet").
 */
export const QUIET = {
  /** The widest the nearest thing slides under the pointer, in parts of the picture's width. */
  give: 0.0055,
  /** The light in the hand, against that of a real lamp held there. (By night it is the reader's own part in the film: it is to be felt at once.) */
  lamp: 0.8,
  /** The dust in the air. */
  dust: 0.5,
  /** Grain, by night (of white; by day a twentieth of it). */
  grain: 0.01,
};
/** The distance (metres) that counts as near: nearness is one over the distance, in these. */
export const ONE = 1.5;
/** The nearness that stays put under the pointer (about nine metres off). */
const STILL = 0.16;

const PAPER = [246 / 255, 245 / 255, 242 / 255];

/** This browser can play the film as a plain video at best. (What lost.ts says of it to the styles, `data-st-tape`.) */
const COVERS = typeof VideoDecoder === "undefined";

/** A part of the picture: its middle and half of what is seen of it, across and down (0..1 of the whole). */
export type View = { cx: number; cy: number; hx: number; hy: number };

/**
 * The window onto the picture: it covers the canvas, about the focus (`fx`, `fy`), with a little to spare for the pointer
 * (`give`). One near the picture's own shape loses little of it, and loses that evenly (`even`: 1): so the words keep the
 * room the film was shot to leave them. The more is lost, the further it goes to where what matters is seen best; a tall
 * one, or a very wide one, all the way. Only the start screen (`even`: 0) keeps the whole height of its picture in a window
 * wider than it (the lamp, and the person down to the shoes): the picture stands at the right there, and its left edge,
 * which is dark, goes over into the black the words stand on. On the way in the window closes in on it, as the film is seen.
 * (`covers`: not where there is only a plain video. That covers the window from the start, and so does the still it comes
 * out of; but it is held there at the same place, or the hall slides as the one goes over into the other.)
 * `film` and `canvas` are widths over heights; `tall` is how much of its height the canvas stands on the page.
 */
export function windowOn(v: View, film: number, canvas: number, tall: number, fx: number, fy: number, even: number, give: number, covers: boolean): View {
  const spare = 1 - 2.2 * give;
  const lost = Math.min(1, film / canvas);
  const back = covers ? 1 : Math.pow(lost, even - 1);
  const wide = Math.min(1, canvas / tall / film) * back;
  const high = lost * back;
  v.hx = 0.5 * spare * wide;
  v.hy = 0.5 * spare * high;
  const about = (focus: number, seen: number, half: number) => {
    const m = half + 1.05 * give;
    const best = Math.min(1 - m, Math.max(m, focus));
    return 0.5 + (best - 0.5) * (1 - even * (1 - Math.min(1, Math.max(0, (1 - seen - 0.06) / 0.19))));
  };
  v.cx = about(fx, wide, v.hx);
  v.cy = about(fy, high, v.hy);
  return v;
}

export class Picture {
  readonly gl: WebGL2RenderingContext;
  readonly slots: Slot[] = [];
  /** Two that never hold film: what stands in for it. */
  readonly stand: Slot[] = [];
  private progs = new Map<string, Program>();
  private making: Making[] = [];
  /** ...and those of the lamp's true light, which nothing waits for. */
  private later: Making[] | null = null;
  private lampDoc: LampDoc | null = null;
  private tone: WebGLTexture | null = null;
  /** Its shadows as they were and as they are (which: `cast`), and softened; what part of the picture they are in, and of which picture. */
  private casts: { t: WebGLTexture; f: WebGLFramebuffer; w: number; h: number }[] = [];
  private cast = 0;
  private turn = 0;
  private shade = { cx: 0, cy: 0, hx: 0, hy: 0, of: -1 };
  private float: boolean;
  private parallel: { COMPLETION_STATUS_KHR: number } | null;
  private vao: WebGLVertexArrayObject;
  private src: WebGLTexture;
  private planeTex: { t: [WebGLTexture, WebGLTexture, WebGLTexture]; w: number; h: number; bytes: 1 | 2 } | null = null;
  private keeps: { t: WebGLTexture; f: WebGLFramebuffer; w: number; h: number }[] = [];
  private kept = 0;
  private near: { t: WebGLTexture; f: WebGLFramebuffer };
  /** The film's strips say how things move (then how near they are has come with crisp edges); and this card can move them. */
  private crisp: boolean;
  readonly moves: boolean;
  /** The moment between two pictures: where each is looked up; how near things are then, and the second's share. And that made soft (in two turns); it is that of what was drawn last. */
  private between: { to: WebGLTexture; part: WebGLTexture; f: WebGLFramebuffer } | null = null;
  private deeps: { t: WebGLTexture; f: WebGLFramebuffer }[] = [];
  private known = false;
  private slide: { t: WebGLTexture; f: WebGLFramebuffer };
  private glows: { t: WebGLTexture; f: WebGLFramebuffer }[] = [];
  private curve: WebGLTexture | null = null;
  private lifts: Float32Array | null = null;
  private blue: WebGLTexture;
  private dust: { vao: WebGLVertexArrayObject; at: WebGLBuffer; n: number } | null = null;
  /** A few rows of a sharp still, on their way. */
  private rows: { t: WebGLTexture; w: number; h: number } | null = null;
  private drawn: Look | null = null;
  private air: Motes | null = null;
  private gone = false;
  /** The canvas, and the drawn window onto the picture (for the pointer). */
  w = 1;
  h = 1;
  view: View = { cx: 0.5, cy: 0.5, hx: 0.5, hy: 0.5 };
  /** Over how much of its width the picture comes out of the black at its left, where the window goes on past it. */
  private edge = 0;

  constructor(
    readonly canvas: HTMLCanvasElement,
    readonly doc: FilmDoc,
    /** How many frames are kept, how large they are to begin with, and the largest one is kept at. */
    private o: { slots: number; size: [number, number]; most: [number, number] }
  ) {
    const gl = canvas.getContext("webgl2", { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: "high-performance", preserveDrawingBuffer: false });
    if (!gl) throw new Error("no WebGL2");
    this.gl = gl;
    this.parallel = gl.getExtension("KHR_parallel_shader_compile");
    this.vao = gl.createVertexArray()!;
    gl.bindVertexArray(this.vao);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    gl.disable(gl.DEPTH_TEST);
    gl.disable(gl.CULL_FACE);
    gl.disable(gl.BLEND);

    this.src = this.texture(gl.RGBA8, 0, 0);
    this.blue = this.texture(gl.R8, 128, 128, gl.NEAREST, gl.REPEAT);
    this.noise(rough());
    const float = (this.float = !!gl.getExtension("EXT_color_buffer_float") || !!gl.getExtension("EXT_color_buffer_half_float"));
    this.near = this.target(float ? gl.RGBA16F : gl.RGBA8, 480, 270);
    this.slide = this.target(float ? gl.R16F : gl.R8, 960, 540);
    this.glows = [this.target(gl.RGBA8, 96, 54), this.target(gl.RGBA8, 96, 54)];
    this.crisp = !!doc.moves && !!doc.depth;
    if (this.crisp) this.deeps = [0, 1].map(() => this.target(float ? gl.RG16F : gl.RG8, 480, 270));
    if (this.crisp && float && doc.depth!.curve === "log") this.between = this.pairOf(480, 270);
    this.moves = !!this.between;
    if (doc.ungrade?.length) {
      this.curve = this.texture(gl.R16F, 256, 1);
      const u = doc.ungrade;
      const v = (this.lifts = Float32Array.from({ length: 256 }, (_, i) => {
        const x = (i / 255) * (u.length - 1);
        const k = Math.min(u.length - 2, Math.floor(x));
        return u[k] + (u[k + 1] - u[k]) * (x - k);
      }));
      gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 256, 1, gl.RED, gl.FLOAT, v);
    }
    for (let i = 0; i < 2; i++) this.stand.push(this.room(960, 540));
    this.keeps = [this.target(gl.RGBA8, ...o.size), this.target(gl.RGBA8, ...o.size)];

    for (const planes of [false, true]) {
      const x = planes ? "P" : "";
      this.make(`light${x}`, FULL, TO_LIGHT(planes, true));
      this.make(`fit${x}`, FULL, TO_LIGHT(planes, false));
      this.make(`colour${x}`, FULL, TO_COLOUR(planes));
      if (this.crisp) this.make(`edges${x}`, FULL, TO_NEAR(planes));
      else this.make(`depth${x}`, FULL, TO_DEPTH(planes));
      if (this.moves) this.make(`moves${x}`, FULL, TO_MOVE(planes));
    }
    if (this.moves) this.make("move", FULL, MOVE);
    if (this.crisp) this.make("widen", FULL, WIDEN);
    this.make("sheetY", FULL, FROM_SHEET(false));
    this.make("sheetC", FULL, FROM_SHEET(true));
    this.make("keep", FULL, KEEP);
    this.make("near", FULL, NEAR);
    this.make("slide", FULL, SLIDE);
    this.make("glow", FULL, GLOW);
    this.make("soften", FULL, SOFTEN);
    this.make("show", FULL, SHOW(false));
    if (doc.rest) {
      this.make("stillY", FULL, FROM_STILL(false));
      this.make("stillC", FULL, FROM_STILL(true));
    }
    this.make("dust", DUST_V, DUST_F);
  }

  /** Take textures for so many frames (a few at a time: the card clears each one). */
  grow(n: number) {
    while (n-- > 0 && this.slots.length < this.o.slots) this.slots.push(this.room(...this.o.size));
    return this.slots.length >= this.o.slots;
  }
  /** From now on so many: those that come new. (Fewer: the ones that go are the decoder's to choose, if they are in use.) */
  hold(n: number): Slot[] {
    this.o.slots = n;
    while (this.slots.length > n) this.scrap(this.slots[this.slots.length - 1]);
    const from = this.slots.length;
    this.grow(n);
    return this.slots.slice(from);
  }
  /** One of them fewer. */
  scrap(s: Slot) {
    this.slots.splice(this.slots.indexOf(s), 1);
    this.empty(s);
    this.hollow(s);
  }
  private hollow(s: Slot) {
    const gl = this.gl;
    for (const f of [s.fd, s.fm]) gl.deleteFramebuffer(f);
    for (const t of [s.d, s.m]) gl.deleteTexture(t);
  }
  private empty(s: Fine) {
    const gl = this.gl;
    for (const f of [s.fy, s.fc]) gl.deleteFramebuffer(f);
    for (const t of [s.y, s.c]) gl.deleteTexture(t);
  }
  /** A slot takes the size of the film that goes into it (it may change midway: see Player). */
  private suit(s: Slot, film: Layout) {
    const w = this.wide(film);
    const h = Math.min(film.size[1], this.o.most[1]);
    if (s.w !== w || s.h !== h) {
      this.empty(s);
      Object.assign(s, this.sheets(w, h));
    }
    const d = this.crisp ? film.depth : null;
    if (!d || (s.dw === d.w && s.dh === d.h)) return;
    this.hollow(s);
    Object.assign(s, this.deep(d.w, d.h));
  }
  /** How wide it is kept. */
  wide(film: Layout) {
    return Math.min(film.size[0], this.o.most[0]);
  }
  /** Bytes in textures. */
  get memory() {
    return this.slots.reduce((n, s) => n + s.w * s.h * 1.5 + s.dw * s.dh * (s.m ? 2 : 1), 0);
  }

  /* ---- making things -------------------------------------------------------- */

  private texture(format: number, w: number, h: number, filter?: number, wrap?: number): WebGLTexture {
    const gl = this.gl;
    const t = gl.createTexture()!;
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, filter ?? gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filter ?? gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, wrap ?? gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, wrap ?? gl.CLAMP_TO_EDGE);
    if (w) gl.texStorage2D(gl.TEXTURE_2D, 1, format, w, h);
    return t;
  }
  private frameOf(t: WebGLTexture): WebGLFramebuffer {
    const gl = this.gl;
    const f = gl.createFramebuffer()!;
    gl.bindFramebuffer(gl.FRAMEBUFFER, f);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
    return f;
  }
  private target(format: number, w: number, h: number) {
    const t = this.texture(format, Math.round(w), Math.round(h));
    return { t, f: this.frameOf(t), w, h };
  }
  /** Two pictures drawn at once: where to look, and what is there (none: this card won't have it). */
  private pairOf(w: number, h: number) {
    const gl = this.gl;
    const to = this.texture(gl.RGBA16F, w, h);
    const part = this.texture(gl.RG16F, w, h);
    const f = this.frameOf(to);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT1, gl.TEXTURE_2D, part, 0);
    gl.drawBuffers([gl.COLOR_ATTACHMENT0, gl.COLOR_ATTACHMENT1]);
    const good = gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE;
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    return good ? { to, part, f } : null;
  }
  /** Textures for one frame. */
  room(w: number, h: number): Slot {
    return { ...this.sheets(w, h), ...this.deep(480, 270) };
  }
  private deep(dw: number, dh: number) {
    const gl = this.gl;
    const d = this.texture(gl.R8, dw, dh);
    const m = this.moves ? this.texture(gl.RG16F, dw >> 1, dh >> 1) : null;
    return { d, fd: this.frameOf(d), m, fm: m && this.frameOf(m), dw, dh, goes: false };
  }
  /** ...and for a sharp still; its rows from `row` on; and let go of. */
  fine(w: number, h: number): Fine {
    return this.sheets(w, h);
  }
  /** `n` rows of a picture from `row` on, where the shaders can read them. */
  private rowsOf(img: ImageBitmap, row: number, n: number) {
    const gl = this.gl;
    const w = img.width;
    if (!this.rows || this.rows.w !== w || this.rows.h < n) {
      if (this.rows) gl.deleteTexture(this.rows.t);
      this.rows = { t: this.texture(gl.RGBA8, w, n), w, h: n };
    }
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, this.rows.t);
    gl.pixelStorei(gl.UNPACK_SKIP_ROWS, row);
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, w, n, gl.RGBA, gl.UNSIGNED_BYTE, img);
    gl.pixelStorei(gl.UNPACK_SKIP_ROWS, 0);
    return this.rows;
  }
  strip(to: Fine, img: ImageBitmap, row: number, n: number) {
    if (this.gone) return;
    const gl = this.gl;
    const { w } = to;
    const rows = this.rowsOf(img, row, n);
    for (const [key, f, k] of [
      ["stillY", to.fy, 1],
      ["stillC", to.fc, 2],
    ] as const) {
      const u = this.use(key);
      this.bind(0, rows.t, u.uSrc);
      gl.uniform1f(u.uRow, row / k);
      gl.uniform4f(u.uTo, w / k, n / k, k / w, k / rows.h);
      gl.bindFramebuffer(gl.FRAMEBUFFER, f);
      gl.viewport(0, row / k, w / k, n / k);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  }
  drop(s: Fine) {
    if (!this.gone) this.empty(s);
  }

  /* ---- the lamp in the reader's hand ------------------------------------------ */

  /**
   * Can the lamp be lit truly here? Asked again and again: the first time its shaders are begun (beside the page); once
   * they are done they are used, where nobody sees it (`now`: just now nothing moves that it could hold up).
   */
  lamplight(doc: LampDoc, l: Look, now: boolean): boolean {
    if (!this.float || this.gone) return false;
    if (!this.later) {
      this.lampDoc = doc;
      const was = this.making;
      this.making = [];
      this.make("surface", FULL, SURFACE);
      this.make("meet", FULL, MEET);
      this.make("cast", FULL, CAST);
      this.make("ease", FULL, EASE);
      this.make("lit", FULL, SHOW(true));
      this.later = this.making;
      this.making = was;
      this.tone = this.tones(doc);
    }
    if (!this.later.length) return true;
    if (!now || !this.parallel || this.later.some((m) => !this.gl.getProgramParameter(m.p, this.parallel!.COMPLETION_STATUS_KHR))) return false;
    try {
      this.later = this.done(this.later, true);
    } catch {
      // (Not on this card: the simple lamp stays.)
      this.float = false;
      return false;
    }
    // (A program's first use is not free, however ready it says it is.)
    const some = this.surfaces(16, 9);
    this.meet(some);
    const at = this.target(this.gl.RGBA8, 64, 36);
    this.aside({ ...l, lit: some, truth: 1, lamp: 1 }, null, 64, 36, at.f);
    this.leave(some);
    this.gl.deleteFramebuffer(at.f);
    this.gl.deleteTexture(at.t);
    this.shadowRoom();
    return true;
  }
  /** The studio's curve and its way back, as a table; and the film's own under them (its first 256; glsl.ts, LAMP). */
  private tones(doc: LampDoc) {
    const gl = this.gl;
    const { curve, span } = doc;
    const N = 1024;
    const m = curve.length - 1;
    const v = new Float32Array(3 * N).fill(1);
    if (this.lifts) v.set(this.lifts, 2 * N);
    for (let i = 0; i < N; i++) {
      const x = (i / (N - 1)) * m;
      const k = Math.min(m - 1, Math.floor(x));
      v[i] = curve[k] + (curve[k + 1] - curve[k]) * (x - k);
    }
    for (let i = 0, k = 0; i < N; i++) {
      const y = i / (N - 1);
      while (k < m - 1 && curve[k + 1] < y) k++;
      const f = Math.min(1, Math.max(0, (y - curve[k]) / Math.max(1e-7, curve[k + 1] - curve[k])));
      v[N + i] = span[0] + ((k + f) / m) * (span[1] - span[0]);
    }
    const t = this.texture(gl.R16F, N, 3);
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, N, 3, gl.RED, gl.FLOAT, v);
    return t;
  }
  /** Room for what one picture is made of. */
  surfaces(w: number, h: number): Lit {
    const gl = this.gl;
    const matt = this.texture(gl.RGBA8, w, h);
    const make = this.texture(gl.RGBA8, w, h);
    const far = this.texture(gl.RG16F, w, h);
    return { matt, make, far, fm: this.frameOf(matt), fk: this.frameOf(make), ff: this.frameOf(far), w, h, of: -1 };
  }
  /** Some rows of one of its four pictures (`tile`: 0..3), to where they belong. */
  lay(to: Lit, img: ImageBitmap, tile: number, row: number, n: number, doc: LampDoc) {
    if (this.gone) return;
    const gl = this.gl;
    const rows = this.rowsOf(img, tile * to.h + row, n);
    const u = this.use("surface");
    this.bind(0, rows.t, u.uSrc);
    gl.uniform1f(u.uRow, row);
    gl.uniform3f(u.uFar, doc.far, Math.log2(doc.far / doc.near), doc.folds);
    const part = (k: number, f: WebGLFramebuffer, r: boolean, g: boolean, b: boolean, a: boolean) => {
      gl.uniform1i(u.uPart, k);
      gl.bindFramebuffer(gl.FRAMEBUFFER, f);
      gl.viewport(0, row, to.w, n);
      gl.colorMask(r, g, b, a);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    };
    if (tile === 0) part(0, to.fm, true, true, true, false);
    else if (tile === 1) part(1, to.fk, false, false, true, true);
    else if (tile === 2) part(2, to.fk, true, true, false, false);
    else {
      part(3, to.fm, false, false, false, true);
      part(4, to.ff, true, true, true, true);
    }
    gl.colorMask(true, true, true, true);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  }
  /** Once all of it lies there: where two things, or two sides of one, meet (glsl.ts, MEET). */
  meet(on: Lit) {
    if (this.gone) return;
    const gl = this.gl;
    const { w, h } = on;
    const was = [this.target(gl.RGBA8, w, h), this.target(gl.RG16F, w, h)];
    [on.fk, on.ff].forEach((from, i) => {
      gl.bindFramebuffer(gl.READ_FRAMEBUFFER, from);
      gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, was[i].f);
      gl.blitFramebuffer(0, 0, w, h, 0, 0, w, h, gl.COLOR_BUFFER_BIT, gl.NEAREST);
    });
    const u = this.use("meet");
    this.bind(0, was[0].t, u.uMake);
    this.bind(1, was[1].t, u.uZ);
    this.bind(2, on.matt, u.uMatt);
    [on.fk, on.ff].forEach((to, i) => {
      gl.uniform1i(u.uPart, i);
      this.pass(to, w, h, u);
    });
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    for (const t of was) {
      gl.deleteFramebuffer(t.f);
      gl.deleteTexture(t.t);
    }
  }
  leave(l: Lit) {
    if (this.gone) return;
    for (const f of [l.fm, l.fk, l.ff]) this.gl.deleteFramebuffer(f);
    for (const t of [l.matt, l.make, l.far]) this.gl.deleteTexture(t);
  }
  /** Where the lamp hangs, on what, and how the picture is seen, for a shader that asks. */
  private lampTo(u: Program["u"], l: Look, on: Lit) {
    const gl = this.gl;
    this.bind(12, on.make, u.uMake);
    this.bind(13, on.far, u.uZ);
    gl.uniform4fv(u.uHeld, l.held);
    gl.uniform4f(u.uLens, l.lens[0], l.lens[1], l.lens[2], this.lampDoc!.pool);
  }
  /** Room for its shadows: half the canvas's size (or less, on a large one). */
  private shadowRoom() {
    const { gl } = this;
    const k = Math.max(2, this.w / 960);
    const w = Math.max(1, Math.round(this.w / k));
    const h = Math.max(1, Math.round(this.h / k));
    if (this.casts[0]?.w === w && this.casts[0].h === h) return;
    for (const c of this.casts) {
      gl.deleteFramebuffer(c.f);
      gl.deleteTexture(c.t);
    }
    this.casts = [0, 1, 2, 3].map(() => this.target(gl.RG16F, w, h));
    this.shade.of = -1;
  }
  /** The shadows it throws: this frame's few steps on top of what is known, and softened. They lie in the picture, not in the window: so they stay true while it gives under the pointer. */
  private shadows(l: Look, on: Lit) {
    const gl = this.gl;
    this.shadowRoom();
    const v = this.view;
    const r = this.shade;
    const spare = 2 * QUIET.give;
    const fresh = r.of !== on.of || Math.abs(r.cx - v.cx) + Math.abs(r.cy - v.cy) > 0.5 * QUIET.give || Math.abs(r.hx - v.hx - spare) + Math.abs(r.hy - v.hy - spare) > 1e-5;
    if (fresh) this.shade = { cx: v.cx, cy: v.cy, hx: v.hx + spare, hy: v.hy + spare, of: on.of };
    const { w, h } = this.casts[0];
    let u = this.use("cast");
    this.lampTo(u, l, on);
    this.bind(6, this.blue, u.uBlue);
    this.bind(14, this.casts[this.cast].t, u.uWas);
    this.cast = 1 - this.cast;
    this.turn = (this.turn + 1) & 1023;
    gl.uniform4f(u.uShade, this.shade.cx, this.shade.cy, this.shade.hx, this.shade.hy);
    gl.uniform2f(u.uKeep, fresh ? 0 : l.keep, this.turn);
    this.pass(this.casts[this.cast].f, w, h, u);
    for (const [from, to, y] of [
      [this.cast, 2, 0],
      [2, 3, 1],
    ]) {
      u = this.use("ease");
      this.bind(14, this.casts[from].t, u.uSrc);
      gl.uniform2f(u.uWay, 1 - y, y);
      this.pass(this.casts[to].f, w, h, u);
    }
  }

  private sheets(w: number, h: number) {
    const gl = this.gl;
    const y = this.texture(gl.R8, w, h);
    const c = this.texture(gl.RG8, w >> 1, h >> 1);
    return { y, c, fy: this.frameOf(y), fc: this.frameOf(c), w, h };
  }

  private make(key: string, vert: string, frag: string) {
    const gl = this.gl;
    const sh = (type: number, s: string) => {
      const o = gl.createShader(type)!;
      gl.shaderSource(o, s);
      gl.compileShader(o);
      return o;
    };
    const p = gl.createProgram()!;
    const vs = sh(gl.VERTEX_SHADER, vert);
    const fs = sh(gl.FRAGMENT_SHADER, frag);
    gl.attachShader(p, vs);
    gl.attachShader(p, fs);
    gl.linkProgram(p);
    this.making.push({ key, p, vs, fs });
  }
  /** Are the shaders built? (They are built beside the page, never in its way.) `now`: wait for them. */
  built(now = false): boolean {
    this.making = this.done(this.making, now);
    return !this.making.length;
  }
  /** Those that aren't. */
  private done(some: Making[], now: boolean): Making[] {
    const gl = this.gl;
    const x = this.parallel;
    return some.filter((m) => {
      if (!now && x && !gl.getProgramParameter(m.p, x.COMPLETION_STATUS_KHR)) return true;
      if (!gl.getProgramParameter(m.p, gl.LINK_STATUS)) {
        if (gl.isContextLost()) return false;
        throw new Error(`${m.key}: ${gl.getProgramInfoLog(m.p) || gl.getShaderInfoLog(m.fs) || gl.getShaderInfoLog(m.vs)}`);
      }
      const u: Program["u"] = {};
      const n = gl.getProgramParameter(m.p, gl.ACTIVE_UNIFORMS) as number;
      for (let i = 0; i < n; i++) {
        const name = gl.getActiveUniform(m.p, i)!.name;
        u[name] = gl.getUniformLocation(m.p, name);
      }
      gl.deleteShader(m.vs);
      gl.deleteShader(m.fs);
      this.progs.set(m.key, { p: m.p, u });
      return false;
    });
  }

  private use(key: string): Program["u"] {
    const g = this.progs.get(key)!;
    this.gl.useProgram(g.p);
    return g.u;
  }
  private bind(unit: number, t: WebGLTexture | null, at: WebGLUniformLocation | null | undefined) {
    if (!at) return;
    const gl = this.gl;
    gl.activeTexture(gl.TEXTURE0 + unit);
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.uniform1i(at, unit);
  }
  /** Draw over all of a target. `sx`, `sy`: what one of its pixels is, in what it samples (default: all of it). */
  private pass(f: WebGLFramebuffer | null, w: number, h: number, u: Program["u"], sx = 1 / w, sy = 1 / h) {
    const gl = this.gl;
    gl.bindFramebuffer(gl.FRAMEBUFFER, f);
    gl.viewport(0, 0, w, h);
    if (u.uTo) gl.uniform4f(u.uTo, w, h, sx, sy);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }

  /** The noise that hides the last of the steps. */
  noise(v: Uint8Array) {
    const gl = this.gl;
    if (this.gone) return;
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, this.blue);
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 128, 128, gl.RED, gl.UNSIGNED_BYTE, v);
  }

  /* ---- a frame into its textures --------------------------------------------- */

  /** A decoder's picture (or a video's), as it comes. `film`: how it is laid out (none: it is only a picture). */
  frame(to: Slot, from: VideoFrame | HTMLVideoElement, film: Layout | null) {
    if (this.gone) return;
    const gl = this.gl;
    if (film) this.suit(to, film);
    // Its colours were made by the browser already: does it make them as it should?
    const made = film && !(from instanceof HTMLVideoElement) && /^(RGB|BGR)/.test(from.format ?? "");
    if (made) this.weak ??= this.tried();
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, this.src);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, from as unknown as TexImageSource);
    const way = film && this.learn(film, "format" in from ? from.format : null);
    this.split(to, "", [this.src], film, 1, false, made ? this.weak! : 0, way);
  }
  private weak: number | null = null;
  /** A picture made by hand goes the same way (spread.ts `weak`). */
  private tried() {
    const gl = this.gl;
    const n = 64;
    const data = new Uint8Array(n * n * 1.5).fill(128);
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) data[y * n + x] = TRY[x < n / 2 ? 0 : 1][0];
    for (let y = 0; y < n / 2; y++) for (let x = 0; x < n / 2; x++) data[n * n + (y * n) / 2 + x] = TRY[x < n / 4 ? 0 : 1][1];
    let f: VideoFrame | null = null;
    try {
      f = new VideoFrame(data, { format: "I420", codedWidth: n, codedHeight: n, timestamp: 0, colorSpace: { primaries: "bt709", transfer: "bt709", matrix: "bt709", fullRange: false } });
      gl.activeTexture(gl.TEXTURE0);
      gl.bindTexture(gl.TEXTURE_2D, this.src);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, f);
      const px = this.peek(0, n / 2, n, 1);
      return weak([px[4 * 12 + 2], px[4 * 52 + 2]]);
    } catch {
      return 0;
    } finally {
      f?.close();
    }
  }

  /**
   * What the way through the browser has done to a film's pictures (spread.ts). It is read off the first of them, and
   * where those don't tell off later ones, more and more seldom: a card that is read from is held up, and the page with it.
   * (What is coded alike comes alike: the start screen's pictures needn't be asked what the film's have told already. They
   * come when the card has most to do, and it would take half a second to answer.)
   */
  private learn(film: Layout, format: string | null): Way {
    const key = `${film.codec} ${film.coded} ${format}`;
    const way = this.ways.get(key) ?? { lost: null, spread: null, seen: 0 };
    this.ways.set(key, way);
    if (film.depth && (way.lost === null || !way.spread) && !(way.seen & (way.seen - 1)) && way.seen < 2048) {
      const [a, b] = this.telling(film);
      const strip = this.peek(...a);
      this.told(way, strip, a, () => this.peek(...b), b);
    }
    way.seen++;
    return way;
  }
  /** Where a picture tells: most of its strip; and some rows in its middle (nothing in the strip that goes by itself: the picture has colours too). */
  private telling({ depth: d, size }: Layout): [Patch, Patch] {
    return [
      [0, d!.y + 8, d!.w * 4, d!.rows - 16],
      [size[0] >> 2, ((size[1] - 64) >> 2) * 2, size[0] >> 1, 64],
    ];
  }
  private told(way: Way, strip: Uint8Array, a: Patch, picture: () => Uint8Array, b: Patch) {
    way.lost ??= taken(strip);
    if (way.lost !== null) this.lost = way.lost;
    way.spread ??= spread(strip, a[2], a[3]) ?? spread(picture(), b[2], b[3]);
  }
  private ways = new Map<string, Way>();

  /**
   * The very first picture of a kind is asked without holding anybody up: the card puts its pixels where they can be fetched
   * once it gets to it (behind the start screen it is busiest: a tenth of a second here, half a one on a phone). Until then
   * that picture, and those after it, wait for the answer (decode.ts `Intake`), and the page goes on. (None: it is known.)
   */
  unsure(from: VideoFrame, film: Layout): Promise<void> | null {
    const key = `${film.codec} ${film.coded} ${from.format}`;
    if (this.gone || !film.depth || this.ways.has(key)) return null;
    const asked = this.asking.get(key);
    if (asked) return asked;
    const gl = this.gl;
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, this.src);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, from as unknown as TexImageSource);
    const [a, b] = this.telling(film);
    const [n, m] = [a, b].map(([, , w, h]) => w * h * 4);
    const buf = gl.createBuffer();
    const f = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, f);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, this.src, 0);
    const can = gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE;
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, buf);
    gl.bufferData(gl.PIXEL_PACK_BUFFER, n + m, gl.STREAM_READ);
    if (can) {
      gl.readPixels(...a, gl.RGBA, gl.UNSIGNED_BYTE, 0);
      gl.readPixels(...b, gl.RGBA, gl.UNSIGNED_BYTE, n);
    }
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.deleteFramebuffer(f);
    const sync = can ? gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0) : null;
    gl.flush();
    const till = performance.now() + 1500;
    const answer = new Promise<void>((done) => {
      const look = () => {
        const is = sync && !this.gone ? gl.clientWaitSync(sync, 0, 0) : gl.WAIT_FAILED;
        if (is === gl.TIMEOUT_EXPIRED && performance.now() < till) return void setTimeout(look, 5);
        this.asking.delete(key);
        // (If it has failed, or never answers, `learn` asks in the old way, with the next picture.)
        if (!this.gone && (is === gl.CONDITION_SATISFIED || is === gl.ALREADY_SIGNALED)) {
          const all = new Uint8Array(n + m);
          gl.bindBuffer(gl.PIXEL_PACK_BUFFER, buf);
          gl.getBufferSubData(gl.PIXEL_PACK_BUFFER, 0, all);
          gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
          const way: Way = { lost: null, spread: null, seen: 1 };
          this.told(way, all.subarray(0, n), a, () => all.subarray(n), b);
          this.ways.set(key, way);
        }
        gl.deleteSync(sync);
        gl.deleteBuffer(buf);
        done();
      };
      setTimeout(look, 5);
    });
    this.asking.set(key, answer);
    return answer;
  }
  private asking = new Map<string, Promise<void>>();
  /** (Where one doesn't tell, it is as the last one was.) */
  private lost = 0;
  /** Some of the pixels of what came last. */
  private peek(x: number, y: number, w: number, h: number) {
    const gl = this.gl;
    const a = new Uint8Array(w * h * 4);
    const f = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, f);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, this.src, 0);
    if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE) gl.readPixels(x, y, w, h, gl.RGBA, gl.UNSIGNED_BYTE, a);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.deleteFramebuffer(f);
    return a;
  }

  /** The same from its three planes (decoded by the processor). */
  planes(to: Slot, data: Uint8Array, at: PlaneLayout[], w: number, h: number, bytes: 1 | 2, full: boolean, film: Layout) {
    if (this.gone) return;
    const gl = this.gl;
    this.suit(to, film);
    const cw = (w + 1) >> 1;
    const ch = (h + 1) >> 1;
    if (this.planeTex && (this.planeTex.w !== w || this.planeTex.h !== h || this.planeTex.bytes !== bytes)) {
      for (const t of this.planeTex.t) gl.deleteTexture(t);
      this.planeTex = null;
    }
    // (Ten bits: the two bytes of each side by side. A linear mix of them is that of the numbers they make.)
    const [kind, format] = bytes === 2 ? [gl.RG8, gl.RG] : [gl.R8, gl.RED];
    this.planeTex ??= { t: [this.texture(kind, w, h), this.texture(kind, cw, ch), this.texture(kind, cw, ch)], w, h, bytes };
    for (let i = 0; i < 3; i++) {
      gl.activeTexture(gl.TEXTURE0);
      gl.bindTexture(gl.TEXTURE_2D, this.planeTex.t[i]);
      gl.pixelStorei(gl.UNPACK_ROW_LENGTH, at[i].stride / bytes);
      gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, i ? cw : w, i ? ch : h, format, gl.UNSIGNED_BYTE, data, at[i].offset);
    }
    gl.pixelStorei(gl.UNPACK_ROW_LENGTH, 0);
    this.split(to, "P", this.planeTex.t, film, bytes, full);
  }

  private split(to: Slot, x: "" | "P", from: WebGLTexture[], film: Layout | null, bytes = 1, full = false, weak = 0, way: Way | null = null) {
    const gl = this.gl;
    const [W, H] = film ? film.size : [to.w, to.h];
    const kx = film ? W / film.coded[0] : 1;
    const ky = film ? H / film.coded[1] : 1;
    const lost = way ? (way.lost ?? this.lost) : 0;
    const across = way?.spread?.across ?? MEAN;
    const down = way?.spread?.down ?? MEAN;
    const start = (key: string) => {
      const u = this.use(key + x);
      this.bind(0, from[0], u.uSrc);
      if (u.uMend) gl.uniform4f(u.uMend, 1 + lost, OFF[0] * lost, OFF[1] * lost, OFF[2] * lost);
      if (u.uWeak) gl.uniform1f(u.uWeak, weak);
      if (u.uAcross) gl.uniform4f(u.uAcross, ...across);
      if (u.uDown) gl.uniform4f(u.uDown, ...down);
      if (from.length > 1) {
        this.bind(1, from[1], u.uSrcU);
        this.bind(2, from[2], u.uSrcV);
        const top = bytes === 2 ? 1023 : 255;
        const k = bytes === 2 ? 4 : 1;
        if (u.uRange) gl.uniform4f(u.uRange, full ? 0 : (16 * k) / top, full ? 1 : top / (219 * k), full ? 1 : top / (224 * k), (128 * k) / top);
        if (u.uBits) gl.uniform3f(u.uBits, 255 / top, bytes === 2 ? 65280 / top : 0, bytes === 2 ? 1 / 255 : 0);
      }
      return u;
    };
    this.pass(to.fy, to.w, to.h, start(W === to.w && H === to.h ? "light" : "fit"), kx / to.w, ky / to.h);
    this.pass(to.fc, to.w >> 1, to.h >> 1, start("colour"), kx / (to.w >> 1), ky / (to.h >> 1));
    const d = film?.depth;
    if (d) {
      let u = start(this.crisp ? "edges" : "depth");
      gl.uniform4i(u.uStrips, d.y, d.w, d.h, d.rows);
      this.pass(to.fd, to.dw, to.dh, u);
      to.goes = !!to.fm;
      if (!to.fm) return;
      u = start("moves");
      gl.uniform4i(u.uStrips, d.y, d.w, d.h, d.rows);
      gl.uniform1f(u.uTop, this.doc.moves!.top);
      this.pass(to.fm, to.dw >> 1, to.dh >> 1, u);
    } else this.flat(to);
  }
  private flat(to: Slot) {
    const gl = this.gl;
    to.goes = false;
    gl.clearColor(0, 0, 0, 1);
    for (const f of [to.fd, to.fm]) {
      if (!f) continue;
      gl.bindFramebuffer(gl.FRAMEBUFFER, f);
      gl.clear(gl.COLOR_BUFFER_BIT);
    }
  }

  /** A small picture off a sheet, into a slot, softly. */
  fromSheet(to: Slot, sheet: WebGLTexture, x: number, y: number, w: number, h: number) {
    if (this.gone) return;
    const gl = this.gl;
    for (const [key, f, tw, th] of [
      ["sheetY", to.fy, to.w, to.h],
      ["sheetC", to.fc, to.w >> 1, to.h >> 1],
    ] as const) {
      const u = this.use(key);
      this.bind(0, sheet, u.uSrc);
      gl.uniform4f(u.uCell, x, y, w, h);
      this.pass(f, tw, th, u);
    }
    this.flat(to);
  }
  sheet(img: ImageBitmap): WebGLTexture {
    const gl = this.gl;
    const t = this.texture(gl.RGBA8, 0, 0);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, img);
    return t;
  }
  free(t: WebGLTexture) {
    this.gl.deleteTexture(t);
  }

  /* ---- the screen -------------------------------------------------------------- */

  /** The canvas's own size, in pixels. (It is empty then: draw at once.) */
  size(w: number, h: number) {
    this.w = this.canvas.width = Math.max(1, Math.round(w));
    this.h = this.canvas.height = Math.max(1, Math.round(h));
  }

  /** The film is about to cut: what is on the screen stays, to fade from. */
  keep() {
    const l = this.drawn;
    if (!l || this.gone) return false;
    const gl = this.gl;
    if (this.crisp && !this.known) this.moment(l);
    // (First of all: a texture that is made is bound where the shader is about to look for the picture.)
    let to = this.keeps[1 - this.kept];
    if (to.w < l.a.w) {
      gl.deleteFramebuffer(to.f);
      gl.deleteTexture(to.t);
      to = this.keeps[1 - this.kept] = this.target(gl.RGBA8, l.a.w, l.a.h);
    }
    const u = this.use("keep");
    this.pair(u, l);
    this.depths(u, l);
    this.pass(to.f, to.w, to.h, u);
    this.kept = 1 - this.kept;
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    return true;
  }

  private pair(u: Program["u"], l: Look) {
    this.bind(0, l.a.y, u.uY0);
    this.bind(1, l.a.c, u.uC0);
    this.bind(2, l.b.y, u.uY1);
    this.bind(3, l.b.c, u.uC1);
    this.bind(4, this.keeps[this.kept].t, u.uWas);
    if (u.uMix) this.gl.uniform2f(u.uMix, l.mix, l.was);
    if (u.uLifted) this.gl.uniform1f(u.uLifted, this.curve && !l.plain ? 1 : 0);
    if (u.uWide) {
      this.gl.uniform1f(u.uWide, l.wide);
      if (l.wide) this.gl.uniform3fv(u["uHang[0]"], l.hang);
    }
    if (u.uMoved) this.gl.uniform1f(u.uMoved, l.moved ? 1 : 0);
    this.bind(7, this.between?.to ?? this.blue, u.uMove);
    this.bind(11, this.curve, u.uCurve);
  }
  private depths(u: Program["u"], l: Look) {
    this.bind(5, l.a.d, u.uD0);
    this.bind(6, l.b.d, u.uD1);
    this.bind(8, this.deeps[1]?.t ?? this.blue, u.uDeep);
    if (u.uSoft) this.gl.uniform1f(u.uSoft, this.crisp ? 1 : 0);
  }
  /** Both pictures moved to the moment between them (if they are to be), and how near everything is then, soft. */
  private moment(l: Look) {
    const gl = this.gl;
    const d = this.doc.depth!;
    const { between } = this;
    const moved = l.moved && between;
    if (moved) {
      const u = this.use("move");
      const [W, H] = this.doc.size;
      this.bind(0, l.a.d, u.uD0);
      this.bind(1, l.b.d, u.uD1);
      this.bind(2, l.a.m, u.uM0);
      this.bind(3, l.b.m, u.uM1);
      gl.uniform4fv(u["uGo[0]"], l.go);
      gl.uniform4f(u.uWide, l.wide2[0], (l.wide2[0] * H) / W, l.wide2[1], (l.wide2[1] * H) / W);
      gl.uniform4f(u.uWhen, l.mix, l.steps, d.far, Math.log2(d.far / d.near));
      this.pass(between.f, 480, 270, u);
    }
    for (const y of [0, 1]) {
      const u = this.use("widen");
      this.bind(0, y ? this.deeps[0].t : moved ? between.part : l.a.d, u.uD0);
      this.bind(1, l.b.d, u.uD1);
      gl.uniform3f(u.uWay, 1 - y, y, y || moved ? 0 : l.mix);
      this.pass(this.deeps[y].f, 480, 270, u);
    }
    this.known = true;
  }

  private frameUp(l: Look) {
    const [W, H] = this.doc.size;
    const v = windowOn(this.view, W / H, this.w / this.h, l.tall, l.fx, l.fy, l.even, QUIET.give, COVERS);
    this.edge = Math.min(0.16, Math.max(0, 3 * (v.hx - v.cx)));
  }

  /** The whole picture's width as it is drawn, in the canvas's pixels. */
  get across() {
    return this.w / (2 * this.view.hx);
  }

  /** Draw it (`to`: somewhere else than on the screen). */
  draw(l: Look, motes: Motes | null, to: WebGLFramebuffer | null = null) {
    if (this.gone) return;
    const gl = this.gl;
    this.drawn = l;
    this.air = motes;
    this.known = false;
    this.frameUp(l);
    const v = this.view;
    const d = this.doc.depth;

    // How near everything is, small.
    const depth = !!d && (l.px !== 0 || l.py !== 0 || l.lamp > 0.001 || l.dust > 0.001);
    if (d && (depth || l.moved)) {
      if (this.crisp) this.moment(l);
      const u = this.use("near");
      this.pair(u, l);
      this.depths(u, l);
      gl.uniform4f(u.uDepth, d.curve === "log" ? 0 : d.curve === "inverse" ? 1 : 2, Math.log2(d.far / d.near), ONE / d.near, ONE / d.far);
      this.pass(this.near.f, 480, 270, u);
    }
    const dusty = !!motes && l.dust > 0.001 && motes.count > 0;
    if (dusty) {
      let u = this.use("glow");
      this.pair(u, l);
      this.pass(this.glows[0].f, 96, 54, u);
      for (const [from, to, x, y] of [
        [0, 1, 1, 0],
        [1, 0, 0, 1],
      ]) {
        u = this.use("soften");
        this.bind(0, this.glows[from].t, u.uSrc);
        gl.uniform2f(u.uWay, x, y);
        this.pass(this.glows[to].f, 96, 54, u);
      }
    }

    const gx = depth ? -l.px * QUIET.give : 0;
    const gy = depth ? -l.py * QUIET.give * 0.62 * (this.doc.size[0] / this.doc.size[1]) : 0;
    if (gx || gy) {
      const u = this.use("slide");
      this.bind(5, this.near.t, u.uN);
      gl.uniform4f(u.uView, v.cx, v.cy, v.hx, v.hy);
      gl.uniform2f(u.uGive, gx, gy);
      gl.uniform1f(u.uStill, STILL);
      this.pass(this.slide.f, 960, 540, u);
    }
    const shape = this.w / (this.h * l.tall);
    const lit = depth && l.lamp > 0.001 && l.truth > 0 ? l.lit : null;
    if (lit) this.shadows(l, lit);
    const u = this.use(lit ? "lit" : "show");
    if (lit) {
      const { warm, span } = this.lampDoc!;
      this.lampTo(u, l, lit);
      this.bind(11, lit.matt, u.uMatt);
      this.bind(14, this.casts[3].t, u.uCast);
      gl.uniform4f(u.uShade, this.shade.cx, this.shade.cy, this.shade.hx, this.shade.hy);
      this.bind(15, this.tone, u.uTone);
      gl.uniform4f(u.uTrue, warm[0], warm[1], warm[2], l.truth);
      gl.uniform2f(u.uSpan, span[0], span[1] - span[0]);
    }
    this.pair(u, l);
    this.bind(5, this.near.t, u.uN);
    this.bind(6, this.blue, u.uBlue);
    this.bind(8, this.slide.t, u.uSlide);
    gl.uniform4f(u.uView, v.cx, v.cy, v.hx, v.hy);
    gl.uniform2f(u.uSize, l.a.w, l.a.h);
    // How many of the canvas's pixels one of the film's takes. (A stand-in stays soft: there is nothing in it to sharpen.)
    const sharp = (w: number) => 0.16 + 0.34 * Math.min(1, Math.max(0, (this.across / w - 0.95) / 0.7));
    gl.uniform1f(u.uSharp, sharp(this.stand.includes(l.a) ? this.doc.size[0] : l.a.w));
    const fine = l.clear > 0 ? l.fine : null;
    this.bind(9, (fine ?? l.a).y, u.uY2);
    this.bind(10, (fine ?? l.a).c, u.uC2);
    gl.uniform4f(u.uFine, fine ? l.clear : 0, fine?.w ?? 1, fine?.h ?? 1, fine ? sharp(fine.w) : 0);
    gl.uniform2f(u.uGive, gx, gy);
    gl.uniform1f(u.uStill, STILL);
    gl.uniform4f(u.uLamp, l.lx, l.ly, depth ? l.lamp : 0, shape);
    gl.uniform1f(u.uHush, l.hush);
    gl.uniform1f(u.uEdge, this.edge);
    gl.uniform4f(u.uPaper, PAPER[0], PAPER[1], PAPER[2], l.paper);
    const f = l.still ? 0 : Math.floor(l.time * 60);
    gl.uniform4f(u.uNoise, (f * 47) & 127, (f * 101) & 127, QUIET.grain * l.grain, 1 / 255);
    this.pass(to, this.w, this.h, u);

    if (dusty && motes) this.drawDust(l, motes, gx, gy, shape);
  }

  private drawDust(l: Look, m: Motes, gx: number, gy: number, shape: number) {
    const gl = this.gl;
    if (!this.dust || this.dust.n !== m.count) {
      const vao = gl.createVertexArray()!;
      const at = gl.createBuffer()!;
      gl.bindVertexArray(vao);
      gl.bindBuffer(gl.ARRAY_BUFFER, at);
      gl.bufferData(gl.ARRAY_BUFFER, m.data.byteLength, gl.DYNAMIC_DRAW);
      const size = MOTE_FLOATS * 4;
      gl.enableVertexAttribArray(0);
      gl.vertexAttribPointer(0, 4, gl.FLOAT, false, size, 0);
      gl.vertexAttribDivisor(0, 1);
      gl.enableVertexAttribArray(1);
      gl.vertexAttribPointer(1, 3, gl.FLOAT, false, size, 16);
      gl.vertexAttribDivisor(1, 1);
      this.dust = { vao, at, n: m.count };
    }
    const v = this.view;
    const u = this.use("dust");
    gl.bindVertexArray(this.dust.vao);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.dust.at);
    gl.bufferSubData(gl.ARRAY_BUFFER, 0, m.data);
    this.bind(0, this.near.t, u.uN);
    this.bind(1, this.glows[0].t, u.uGlow);
    gl.uniform4f(u.uTo, this.w, this.h, 1 / this.w, 1 / (this.h * l.tall));
    gl.uniform4f(u.uView, v.cx, v.cy, v.hx, v.hy);
    gl.uniform4f(u.uLamp, l.lx, l.ly, l.lamp, shape);
    gl.uniform2f(u.uGive, gx, gy);
    gl.uniform1f(u.uStill, STILL);
    gl.uniform1f(u.uDust, l.dust * (1 - l.paper));
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE);
    gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, m.count);
    gl.disable(gl.BLEND);
    gl.bindVertexArray(this.vao);
  }

  /** The last picture again (the canvas has a new size). */
  again() {
    if (this.drawn) this.draw(this.drawn, this.air);
  }

  /** Drawn at another size, where nobody sees it. */
  private aside(l: Look, motes: Motes | null, w: number, h: number, to: WebGLFramebuffer) {
    const was = [this.w, this.h] as const;
    const { drawn, air } = this;
    const view = { ...this.view };
    this.w = Math.round(w);
    this.h = Math.round(h);
    this.draw(l, motes, to);
    [this.w, this.h] = was;
    Object.assign(this, { drawn, air, view, known: false });
    this.gl.bindFramebuffer(this.gl.FRAMEBUFFER, null);
  }

  /** Wait until the card has done all it was asked. */
  private finish() {
    const gl = this.gl;
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4));
  }

  /**
   * Milliseconds a frame takes the card at a size, drawn where nobody sees it (the best of a few: it is the
   * card that is asked, not how busy the machine is just now). By the card's own clock if it has one.
   */
  async cost(l: Look, motes: Motes | null, w: number, h: number): Promise<number> {
    const gl = this.gl;
    const clock = gl.getExtension("EXT_disjoint_timer_query_webgl2") as { TIME_ELAPSED_EXT: number } | null;
    const t = this.target(gl.RGBA8, w, h);
    const draw = () => this.aside(l, motes, w, h, t.f);
    const beat = () => new Promise((r) => setTimeout(r, 12));
    let best = Infinity;
    // (A card that has been idle runs at a crawl to save power: it is woken first.)
    for (let i = 0; i < 6 && !this.gone; i++) {
      for (let k = 0; k < 4; k++) draw();
      gl.flush();
      await beat();
    }
    const asked: WebGLQuery[] = [];
    for (let i = 0; clock && i < 6 && !this.gone; i++) {
      const q = gl.createQuery()!;
      gl.beginQuery(clock.TIME_ELAPSED_EXT, q);
      for (let k = 0; k < 3; k++) draw();
      gl.endQuery(clock.TIME_ELAPSED_EXT);
      gl.flush();
      asked.push(q);
      await beat();
    }
    for (let i = 0; i < 60 && asked.length && !this.gone && !gl.getQueryParameter(asked[5], gl.QUERY_RESULT_AVAILABLE); i++) await beat();
    for (const q of asked) {
      if (this.gone) return best;
      const ms = gl.getQueryParameter(q, gl.QUERY_RESULT_AVAILABLE) ? (gl.getQueryParameter(q, gl.QUERY_RESULT) as number) / 3e6 : 0;
      if (ms > 0.03) best = Math.min(best, ms);
      gl.deleteQuery(q);
    }
    // (Without such a clock, as in Firefox: by the time a few of them take, less that of asking alone, which is as long as a frame there.)
    const time = (n: number) => {
      this.finish();
      const from = performance.now();
      this.finish();
      const asking = performance.now() - from;
      for (let k = 0; k < n; k++) draw();
      this.finish();
      return Math.max(0.3, (performance.now() - from - 2 * asking) / n);
    };
    for (let i = 0; i < 6 && !(asked.length && best < Infinity) && !this.gone; i++) {
      best = Math.min(best, time(i ? 8 : 1));
      // (No card at all: nothing to be learnt by asking again.)
      if (best > 60) break;
      await beat();
    }
    if (this.gone) return best;
    gl.deleteFramebuffer(t.f);
    gl.deleteTexture(t.t);
    return best;
  }

  /** The last picture as numbers (for the checks): every canvas pixel in a box, rows from the top. */
  read(x: number, y: number, w: number, h: number): Uint8Array {
    const gl = this.gl;
    const out = new Uint8Array(w * h * 4);
    this.again();
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.readPixels(x, this.h - y - h, w, h, gl.RGBA, gl.UNSIGNED_BYTE, out);
    const row = w * 4;
    const flip = new Uint8Array(out.length);
    for (let j = 0; j < h; j++) flip.set(out.subarray((h - 1 - j) * row, (h - j) * row), j * row);
    return flip;
  }

  /** `lost`: the card dropped everything already. */
  close(lost = false) {
    if (this.gone) return;
    this.gone = true;
    if (!lost) this.gl.getExtension("WEBGL_lose_context")?.loseContext();
  }
}

/** Plain noise, until the good one is worked out. */
function rough(): Uint8Array {
  const v = new Uint8Array(128 * 128);
  let s = 7;
  for (let i = 0; i < v.length; i++) {
    s = (Math.imul(s, 1664525) + 1013904223) | 0;
    v[i] = (s >>> 16) & 255;
  }
  return v;
}

/**
 * Blue noise, 128 x 128, that tiles: noise with nothing slow in it, which the
 * eye takes for a surface and not for specks. White noise, its slow part taken
 * away and its values spread evenly again, a few times over.
 */
export function blueNoise(): Uint8Array {
  const N = 128;
  const n = N * N;
  let a = Float32Array.from(rough(), (v, i) => v / 255 + i * 1e-7);
  const w = [0.3829, 0.2417, 0.0606, 0.006];
  const blur = (src: Float32Array, dx: number, dy: number) => {
    const out = new Float32Array(n);
    for (let y = 0; y < N; y++)
      for (let x = 0; x < N; x++) {
        let s = src[y * N + x] * w[0];
        for (let k = 1; k < 4; k++) s += w[k] * (src[((y + k * dy) & 127) * N + ((x + k * dx) & 127)] + src[((y - k * dy) & 127) * N + ((x - k * dx) & 127)]);
        out[y * N + x] = s;
      }
    return out;
  };
  // (Sorted as numbers that carry their place with them: a hundred times quicker than comparing.)
  const key = new Float64Array(n);
  for (let r = 0; r < 5; r++) {
    const slow = blur(blur(a, 1, 0), 0, 1);
    for (let i = 0; i < n; i++) key[i] = Math.round((a[i] - slow[i] + 1) * 1e6) * n + i;
    key.sort();
    a = new Float32Array(n);
    for (let k = 0; k < n; k++) a[key[k] % n] = k / n;
  }
  return Uint8Array.from(a, (v) => Math.min(255, Math.floor(v * 256)));
}
