// Whose picture is where. The sheets are packed by tools/cast.py; every picture
// in them is Sid's, Peter's or Cobble's own (docs/SOURCES.md says which video).

/** The sheets: how many cells across and down, and how big one cell is. */
export const SHEETS = {
  cast: { cols: 8, rows: 4, w: 384, h: 288 },
  clips: { cols: 5, rows: 4, w: 252, h: 184 },
  shots: { cols: 4, rows: 4, w: 512, h: 288 },
  upright: { cols: 9, rows: 2, w: 360, h: 640 },
  word: { cols: 6, rows: 2, w: 360, h: 480 },
};

/** A cell as a CSS background-position. The styles draw it 1% larger than the box it is in
 *  (background-size: cols x 101%, rows x 101%), so the next cell never shows at the edge. */
export const at = (sheet, i) => {
  const { cols, rows } = SHEETS[sheet], place = (k, n) => +(((1.01 * (k + 0.5) - 0.5) / (1.01 * n - 1)) * 100).toFixed(3);
  return `${place(i % cols, cols)}% ${place(Math.floor(i / cols), rows)}%`;
};

/** Where to look in each cell of the upright sheet when it is cropped: 0 is the top, 1 the bottom. */
export const LOOKS = [0.4, 0.3, 0.38, 0.1, 0.1, 0.1, 1, 0.45, 1, 0.9, 0.95, 0.9, 0.85, 0.95, 0.5, 0.8, 0.95, 0.85];

/** The same for the word sheet, across and down. The first six are what "cobble" rests on. */
export const WORD_LOOKS = [[0.5, 0.4], [0.5, 0.5], [0.7, 0.3], [0.5, 0.5], [0.7, 0.5], [0.5, 0.7], [0.5, 0.6], [0.6, 0.2], [0.5, 0.7], [0.6, 0.6], [0.5, 0.6], [0.4, 0.4]];

// The wall at the top: twenty stones, one for each of the twenty clips the film goes on to
// cut. Up here twelve of them show Sid and Cobble's own ad; on the way into the film they cut
// to Peter's. The best pictures come first and get the biggest stones. A stone with more than
// one picture is one video: it cuts between them.
/** @type {[sheet: "cast" | "clips", cells: number[], look: string][]} */
export const WALL = [
  ["cast", [0, 1, 2], "warm"],          // Sid, glasses in his hand
  ["cast", [20, 21, 22], "room"],       // three fingers up
  ["clips", [14, 15, 16], "peter"],     // Peter, the line he said six times
  ["cast", [29, 30, 31], "ad"],         // Cobble's own ad
  ["cast", [5, 6, 7], "car"],           // Sid in the car, his phone, headphones on
  ["cast", [13, 14], "green"],          // out in the park
  ["clips", [6, 7], "sky"],
  ["cast", [25, 26], "stripes"],
  ["cast", [19], "stage"],              // the cream suit
  ["clips", [0, 1, 2], "road"],
  ["cast", [23, 24], "orange"],
  ["cast", [9, 10], "night"],
  ["clips", [19], "red"],
  ["cast", [27, 28], "lamp"],
  ["cast", [16, 17], "warm"],
  ["clips", [9, 10], "sit"],
  ["cast", [3, 18], "blue"],
  ["clips", [12, 11], "night"],
  ["clips", [5], "field"],
  ["clips", [13], "walk"],
];
