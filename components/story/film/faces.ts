import * as THREE from "three";
import { C, avatar, button, check, circle, font, rr, star, text, wrap, type Ctx } from "./ui";

/**
 * WHAT IS PRINTED ON THINGS: the tiles' faces, the machines' signs, and the
 * new line's big plain screens (the page, the reply, the calendar, the quote,
 * the invoice). Everything here is fictional: the business is "Your
 * Business", the customers go by first names, emails are at a reserved
 * example domain, and there are no phone numbers.
 */

/** The first n letters of a line, with a caret while it is being typed. */
const typed = (s: string, n: number, caret: boolean) => (n >= s.length ? s : n <= 0 ? "" : s.slice(0, n) + (caret ? "|" : ""));

/** A canvas as a texture. Redrawn only when what it shows changes (`key`). Uploaded unflipped (flipping stalls Chrome): the panels' coordinates run down the page instead. */
export class Board {
  readonly tex: THREE.CanvasTexture;
  private canvas: HTMLCanvasElement;
  private ctx: Ctx;
  private key = "";
  private last: ((c: Ctx) => void) | null = null;
  constructor(readonly w: number, readonly h: number, readonly scale: number, mips = true) {
    this.canvas = document.createElement("canvas");
    this.canvas.width = Math.round(w * scale);
    this.canvas.height = Math.round(h * scale);
    this.ctx = this.canvas.getContext("2d")!;
    this.tex = new THREE.CanvasTexture(this.canvas);
    this.tex.flipY = false;
    this.tex.colorSpace = THREE.SRGBColorSpace;
    this.tex.anisotropy = 8;
    this.tex.generateMipmaps = mips;
    this.tex.minFilter = mips ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter;
  }
  draw(key: string, fn: (c: Ctx) => void) {
    if (key === this.key) return;
    this.key = key;
    this.last = fn;
    this.redraw();
  }
  /** Again (the type has loaded). */
  redraw() {
    if (!this.last) return;
    const c = this.ctx;
    c.setTransform(this.scale, 0, 0, this.scale, 0, 0);
    c.globalAlpha = 1;
    c.clearRect(0, 0, this.w, this.h);
    this.last(c);
    this.tex.needsUpdate = true;
  }
}

/** A flat panel, w x h, its texture coordinates running down the page (Board's way up). */
export function panel(w: number, h: number, u0 = 0, v0 = 0, u1 = 1, v1 = 1): THREE.BufferGeometry {
  const g = new THREE.PlaneGeometry(w, h);
  const uv = g.getAttribute("uv") as THREE.BufferAttribute;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, u0 + (u1 - u0) * uv.getX(i), v0 + (v1 - v0) * (1 - uv.getY(i)));
  return g;
}

/* ---- the tiles ------------------------------------------------------------- */

export const T = { w: 640, h: 440 };
const INK = "#15130f";
const INK2 = "#4a463e";
const FAINT = "#8b8577";

export const JOBS: [string, string, string][] = [
  ["Aroha", "Fence, 18 m", "7:02pm"],
  ["Tom", "Deck repair", "7:04pm"],
  ["Priya", "Pergola", "7:05pm"],
  ["Hemi", "New deck, 30 m²", "7:09pm"],
  ["Mei", "Steps and rail", "7:11pm"],
  ["Jack", "Retaining wall", "7:12pm"],
  ["Ana", "Garden gate", "7:16pm"],
  ["Ravi", "Deck, 24 m²", "7:18pm"],
  ["Ella", "Screen fence", "7:21pm"],
  ["Sione", "Pool fence", "7:22pm"],
  ["Kate", "Balustrade", "7:25pm"],
  ["Liam", "Deck oil", "7:27pm"],
  ["Ruby", "Raised beds", "7:28pm"],
  ["Wiremu", "New deck, 16 m²", "7:30pm"],
  ["Isla", "Fence repair", "7:31pm"],
  ["Omar", "Outdoor stairs", "7:33pm"],
  ["Tess", "Pergola roof", "7:34pm"],
  ["Finn", "Side gate", "7:35pm"],
  ["Hana", "Deck, 12 m²", "7:36pm"],
  ["Max", "Timber screen", "7:41pm"],
  ["Zoe", "Front fence", "7:52pm"],
  ["Dev", "Deck extension", "8:05pm"],
  ["Maia", "Handrail", "8:20pm"],
  ["Ollie", "Bench seating", "8:44pm"],
  ["Nina", "Deck, 40 m²", "9:15pm"],
  ["Luca", "Fence, 32 m", "10:02pm"],
  ["Freya", "Planter boxes", "11:20pm"],
  ["Tane", "Boundary fence", "1:10am"],
  ["Bella", "Deck repair", "3:12am"],
  ["Leo", "Clothesline deck", "5:55am"],
  ["Grace", "Courtyard deck", "7:08am"],
  ["Noah", "Privacy screen", "8:30am"],
];
export const ATLAS = { cols: 8, rows: 4, w: 512, h: 352 };

