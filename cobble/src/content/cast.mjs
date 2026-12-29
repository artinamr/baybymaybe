// Whose picture is where. The sheets are packed by tools/cast.py; every picture
// in them is Sid's, Peter's or Cobble's own (docs/SOURCES.md says which video).

/** The sheets: how many cells across and down, and how big one cell is. */
export const SHEETS = {
  cast: { cols: 8, rows: 4, w: 384, h: 288 },
  clips: { cols: 5, rows: 4, w: 252, h: 184 },
  shots: { cols: 4, rows: 4, w: 512, h: 288 },
  style: { cols: 3, rows: 1, w: 360, h: 640 },
  strips: { cols: 17, rows: 1, w: 108, h: 60 },
  word: { cols: 6, rows: 2, w: 360, h: 480 },
  // The video in the wall at the top is one too: ten clips side by side (tools/cut.py). The
  // small one is for phones.
  wall: { cols: 5, rows: 2, w: 384, h: 288 },
  "wall-small": { cols: 5, rows: 2, w: 240, h: 180 },
};

/** A cell as a CSS background-position. The styles draw it 1% larger than the box it is in
 *  (background-size: cols x 101%, rows x 101%), so the next cell never shows at the edge. */
export const at = (sheet, i) => {
  const { cols, rows } = SHEETS[sheet], place = (k, n) => +(((1.01 * (k + 0.5) - 0.5) / (1.01 * n - 1)) * 100).toFixed(3);
  return `${place(i % cols, cols)}% ${place(Math.floor(i / cols), rows)}%`;
};

/** Where to look in each cell of the word sheet, across and down: 0 is the left or the top. */
export const WORD_LOOKS = [[0.5, 0.5], [0.5, 0.5], [0.5, 0.4], [0.5, 0.5], [0.5, 0.4], [0.5, 0.4], [0.5, 0.6], [0.5, 0.3], [0.5, 0.5], [0.5, 0.6], [0.5, 0.7], [0.5, 0.6]];

/** The ten clips that play in the wall, by what they look like: two that look alike never stand
 *  side by side for long. Clip 0 is cell 0 of the wall's video, and cell 0 of cast.webp is its
 *  first frame, so a stone can start to move without a jump. */
export const PLAYS = ["sid", "garden", "garden", "sid", "sky", "timber", "desk", "desk", "sid", "sky"];

// The wall at the top: twenty stones, one for each of the twenty clips the film goes on to cut.
// Ten of them play. The other ten are stills that cut with them; each is one of their videos,
// and shows a different moment of it every time. What comes first gets the biggest stones. On
// the way into the film every stone cuts to one of the clips Peter filmed.
/** @type {[sheet: "cast" | "clips", cells: number[], look: string, clip: number][]} */
export const WALL = [
  ...PLAYS.map((look, i) => ["cast", [i], look, i]),
  ["cast", [10, 11, 12], "hello", -1],      // Sid says hello
  ["cast", [16, 17], "stone", -1],          // a real cobblestone, and Peter having a closer look
  ["cast", [18, 19], "globe", -1],
  ["cast", [13, 14, 15], "ad", -1],         // Cobble's own ad
  ["cast", [20, 21], "win", -1],            // Sid: how to win
  ["cast", [27, 28], "mirror", -1],
  ["cast", [25, 26], "stripes", -1],
  ["cast", [23, 24], "park", -1],
  ["cast", [30, 31], "phone", -1],
  ["cast", [22, 29], "suit", -1],
];
