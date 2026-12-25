import * as THREE from "three";

/**
 * THE WORDS BEHIND THE GLASS. They are real type on the page, under the
 * canvas. The glass bends them, so each also has to stand somewhere in the
 * room: on a plane behind the stone, exactly where the page's own word is seen
 * from. Its picture (white on black, softened a hair so it stays sharp at any
 * size) is what the traced glass reads.
 *
 *   ai      "AI" (Build.tsx, Why.tsx): its plane is fixed in the room, where
 *           the hold's camera sees it, and the element is laid on that plane
 *           each frame, so the two are one word however the lens moves.
 *   yours   "Let's talk." (Audit.tsx): it stands on the floor line, square on
 *           the page, and its plane follows the lens.
 */
export type Word = {
  tex: THREE.CanvasTexture | null;
  /** The camera the word is set for (world), its half-angle, and how far beyond it the plane is (world units). */
  ref: THREE.Matrix4;
  tan: number;
  depth: number;
  aspect: number;
  /** Where the picture sits on the plane: x0, y0, w, h in that camera's tangents, before its half-angle. */
  box: THREE.Vector4;
  /** Which way the frame was shifted for it (halves of the frame). */
  shift: THREE.Vector2;
};
const make = (): Word => ({
  tex: null,
  ref: new THREE.Matrix4(),
  tan: 0.2,
  depth: 1,
  aspect: 1.6,
  box: new THREE.Vector4(0, 0, 1, 1),
  shift: new THREE.Vector2(),
});
export const words = { ai: make(), yours: make() };

const TEX_W = 2048;

/** Draw `letters`, set as `el` sets them, into the word's picture. `tall`: the picture's height for its width. */
function draw(w: Word, el: HTMLElement, letters: string, boxW: number, boxH: number, left: number, base: number): void {
  const cs = getComputedStyle(el);
  const k = TEX_W / boxW;
  const h = Math.max(8, Math.round(boxH * k));
  // (Read by the CPU often enough: a canvas on the graphics card stalls the page when it is handed over.)
  let cv = w.tex?.image as HTMLCanvasElement | undefined;
  if (!cv || cv.height !== h) {
    w.tex?.dispose();
    cv = document.createElement("canvas");
    cv.width = TEX_W;
    cv.height = h;
    const tex = new THREE.CanvasTexture(cv);
    tex.colorSpace = THREE.NoColorSpace;
    // (Flipping on upload is a second copy of the picture: the box is turned over instead.)
    tex.flipY = false;
    tex.generateMipmaps = true;
    tex.minFilter = THREE.LinearMipmapLinearFilter;
    tex.magFilter = THREE.LinearFilter;
    w.tex = tex;
  }
  const g = cv.getContext("2d", { willReadFrequently: true });
  if (!g) return;
  g.filter = "none";
  g.fillStyle = "#000";
  g.fillRect(0, 0, TEX_W, h);
  g.fillStyle = "#fff";
  g.font = `${cs.fontWeight} ${parseFloat(cs.fontSize) * k}px ${cs.fontFamily}`;
  g.letterSpacing = `${(parseFloat(cs.letterSpacing) || 0) * k}px`;
  g.wordSpacing = `${(parseFloat(cs.wordSpacing) || 0) * k}px`;
  g.textBaseline = "alphabetic";
  g.filter = "blur(3px)";
  g.fillText(letters, left * k, base * k);
  w.tex!.needsUpdate = true;
}

/** The baseline of a line of `el`'s type, from the top of its line box. */
function baseline(el: HTMLElement, letters: string): number {
  const cs = getComputedStyle(el);
  const size = parseFloat(cs.fontSize);
  const g = document.createElement("canvas").getContext("2d");
  if (!g) return size;
  g.font = `${cs.fontWeight} ${size}px ${cs.fontFamily}`;
  const m = g.measureText(letters);
  const line = parseFloat(cs.lineHeight) || size;
  return (line - (m.fontBoundingBoxAscent + m.fontBoundingBoxDescent)) / 2 + m.fontBoundingBoxAscent;
}