function ticket(c: Ctx, name: string, job: string, foot: string, bright = false) {
  text(c, name, 40, 134, { size: 112, weight: 600, color: bright ? C.ink : INK, track: -4 });
  text(c, job, 44, 208, { size: 50, weight: 400, color: bright ? C.ink2 : INK2, track: -0.8, max: 552 });
  c.fillStyle = bright ? "#dcdad4" : "rgba(40,34,24,0.22)";
  c.fillRect(44, 268, 552, 2.5);
  text(c, foot, 44, 346, { size: 38, weight: 400, color: bright ? "#6e7078" : FAINT, max: 552 });
}

/** Every other customer's tile, on one sheet. */
export function drawAtlas(c: Ctx) {
  const k = ATLAS.w / T.w;
  JOBS.forEach(([n, j, t], i) => {
    c.save();
    c.translate((i % ATLAS.cols) * ATLAS.w, Math.floor(i / ATLAS.cols) * ATLAS.h);
    c.fillStyle = "#fff";
    c.fillRect(0, 0, ATLAS.w, ATLAS.h);
    c.scale(k, k);
    ticket(c, n, j, t);
    c.restore();
  });
}

export type SamFace =
  | { k: "job" }
  | { k: "form"; title: string; n: number; paid?: boolean }
  | { k: "pill"; line: string; foot: string; pill: string }
  | { k: "stars"; n: number }
  | { k: "year" };

const FORM_ROWS: [string, string][] = [
  ["Name", "Sam"],
  ["Job", "New deck, 20 m²"],
  ["Email", "sam@example.com"],
];
export const FORM_LEN = FORM_ROWS.reduce((a, r) => a + r[1].length, 0);

