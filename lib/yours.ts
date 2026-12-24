/**
 * THE VISITOR'S OWN NAME in the film's last scene (Audit.tsx): what they typed,
 * and how the glass answers it. Plain numbers and a string, no three.js, so the
 * page can read it without the 3D (as lib/beats.ts). It stays in this browser:
 * nothing is sent until the form is.
 */
export const yours = {
  /** What stands behind the glass now (trimmed); "" while nobody has typed. */
  name: "",
  /** The field has the keyboard, or the pointer is on it. */
  held: false,
  /** performance.now() of the last keystroke, and how many there have been. */
  keyT: -1e9,
  keys: 0,
  /** How the page has set it: the size of the type and the width of the line (px), and where its left edge is in the frame. */
  size: 0,
  width: 0,
  left: 0,
  /** The picture the glass reads: its margin and height round the type (px). */
  box: { pad: 0, h: 0 },
};

/** The longest name the last scene sets (longer ones would be too small to be worth it). */
export const NAME_MAX = 26;

const subs = new Set<() => void>();
export function setYours(name: string): void {
  const v = name.replace(/\s+/g, " ").replace(/^\s/, "").slice(0, NAME_MAX);
  if (v !== yours.name) {
    yours.name = v;
    yours.keyT = performance.now();
    yours.keys++;
  }
  subs.forEach((f) => f());
}
export function onYours(f: () => void): () => void {
  subs.add(f);
  return () => {
    subs.delete(f);
  };
}
export const yoursName = () => yours.name.trim();
