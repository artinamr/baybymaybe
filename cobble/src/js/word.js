// The last thing on the page: the name, and every letter of it is one of their videos. They come
// on one after the other, cut a few times and stop. After that the one under your pointer cuts,
// like the stones at the top. Until its pictures are here the name is plain ink.
import { picture } from "./pictures.js";
import { SHEETS, WORD_LOOKS } from "../content/cast.mjs";
import { $, clamp, still } from "./loop.js";

// Where the ink of each letter is, in ems from the left of its box (Nunito 900), and how tall.
const PAD = 0.03, BASE = 0.7285, DOWN = 0.011;
const INK = { c: [0.029, 0.472, 0.503], o: [0.029, 0.572, 0.503], b: [0.052, 0.591, 0.714], l: [0.052, 0.347, 0.714], e: [0.029, 0.53, 0.503] };
// What it opens with, and then the cuts: which letter, and to which picture. No two letters
// ever show the same one, and it stops on the six that look best together. The last cut puts a
// cobblestone in the o.
const FIRST = 90, EVERY = 420, OPEN = [6, 7, 2, 3, 11, 8], CUTS = [[2, 10], [5, 9], [0, 0], [3, 5], [4, 4], [1, 1]];
const REST = OPEN.map((n, i) => CUTS.findLast(([l]) => l === i)?.[1] ?? n);

export function startWord() {
  const box = $("[data-giant]"), line = $("p", box), { cols, rows, w: cw, h: ch } = SHEETS.word, shape = cw / ch;
  const letters = [];
  /** Show picture n in a letter, cropped the way that picture wants to be. */
  const show = (l, n) => {
    const [x0, y0, w, h] = l.ink, pw = Math.max(w, h * shape) * 1.01, ph = pw / shape, [fx, fy] = WORD_LOOKS[n];
    l.n = n;
    l.el.style.backgroundSize = `${pw * cols}em ${ph * rows}em`;
    l.el.style.backgroundPosition = `${x0 - (pw - w) * fx - (n % cols) * pw}em ${y0 - (ph - h) * fy - Math.floor(n / cols) * ph}em`;
    l.el.dataset.on = "";
  };
  /** Cut to the next picture no other letter is showing. */
  const cut = (l) => {
    let n = l.n;
    do n = (n + 1) % (cols * rows); while (letters.some((o) => o.n === n));
    show(l, n);
  };
  const lay = () => {
    line.replaceChildren(...[...line.textContent].map((c, i) => {
      const el = document.createElement("b"), [a, b, up] = INK[c];
      el.textContent = c;
      letters.push({ el, n: i, ink: [a + PAD, BASE - up, b - a, up + DOWN], part: -1 });
      return el;
    }));
  };
  const play = () => {
    if (still.matches) { letters.forEach((l, i) => show(l, REST[i])); return; }
    letters.forEach((l, i) => setTimeout(show, i * FIRST, l, OPEN[i]));
    CUTS.forEach(([l, n], k) => setTimeout(() => { if (!touched) show(letters[l], n); }, 6 * FIRST + (k + 1) * EVERY));
  };
  let touched = false;
  const at = (e) => {
    const l = letters.find((o) => o.el === e.target);
    if (!l || !("on" in l.el.dataset)) return;
    const r = l.el.getBoundingClientRect(), part = Math.floor(clamp((e.clientX - r.left) / r.width, 0, 0.99) * 2);
    if (e.type === "pointermove" && (e.pointerType === "touch" || part === l.part)) return;
    touched = true;
    letters.forEach((o) => { if (o !== l) o.part = -1; });
    l.part = part;
    cut(l);
  };

  // The pictures are asked for when the end of the page is a screen away.
  new IntersectionObserver(async ([e], near) => {
    if (!e.isIntersecting) return;
    near.disconnect();
    const img = new Image();
    img.src = picture("word");
    try { await img.decode(); } catch { return; }
    lay();
    new IntersectionObserver(([s], seen) => { if (s.isIntersecting) { seen.disconnect(); play(); } }, { threshold: 0.6 }).observe(box);
    box.addEventListener("pointermove", at, { passive: true });
    box.addEventListener("click", at);
  }, { rootMargin: "100% 0px" }).observe(box);
}