/** Where a box on the page (px) is on the word's plane. */
export function boxWord(w: Word, x: number, y: number, bw: number, bh: number, W: number, H: number): void {
  w.aspect = W / H;
  const nx = (px: number) => ((px / W) * 2 - 1 - w.shift.x) * w.aspect;
  const ny = (py: number) => 1 - (py / H) * 2 - w.shift.y;
  // (From its top down: the picture is stored that way up.)
  w.box.set(nx(x), ny(y), nx(x + bw) - nx(x), ny(y + bh) - ny(y));
}

/** The room's word: `el` holds the letters, laid out and at rest. */
export function setWord(w: Word, el: HTMLElement, letters: string, W: number, H: number): void {
  const size = parseFloat(getComputedStyle(el).fontSize);
  const bw = el.offsetWidth;
  const h = el.offsetHeight;
  if (!bw || !h || !size) return;
  // (Its own place in the frame, whatever it is doing: the layout's box, not the painted one.)
  let x = 0;
  let y = 0;
  for (let n: HTMLElement | null = el; n && !n.classList.contains("back"); n = n.offsetParent as HTMLElement | null) {
    x += n.offsetLeft;
    y += n.offsetTop;
  }
  const pad = size * 0.06;
  draw(w, el, letters, bw + 2 * pad, h, pad, baseline(el, letters));
  boxWord(w, x - pad, y, bw + 2 * pad, h, W, H);
}

/** The line's box and its baseline in it, in ems (home.css .mark-type: Inter in a line of 1.3). */
const NAME_LINE = 1.3;
export const NAME_BASE = 1.014;

/** The last word: one line of `size` px type, `width` wide. Its place is set every frame (boxWord). */
export function drawName(el: HTMLElement, letters: string, width: number, size: number): { pad: number; h: number } {
  const pad = size * 0.06;
  const h = size * NAME_LINE;
  draw(words.yours, el, letters, width + 2 * pad, h, pad, size * NAME_BASE);
  return { pad, h };
}

const _p = new THREE.Vector3();
const _q = new THREE.Vector4();
const row = Array.from({ length: 4 }, () => [0, 0, 1]);

/** The word's plane as `camera` sees it: a transform for a layer the size of the frame ("" when it is behind the lens). */
export function wordTransform(w: Word, camera: THREE.PerspectiveCamera, W: number, H: number): string {
  for (let i = 0; i < 4; i++) {
    const cx = i & 1 ? 1 : -1;
    const cy = i & 2 ? -1 : 1;
    const D = w.depth;
    _p.set((cx - w.shift.x) * w.aspect * w.tan * D, (cy - w.shift.y) * w.tan * D, -D).applyMatrix4(w.ref);
    _q.set(_p.x, _p.y, _p.z, 1).applyMatrix4(camera.matrixWorldInverse).applyMatrix4(camera.projectionMatrix);
    if (_q.w < 0.02) return "";
    row[i][0] = (_q.x * 0.5 + _q.w * 0.5) * W;
    row[i][1] = (_q.w * 0.5 - _q.y * 0.5) * H;
    row[i][2] = _q.w;
  }
  const [a, b, d] = row;
  const k = a[2];
  const X = [0, 1, 2].map((n) => (b[n] - a[n]) / W / k);
  const Y = [0, 1, 2].map((n) => (d[n] - a[n]) / H / k);
  const f = (n: number) => n.toFixed(8);
  // (Square on, it is a plain move and scale: the browser keeps the type sharp.)
  if (Math.abs(X[2]) + Math.abs(Y[2]) < 1e-7)
    return `matrix(${f(X[0])},${f(X[1])},${f(Y[0])},${f(Y[1])},${(a[0] / k).toFixed(3)},${(a[1] / k).toFixed(3)})`;
  return `matrix3d(${f(X[0])},${f(X[1])},0,${f(X[2])},${f(Y[0])},${f(Y[1])},0,${f(Y[2])},0,0,1,0,${(a[0] / k).toFixed(4)},${(a[1] / k).toFixed(4)},0,1)`;
}