/** Sam's tile: the one we follow, whose face changes as the job goes along. */
export function drawSam(c: Ctx, f: SamFace, bright: boolean) {
  c.fillStyle = bright ? "#ffffff" : "#fffaf0";
  c.fillRect(0, 0, T.w, T.h);
  if (f.k === "job") return ticket(c, "Sam", "New deck, 20 m²", "sam@example.com", bright);
  if (f.k === "form") {
    text(c, f.title, 40, 92, { size: 62, weight: 600, color: INK, track: -1.6 });
    let n = f.n;
    FORM_ROWS.forEach(([l, v], i) => {
      const y = 178 + i * 92;
      text(c, l, 44, y, { size: 31, color: FAINT });
      text(c, typed(v, n, n > 0), 164, y, { size: 43, weight: 500, color: INK, track: -0.6, max: 434 });
      c.fillStyle = "rgba(40,34,24,0.2)";
      c.fillRect(44, y + 24, 552, 2.5);
      n -= v.length;
    });
    if (f.paid) {
      c.save();
      c.translate(452, 118);
      c.rotate(-0.16);
      c.globalAlpha = 0.92;
      rr(c, -128, -62, 256, 124, 16, null, "#b3261c", 11);
      text(c, "PAID", 0, 32, { size: 88, weight: 700, color: "#b3261c", align: "center", track: 4 });
      c.restore();
    }
    return;
  }
  if (f.k === "stars") {
    text(c, "Sam", 40, 134, { size: 112, weight: 600, color: C.ink, track: -4 });
    for (let i = 0; i < 5; i++) star(c, 78 + i * 88, 214, 38, i < f.n ? C.indigo : "#e3e1dc");
    c.fillStyle = "#dcdad4";
    c.fillRect(44, 290, 552, 2.5);
    text(c, "Great work, thank you.", 44, 358, { size: 42, color: C.ink2 });
    return;
  }
  if (f.k === "year") {
    text(c, "One year on", 44, 82, { size: 38, color: "#6e7078" });
    wrap(c, "Time to oil the deck?", 41, 176, 560, 88, { size: 84, weight: 600, color: C.ink, track: -3 });
    button(c, 44, 316, 300, 84, "Book a time", "primary", 38);
    return;
  }
  text(c, "Sam", 40, 134, { size: 112, weight: 600, color: C.ink, track: -4 });
  text(c, f.line, 44, 208, { size: 50, color: C.ink2, track: -0.8, max: 552 });
  font(c, 38, 600);
  const w = c.measureText(f.pill).width + 124;
  rr(c, 42, 288, w, 92, 46, C.indigo);
  check(c, 92, 334, 34, "#fff", 7);
  text(c, f.pill, 126, 348, { size: 38, weight: 600, color: "#fff" });
  if (f.foot) text(c, f.foot, 598, 134, { size: 56, weight: 600, color: C.ink, align: "right", track: -1.4 });
}

/* ---- signs ------------------------------------------------------------------ */

/** An enamel sign: cream letters, a fine line round the edge. */
export function drawSign(c: Ctx, w: number, h: number, label: string, ground: string, ink: string) {
  c.fillStyle = ground;
  c.fillRect(0, 0, w, h);
  rr(c, h * 0.09, h * 0.09, w - h * 0.18, h * 0.82, h * 0.1, null, ink, h * 0.018);
  text(c, label, w / 2, h * 0.69, { size: h * 0.56, weight: 600, color: ink, align: "center", track: -h * 0.008, max: w * 0.86 });
}

/* ---- the website, on a phone as tall as a door ------------------------------- */

/** The phone's screen (its doorway is cut from the lower part: `door` is where, in the page's own points). */
export const PAGE = { w: 390, h: 780, door: { x: 95, y: 431, w: 200, h: 172 } };

/** Before: a blank page, thinking about it. (The spinner is built, over it: film/oldline.ts.) */
export function drawPageOld(c: Ctx) {
  c.fillStyle = "#f4f2ec";
  c.fillRect(0, 0, PAGE.w, PAGE.h);
  text(c, "7:38", 40, 40, { size: 19, weight: 600, color: C.ink });
  for (let i = 0; i < 4; i++) rr(c, 300 + i * 7, 36 - i * 3.4, 4.6, 6 + i * 3.4, 1, C.ink);
  rr(c, 334, 25, 27, 14, 4, null, C.ink, 1.6);
  rr(c, 336.5, 27.5, 7, 9, 2, C.ink);
  rr(c, 20, 60, 350, 46, 14, "#e4e1d8");
  text(c, "yourbusiness.example", 195, 90, { size: 17, color: C.ink2, align: "center" });
  text(c, "Loading", 195, 330, { size: 30, weight: 500, color: "#77736a", align: "center", track: -0.5 });
}

