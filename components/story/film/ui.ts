/**
 * DRAWING: the primitives every sign, tile face and screen in the film is
 * drawn with, on canvases, in the site's own type (Inter) and colours. The
 * drawings themselves are in faces.ts.
 */

export type Ctx = CanvasRenderingContext2D;

export const C = {
  paper: "#f6f5f2",
  white: "#ffffff",
  /** A screen's own background (white on a device; dark glass on a hologram). */
  surface: "#ffffff",
  ink: "#0a0b10",
  ink2: "#3a3c44",
  mute: "#80838b",
  line: "#e6e4df",
  line2: "#d9d6cf",
  wash: "#efeeea",
  indigo: "#5b3df0",
  indigoL: "#ebe7fe",
  amber: "#e4812f",
  amberL: "#fdf0e3",
  red: "#d0453b",
  redL: "#fbe9e7",
  green: "#2f8f5b",
  greenL: "#e5f3ea",
  dark: "#14151a",
  dark2: "#22242b",
};

let FAM = "Inter, system-ui, sans-serif";
/** Read the page's Inter (next/font names it) once fonts are in. */
export function initFonts(): Promise<void> {
  if (typeof document === "undefined") return Promise.resolve();
  const v = getComputedStyle(document.documentElement).getPropertyValue("--font-inter").trim();
  if (v) FAM = `${v}, system-ui, sans-serif`;
  return document.fonts.ready.then(() => undefined);
}

export function font(ctx: Ctx, size: number, weight = 400) {
  ctx.font = `${weight} ${size}px ${FAM}`;
}

export function rr(ctx: Ctx, x: number, y: number, w: number, h: number, r: number, fill?: string | null, stroke?: string | null, lw = 1) {
  r = Math.min(r, w / 2, h / 2);
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
  if (fill) {
    ctx.fillStyle = fill;
    ctx.fill();
  }
  if (stroke) {
    ctx.strokeStyle = stroke;
    ctx.lineWidth = lw;
    ctx.stroke();
  }
}

type TextOpt = { size?: number; weight?: number; color?: string; align?: CanvasTextAlign; base?: CanvasTextBaseline; track?: number; max?: number };
export function text(ctx: Ctx, s: string, x: number, y: number, o: TextOpt = {}) {
  font(ctx, o.size ?? 14, o.weight ?? 400);
  // Too long for its room: a smaller size, never a cut word.
  if (o.max) {
    const m = ctx.measureText(s).width;
    if (m > o.max) font(ctx, Math.floor((o.size ?? 14) * (o.max / m) * 10) / 10, o.weight ?? 400);
  }
  ctx.fillStyle = o.color ?? C.ink;
  ctx.textAlign = o.align ?? "left";
  ctx.textBaseline = o.base ?? "alphabetic";
  if (o.track) (ctx as unknown as { letterSpacing: string }).letterSpacing = `${o.track}px`;
  ctx.fillText(s, x, y);
  if (o.track) (ctx as unknown as { letterSpacing: string }).letterSpacing = "0px";
  return ctx.measureText(s).width;
}

/** Wrap text into lines no wider than w; draw them from (x, y). Returns the height used. */
export function wrap(ctx: Ctx, s: string, x: number, y: number, w: number, lh: number, o: TextOpt = {}, maxLines = 99) {
  font(ctx, o.size ?? 14, o.weight ?? 400);
  const words = s.split(" ");
  let line = "";
  let n = 0;
  const out: string[] = [];
  for (const word of words) {
    const t = line ? `${line} ${word}` : word;
    if (ctx.measureText(t).width > w && line) {
      out.push(line);
      line = word;
    } else line = t;
  }
  if (line) out.push(line);
  for (const l of out.slice(0, maxLines)) {
    text(ctx, l, x, y + n * lh, o);
    n++;
  }
  return n * lh;
}

export function circle(ctx: Ctx, x: number, y: number, r: number, fill: string) {
  ctx.beginPath();
  ctx.arc(x, y, r, 0, Math.PI * 2);
  ctx.fillStyle = fill;
  ctx.fill();
}

export function avatar(ctx: Ctx, x: number, y: number, r: number, letters: string, bg: string, fg = "#fff") {
  circle(ctx, x, y, r, bg);
  text(ctx, letters, x, y + r * 0.36, { size: r * 0.95, weight: 600, color: fg, align: "center" });
}

export function button(ctx: Ctx, x: number, y: number, w: number, h: number, label: string, kind: "primary" | "ghost" | "soft" | "done" = "primary", size = 15) {
  const fill = kind === "primary" ? C.indigo : kind === "done" ? C.green : kind === "soft" ? C.indigoL : C.white;
  const fg = kind === "primary" || kind === "done" ? "#fff" : kind === "soft" ? C.indigo : C.ink;
  rr(ctx, x, y, w, h, h / 2, fill, kind === "ghost" ? C.line2 : null, 1.5);
  text(ctx, label, x + w / 2, y + h / 2 + size * 0.36, { size, weight: 600, color: fg, align: "center" });
}

export function check(ctx: Ctx, x: number, y: number, s: number, color: string, lw = 2.5) {
  ctx.beginPath();
  ctx.moveTo(x - s * 0.5, y);
  ctx.lineTo(x - s * 0.12, y + s * 0.38);
  ctx.lineTo(x + s * 0.55, y - s * 0.4);
  ctx.strokeStyle = color;
  ctx.lineWidth = lw;
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  ctx.stroke();
}

export function star(ctx: Ctx, x: number, y: number, r: number, fill: string, stroke?: string) {
  ctx.beginPath();
  for (let i = 0; i < 10; i++) {
    const a = -Math.PI / 2 + (i * Math.PI) / 5;
    const rr2 = i % 2 === 0 ? r : r * 0.45;
    ctx.lineTo(x + Math.cos(a) * rr2, y + Math.sin(a) * rr2);
  }
  ctx.closePath();
  ctx.fillStyle = fill;
  ctx.fill();
  if (stroke) {
    ctx.strokeStyle = stroke;
    ctx.lineWidth = 1.5;
    ctx.stroke();
  }
}

export function spinner(ctx: Ctx, x: number, y: number, r: number, t: number, color = C.mute) {
  ctx.lineCap = "round";
  for (let i = 0; i < 12; i++) {
    const a = (i / 12) * Math.PI * 2 + Math.floor(t * 12) * ((Math.PI * 2) / 12);
    ctx.globalAlpha = 0.15 + 0.85 * (i / 11);
    ctx.beginPath();
    ctx.moveTo(x + Math.cos(a) * r * 0.5, y + Math.sin(a) * r * 0.5);
    ctx.lineTo(x + Math.cos(a) * r, y + Math.sin(a) * r);
    ctx.strokeStyle = color;
    ctx.lineWidth = r * 0.18;
    ctx.stroke();
  }
  ctx.globalAlpha = 1;
}

