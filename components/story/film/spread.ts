/**
 * WHAT THE WAY THROUGH THE BROWSER DOES TO THE FILM'S COLOURS, and what undoes it.
 *
 * The film has one colour for every four of its pixels. A picture the card has
 * decoded comes to WebGL as RGB, and on the way each colour is spread over the
 * pixels round it, as a card makes anything twice as large: three parts of its
 * own and one of its neighbour's, across and down. That is a little soft for
 * the picture; and in the strip under it, where the colours say how things
 * move, it mixes what a thing does with what the thing beside it does.
 *
 * It can be undone to the last bit, if one knows how it was done, and browsers
 * needn't say. But each way leaves its own mark: something that holds for all
 * the pixels, whatever the colours are. So it is read off a few rows of the
 * film itself.
 */
export type Four = [number, number, number, number];

/** How much of each of four pixels in a row makes the colour of the middle two. */
const WAYS: Four[] = [
  // Its colours stand in the middle of their pixels.
  [-0.25, 0.75, 0.75, -0.25],
  // They stand on the first one, and the second is half way to the next.
  [0, 1, 0, 0],
  // Both pixels have the very same (or nobody knows yet: then their mean is the least wrong).
  [0, 0.5, 0.5, 0],
];
export const MEAN: Four = WAYS[2];

/** Only where the colours change by so much from one to the next is there anything to be seen of it... */
const STEP = 0.015;
/** ...and in so many places at least. */
const ENOUGH = 60;

/** Red, green and blue of a sample without light or colour, if its black and its middle were not taken off: (16, 128, 128) of 255. */
export const OFF = [0.97293, -0.30147, 1.13341] as const;

/**
 * Ten-bit pictures the card has decoded come through the browser with a little taken off (Chrome and Edge 159 on Windows
 * count them as if they had eight: all three of light and colours by a 256th, so white arrives as 253, 254, 253 and
 * every grey a touch green). The depth picture is grey, but where things move by themselves (that is what its colour
 * says): so all that is nearly grey in it tells whether it is so here. `a`: rows of it, RGBA. (None: they don't tell.)
 */
export function taken(a: Uint8Array): number | null {
  let n = 0;
  let r = 0;
  let b = 0;
  for (let i = 0; i < a.length; i += 4) {
    if (a[i + 1] < 10 || a[i + 1] > 245 || Math.abs(a[i + 1] - a[i]) > 3 || Math.abs(a[i + 1] - a[i + 2]) > 3) continue;
    n++;
    r += a[i + 1] - a[i];
    b += a[i + 1] - a[i + 2];
  }
  if (n < 2000) return null;
  // How many 256ths, by its red and by its blue.
  const [x, y] = [r / n / (OFF[0] - OFF[1]), b / n / (OFF[2] - OFF[1])];
  return Math.abs(x - y) < 0.4 && x + y > 1 && x + y < 3 ? 1 / 256 : 0;
}

/**
 * A browser that makes red, green and blue of a picture by itself, before it hands it over (Firefox 162 on Windows), counts
 * with small whole numbers, and the one for blue doesn't fit: it takes 2 where 2.11 would be right. So the film's violet
 * comes a little grey, lamplight a little cold, and things seem to go less far across than they do. How much it is, a
 * picture made by hand tells (`TRY`: its two halves, light and blueness as the film has them); what `blue` they came out
 * with gives what puts it right: that much of how blue a pixel is comes on top.
 */
export const TRY = [
  [92, 202],
  [180, 60],
] as const;
export function weak(blue: readonly [number, number]): number {
  const [a, b] = TRY.map(([y, u], i) => [blue[i] - ((y - 16) * 255) / 219, ((u - 128) * 255) / 224]);
  const has = (a[0] - b[0]) / (a[1] - b[1]);
  // (Anything else than a little too weak is something else.)
  return has > 1.6 && has < 1.83 ? (1.8556 - has) / (0.9278 * has + 0.13396) : 0;
}

/**
 * `a`: RGBA, `w` pixels across, rows from an even one on. Across and down, what makes the film's own colours out of the
 * pixels (none: there isn't enough colour in these rows to tell).
 */
export function spread(a: Uint8Array, w: number, h: number): { across: Four; down: Four } | null {
  const c = [new Float32Array(w * h), new Float32Array(w * h)];
  for (let i = 0, k = 0; k < w * h; i += 4, k++) {
    const y = 0.2126 * a[i] + 0.7152 * a[i + 1] + 0.0722 * a[i + 2];
    // (What was cut off at black or white tells nothing.)
    const cut = Math.min(a[i], a[i + 1], a[i + 2]) < 1 || Math.max(a[i], a[i + 1], a[i + 2]) > 254;
    c[0][k] = cut ? NaN : (a[i + 2] - y) / 1.8556 / 255;
    c[1][k] = cut ? NaN : (a[i] - y) / 1.5748 / 255;
  }
  const look = (one: number, next: number, lines: number, n: number): Four | null => {
    const off = [0, 0, 0];
    let seen = 0;
    for (const p of c)
      for (let l = 0; l < lines; l++)
        for (let i = 2; i < n - 3; i += 2) {
          const k = l * next + i * one;
          const [m, a, b, z] = [p[k - one], p[k], p[k + one], p[k + 2 * one]];
          if (!(Math.abs(z - a) > STEP || Math.abs(b - m) > STEP) || !(m + a + b + z < Infinity)) continue;
          seen++;
          // (Each over what the rounding alone makes of it.)
          off[0] += Math.abs(1.5 * a - 0.5 * m - 1.5 * b + 0.5 * z) / 2.24;
          off[1] += Math.abs(b - (a + z) / 2) / 1.22;
          off[2] += Math.abs(a - b) / 1.41;
        }
    if (seen < ENOUGH) return null;
    const best = off.indexOf(Math.min(...off));
    // (One of them must hold, and clearly.)
    return off.every((o, i) => i === best || o > 1.6 * off[best]) ? WAYS[best] : null;
  };
  const across = look(1, w, h, w);
  const down = look(w, 1, w, h);
  return across && down ? { across, down } : null;
}