/** After: the page, there at once, with one clear button (the doorway). */
export function drawPageNew(c: Ctx, press: number) {
  c.fillStyle = C.white;
  c.fillRect(0, 0, PAGE.w, PAGE.h);
  text(c, "7:38", 40, 40, { size: 19, weight: 600, color: C.ink });
  for (let i = 0; i < 4; i++) rr(c, 300 + i * 7, 36 - i * 3.4, 4.6, 6 + i * 3.4, 1, C.ink);
  rr(c, 334, 25, 27, 14, 4, null, C.ink, 1.6);
  rr(c, 336.5, 27.5, 19, 9, 2, C.ink);
  text(c, "Your Business", 28, 92, { size: 21, weight: 600, color: C.ink, track: -0.4 });
  for (let i = 0; i < 2; i++) rr(c, 334, 80 + i * 8, 27, 3, 1.5, C.ink);
  // The picture: a deck in the evening sun, drawn plainly.
  const T0 = 108;
  const PH = 164;
  c.save();
  rr(c, 20, T0, 350, PH, 20);
  c.clip();
  const g = c.createLinearGradient(0, T0, 0, T0 + PH);
  g.addColorStop(0, "#c5d6ea");
  g.addColorStop(0.62, "#f6e8d3");
  c.fillStyle = g;
  c.fillRect(20, T0, 350, PH);
  circle(c, 296, T0 + 62, 21, "#fff6e4");
  c.fillStyle = "#7f927b";
  c.beginPath();
  c.moveTo(20, T0 + 88);
  c.quadraticCurveTo(110, T0 + 58, 200, T0 + 82);
  c.quadraticCurveTo(290, T0 + 102, 370, T0 + 70);
  c.lineTo(370, T0 + PH);
  c.lineTo(20, T0 + PH);
  c.fill();
  for (let i = 0; i < 6; i++) {
    const y0 = T0 + 100 + i * i * 2.1;
    const y1 = T0 + 100 + (i + 1) * (i + 1) * 2.1;
    c.fillStyle = i % 2 ? "#b98a5a" : "#c99a68";
    c.fillRect(20, y0, 350, y1 - y0 + 1);
  }
  c.fillStyle = "#6d4c2f";
  for (let x = 40; x < 370; x += 46) c.fillRect(x, T0 + 68, 5, 36);
  c.fillRect(20, T0 + 64, 350, 6);
  c.restore();
  text(c, "Decks built to last.", 26, 326, { size: 38, weight: 600, color: C.ink, track: -1.6 });
  text(c, "Free quote in a day.", 28, 356, { size: 19, color: C.ink2 });
  // The button, and the doorway through it.
  const d = PAGE.door;
  rr(c, 24, d.y - 52, 342, d.h + 84, 40, press > 0.5 ? "#4a2ee0" : C.indigo);
  text(c, "Get a free quote", 195, d.y - 16, { size: 24, weight: 600, color: "#fff", align: "center", track: -0.4 });
  text(c, "Three questions. That’s it.", 195, 690, { size: 18, color: C.mute, align: "center" });
}

/* ---- the assistant: a speech bubble the size of a wall ------------------------ */

export const BUBBLE = { w: 1000, h: 600 };
/** What the bubble says. Every number is 0..1: how far that part has come in (`out`: how far it all still stands). */
export type Say =
  | { k: "dots" }
  | { k: "reply"; hi: number; ask: number; times: number; pick: number; out: number }
  | { k: "night"; ask: number; answer: number; out: number }
  | { k: "review"; hi: number; n: number; thanks: number; out: number }
  | { k: "year"; hi: number; ask: number; tap: number; out: number };

/** A part coming in: it fades up into its place. */
function part(c: Ctx, a: number, draw: () => void, rise = 22) {
  if (a <= 0) return;
  const was = c.globalAlpha;
  c.save();
  c.globalAlpha = was * a;
  c.translate(0, (1 - a) * rise);
  draw();
  c.restore();
}

function chip(c: Ctx, x: number, y: number, w: number, h: number, l1: string, l2: string, on: number) {
  const face = (picked: boolean) => {
    rr(c, x, y, w, h, 26, picked ? C.indigo : "#f1effd", picked ? null : "#d9d2fb", 2.5);
    text(c, l1, x + w / 2, y + h * 0.42, { size: 31, weight: 500, color: picked ? "#e3dcff" : "#5b4bb0", align: "center" });
    text(c, l2, x + w / 2, y + h * 0.77, { size: 41, weight: 600, color: picked ? "#fff" : C.indigo, align: "center", track: -0.8 });
  };
  face(false);
  part(c, on, () => face(true), 0);
}

