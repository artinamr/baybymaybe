// The page without the film: the same wall of clips round the phone, drawn once and left alone.
import { SHEETS } from "../content/cast.mjs";
import { around } from "./around.js";
import { $, wide } from "./loop.js";
import { onMeasure, page } from "./page.js";
import { RAYS } from "./wall.js";

const root = document.documentElement, reel = $(".reel"), stage = $("[data-stage]"), phone = $("[data-phone]"), intro = $(".intro");
const canvas = document.createElement("canvas");
let sheets = null, drawn = "";

/** The outline of a stone, as fine as the film draws it. */
function outline(c, s) {
  const fine = 4, n = RAYS * fine;
  c.beginPath();
  for (let i = 0; i < n; i++) {
    const k = Math.floor(i / fine), t = (i % fine) / fine, r = s.radii[k] * (1 - t) + s.radii[(k + 1) % RAYS] * t, a = (i / n) * Math.PI * 2;
    c.lineTo(s.x + Math.cos(a) * r, s.y + Math.sin(a) * r);
  }
  c.closePath();
}
function draw() {
  if (!sheets || root.classList.contains("live") || reel.hidden || intro.hidden) return;
  const big = wide.matches, t = $(".intro-t");
  if (!big) root.style.setProperty("--hero-h", `${t.offsetTop + t.offsetHeight + 18}px`);
  const w = page.vw, h = stage.offsetHeight, pw = phone.offsetWidth, ph = phone.offsetHeight, bar = page.bar, dpr = Math.min(devicePixelRatio || 1, 2);
  const ax = phone.offsetLeft + pw / 2, ay = phone.offsetTop + ph / 2;
  const at = { w, h, bar, big, pw, ph, ax, ay, foot: big ? Math.min(page.dockTop, h) : h, text: t.offsetLeft + $(".h1").offsetWidth, ends: big ? h - 6 : ay + ph / 2 + 4 };
  const key = Object.values(at).map((v) => v | 0).join() + dpr;
  if (key === drawn) return;
  drawn = key;
  canvas.width = Math.round(w * dpr);
  canvas.height = Math.round((h - bar) * dpr);
  const c = canvas.getContext("2d");
  c.scale(dpr, dpr);
  c.translate(0, -bar);
  c.imageSmoothingQuality = "high";
  const { stones, pictures } = around(at);
  stones.forEach((s, i) => {
    const [name, [cell]] = pictures[i], { cols, w: cw, h: ch } = SHEETS[name], zoom = Math.min(cw / s.w, ch / s.h) * 0.985;
    const x = s.x + (s.left + s.right) / 2 - cw / zoom / 2, y = s.y + (s.up + s.down) / 2 - ch / zoom / 2;
    c.save();
    outline(c, s);
    c.clip();
    c.drawImage(sheets[name], (cell % cols) * cw + 0.75, Math.floor(cell / cols) * ch + 0.75, cw - 1.5, ch - 1.5, x, y, cw / zoom, ch / zoom);
    c.restore();
  });
}

export async function start(images) {
  const [cast, clips] = await Promise.all(images);
  sheets = { cast, clips };
  canvas.className = "flat";
  canvas.setAttribute("aria-hidden", "true");
  stage.append(canvas);
  onMeasure(draw);
  draw();
}
