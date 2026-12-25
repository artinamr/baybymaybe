/**
 * LET'S TALK, as the glass sees it (Audit.tsx): the line on the floor behind
 * the stone, and the website the visitor types beside the button. The address
 * goes with them into the audit form (AuditForm.tsx), and every letter of it
 * sends a light down the stone (Director.tsx). Plain numbers and a string, no
 * three.js, so the page can read it without the 3D (as lib/beats.ts). It stays
 * in this browser: nothing is sent until the form is.
 */
export const yours = {
  /** The visitor's website, as typed. */
  site: "",
  /** performance.now() of the last keystroke, and how many there have been. */
  keyT: -1e9,
  keys: 0,
  /** How the page has set the line: the size of the type and its width (px), and where its left edge is in the frame. */
  size: 0,
  width: 0,
  left: 0,
  /** The picture the glass reads: its margin and height round the type (px). */
  box: { pad: 0, h: 0 },
};

const subs = new Set<() => void>();
const tell = () => subs.forEach((f) => f());
export function setSite(site: string): void {
  if (site === yours.site) return;
  yours.site = site;
  yours.keyT = performance.now();
  yours.keys++;
  tell();
}
/** The line has a new size or place (Audit.tsx measures it). */
export function setLine(size: number, width: number, left: number): void {
  if (size === yours.size && width === yours.width && left === yours.left) return;
  yours.size = size;
  yours.width = width;
  yours.left = left;
  tell();
}
export function onYours(f: () => void): () => void {
  subs.add(f);
  return () => {
    subs.delete(f);
  };
}