export function drawBubble(c: Ctx, s: Say) {
  const L = 64;
  if (s.k === "dots" || s.out <= 0) return;
  c.globalAlpha = s.out;
  if (s.k === "reply") {
    part(c, s.hi, () => text(c, "Hi Sam, thanks for getting in touch.", L, 118, { size: 49, weight: 600, color: C.ink, track: -1.2 }));
    part(c, s.ask, () => wrap(c, "We’d love to build your deck. When suits for a free measure-up?", L, 194, 872, 58, { size: 43, color: C.ink2, track: -0.6 }));
    part(c, s.times, () => {
      const w = 278;
      chip(c, L, 328, w, 140, "Tuesday", "9:00am", 0);
      chip(c, L + w + 19, 328, w, 140, "Wednesday", "2:00pm", s.pick);
      chip(c, L + 2 * (w + 19), 328, w, 140, "Thursday", "4:30pm", 0);
      part(c, 1 - s.pick, () => text(c, "Sent at 7:41pm", L, 536, { size: 34, color: C.mute }), 0);
      part(c, s.pick, () => text(c, "Booked. See you Wednesday.", L, 536, { size: 34, color: C.indigo, weight: 600 }), 10);
    });
  } else if (s.k === "night") {
    part(c, s.ask, () => {
      avatar(c, L + 34, 102, 34, "A", "#d9d6cf", C.ink);
      text(c, "Aroha, 3:12am", L + 86, 88, { size: 32, weight: 500, color: C.ink2 });
      text(c, "Will my deck need council consent?", L + 86, 134, { size: 40, weight: 500, color: C.ink, track: -0.6 });
    });
    part(c, s.answer, () => {
      rr(c, L, 192, 872, 300, 34, C.indigo);
      wrap(c, "Good question. That one needs a person, so I’ve passed it to the team. You’ll hear back by 10am.", L + 40, 266, 800, 62, { size: 46, weight: 500, color: "#fff", track: -0.9 });
      text(c, "Sent at 3:12am", L, 546, { size: 34, weight: 500, color: C.ink2 });
    });
  } else if (s.k === "review") {
    part(c, s.hi, () => {
      text(c, "Hi Sam, how’s the new deck?", L, 170, { size: 60, weight: 600, color: C.ink, track: -1.6 });
      for (let i = 0; i < 5; i++) {
        const k = Math.min(1, Math.max(0, s.n * 5 - i));
        star(c, 140 + i * 180, 340, 78, "#e6e3f6");
        part(c, k, () => star(c, 140 + i * 180, 340, 78 * (0.4 + 0.6 * k), C.indigo), 0);
      }
    });
    part(c, s.thanks, () => text(c, "“Great work, thank you.”", L, 520, { size: 44, color: C.ink2 }));
  } else {
    part(c, s.hi, () => text(c, "Hi Sam, it’s been a year.", L, 150, { size: 60, weight: 600, color: C.ink, track: -1.6 }));
    part(c, s.ask, () => {
      wrap(c, "Your deck’s due for an oil before summer. Want us to come and do it?", L, 236, 860, 62, { size: 46, color: C.ink2, track: -0.7 });
      button(c, L, 408, 372, 112, "", "primary", 44);
      part(c, 1 - s.tap, () => text(c, "Book a time", L + 186, 480, { size: 44, weight: 600, color: "#fff", align: "center" }), 0);
      part(c, s.tap, () => text(c, "Booked", L + 186, 480, { size: 44, weight: 600, color: "#fff", align: "center" }), 0);
      part(c, s.tap, () => text(c, "See you on the 24th, Sam.", L + 408, 480, { size: 38, color: C.ink2 }), 10);
    });
  }
  c.globalAlpha = 1;
}

/* ---- the platform: three big sheets that fill themselves in -------------------- */

export const SHEET = { w: 900, h: 660 };

function sheetHead(c: Ctx, title: string, right: string, k: number) {
  text(c, title, 52, 104, { size: 64, weight: 600, color: C.ink, track: -2 });
  part(c, k, () => {
    font(c, 30, 600);
    const w = c.measureText(right).width + 92;
    rr(c, SHEET.w - 52 - w, 54, w, 66, 33, C.indigo);
    check(c, SHEET.w - 52 - w + 40, 87, 24, "#fff", 5);
    text(c, right, SHEET.w - 52 - 26, 98, { size: 30, weight: 600, color: "#fff", align: "right" });
  }, -14);
}

