/**
 * The film's text beats, in film time: plain numbers, with no three.js behind
 * them, so the page's chapter components (Build, Why) can read them without
 * pulling the 3D into the page's first bundle. lib/choreo.ts re-exports them
 * and reads them for the film itself.
 */

/** The three disciplines' windows in S (the text beats follow them). */
export const DISCIPLINE_S = [2.95, 3.95, 4.97, 6.0];
/** The three WHY claims' windows in S. */
export const WHY_S = [7.05, 7.85, 8.45, 9.3];
