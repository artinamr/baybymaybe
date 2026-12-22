/**
 * The film's text beats, in film time: plain numbers, with no three.js behind
 * them, so the page's chapter components (Build, Why) can read them without
 * pulling the 3D into the page's first bundle. lib/choreo.ts re-exports them
 * and reads them for the film itself.
 */

/** The three disciplines' windows in S (the text beats follow them)… */
export const DISCIPLINE_S = [3.3, 4.12, 5.08, 6.0];
/** …and where each one's words leave, ahead of the next: a breath with nothing said, so two great words never cross. */
export const DISCIPLINE_OUT = [3.93, 4.86, 9];
/** The three WHY claims' windows in S. */
export const WHY_S = [7.05, 7.82, 8.5, 9.3];
/** Nothing is said while the stone opens and lets the lens out. */
export const WHY_HUSH = [8.38, 8.86];