/** The calendar: `k` 0..1 Sam's booking drops into its place. */
export function drawCalendar(c: Ctx, k: number) {
  sheetHead(c, "Booking", "Booked", Math.min(1, Math.max(0, (k - 0.5) / 0.4)));
  const days = ["Mon", "Tue", "Wed", "Thu", "Fri"];
  const x0 = 52;
  const cw = (SHEET.w - 104) / 5;
  days.forEach((d, i) => {
    text(c, d, x0 + i * cw + 8, 186, { size: 29, weight: i === 2 ? 600 : 400, color: i === 2 ? C.indigo : C.mute });
    c.fillStyle = "#e6e4df";
    c.fillRect(x0 + i * cw, 204, 2, 404);
  });
  c.fillRect(SHEET.w - 54, 204, 2, 404);
  for (let i = 0; i < 4; i++) c.fillRect(x0, 204 + i * 134.6, SHEET.w - 104, 2);
  const slot = (d: number, y: number, h: number, l: string) => {
    rr(c, x0 + d * cw + 7, y, cw - 12, h, 14, "rgba(255,255,255,0.42)");
    text(c, l, x0 + d * cw + 22, y + 42, { size: 26, color: C.ink2, max: cw - 40 });
  };
  slot(0, 216, 170, "Site");
  slot(1, 350, 120, "Quote");
  slot(3, 216, 118, "Site");
  slot(4, 300, 200, "Site");
  if (k > 0) {
    c.save();
    c.globalAlpha = Math.min(1, k * 2.2);
    const y = 366 - (1 - Math.min(1, k)) * 60;
    rr(c, x0 + 2 * cw + 4, y, cw - 6, 150, 16, C.indigo);
    text(c, "2:00pm", x0 + 2 * cw + 22, y + 46, { size: 28, color: "#dcd5ff" });
    text(c, "Sam", x0 + 2 * cw + 22, y + 88, { size: 36, weight: 600, color: "#fff" });
    text(c, "Measure-up", x0 + 2 * cw + 22, y + 124, { size: 25, color: "#dcd5ff", max: cw - 36 });
    c.restore();
  }
}

const DOC_ROWS: [string, string][] = [
  ["Name", "Sam"],
  ["Job", "New deck, 20 m²"],
  ["Email", "sam@example.com"],
];
/** A quote or an invoice: its lines arrive already filled in (`k` 0..1), then it is accepted, or paid. */
export function drawDoc(c: Ctx, kind: "quote" | "invoice", k: number, done: number) {
  sheetHead(c, kind === "quote" ? "Quote" : "Invoice", kind === "quote" ? "Accepted" : "Paid online", done);
  DOC_ROWS.forEach(([l, v], i) => {
    const y = 226 + i * 96;
    const a = Math.min(1, Math.max(0, k * 4 - i));
    text(c, l, 54, y, { size: 33, color: C.mute });
    c.save();
    c.globalAlpha = a;
    c.translate((1 - a) * -46, 0);
    text(c, v, 216, y, { size: 44, weight: 500, color: C.ink, track: -0.8 });
    c.restore();
    c.fillStyle = "#e6e4df";
    c.fillRect(54, y + 30, SHEET.w - 108, 2);
  });
  const a = Math.min(1, Math.max(0, k * 4 - 3));
  text(c, "Total", 54, 580, { size: 33, color: C.mute });
  c.save();
  c.globalAlpha = a;
  text(c, "$8,950", SHEET.w - 54, 586, { size: 78, weight: 600, color: C.ink, align: "right", track: -2.6 });
  c.restore();
}

/** The little shelf's label. */
export function drawForYou(c: Ctx, w: number, h: number) {
  text(c, "For you", w / 2, h * 0.68, { size: h * 0.54, weight: 600, color: C.indigo, align: "center", track: -h * 0.012 });
}
