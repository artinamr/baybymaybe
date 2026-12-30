/**
 * THE HALL'S ECHO, worked out from the hall itself: 117 m long, 45 m wide, 19 m high (docs/STORY-SOUND.md). A sound at
 * the middle of the line, heard by two microphones 14 m off, half a metre apart and turned a little away from each other.
 *
 * Its first half second is made of the ways the sound can take: straight to a wall, by the roof, from wall to wall
 * (mirror images of the hall, as many as there are). On each surface some of it is lost, by how high it is, and some is
 * scattered: by the machines, the columns, the heaps of tiles. After that there are too many ways to tell apart: noise,
 * dying away in every band as fast as the hall's surfaces and its air take it.
 *
 * By night it is iron and concrete, and heaps of clay. By day a ceiling of cedar over a floor of white tiles: it is gone
 * sooner, and it is brighter.
 */
const SIZE = [117, 44.4, 19];
/** Where the sound is, and where it is heard (metres from the hall's west, south and bottom). */
const FROM = [58, 27.8, 2.2];
const HEAR = [54, 14.4, 3.6];
const APART = 0.5;
const SPEED = 343;

/** The middles of the bands (Hz), and how much of each the air takes (per metre: 20 degrees, half damp). */
const BANDS = [88, 177, 354, 707, 1414, 2828, 5657, 11314];
const AIR = [0.00003, 0.0001, 0.0003, 0.0008, 0.0014, 0.0036, 0.011, 0.034];

/** What the walls, the floor and the roof take of every band at one go (0..1), and how much of what is left they scatter. */
type Hall = { walls: number[]; floor: number[]; roof: number[]; scatter: number; /** How long its echo is played (seconds). */ heard: number };
export const HALLS: Record<"night" | "day", Hall> = {
  night: {
    walls: [0.17, 0.14, 0.12, 0.12, 0.13, 0.14, 0.15, 0.17],
    floor: [0.17, 0.2, 0.24, 0.27, 0.29, 0.31, 0.33, 0.35],
    roof: [0.3, 0.27, 0.23, 0.2, 0.19, 0.19, 0.2, 0.22],
    scatter: 0.5,
    heard: 3.9,
  },
  day: {
    walls: [0.24, 0.21, 0.19, 0.18, 0.17, 0.17, 0.17, 0.18],
    floor: [0.12, 0.12, 0.13, 0.14, 0.15, 0.16, 0.17, 0.18],
    roof: [0.52, 0.5, 0.46, 0.42, 0.38, 0.35, 0.34, 0.34],
    scatter: 0.4,
    heard: 3.1,
  },
};

/** Up to here each way by itself; from here on noise (seconds). */
const [EACH, ALL] = [0.28, 0.52];
/** How much of what one ear hears the other hears as well: on a telephone, which has one loudspeaker for both, half of the echo would be gone without it. */
const SHARED = 0.2;
/** Into so many pieces what is scattered breaks. */
const BITS = 14;
const BLOCK = 1024;

/** How long each band rings (seconds to a millionth of its power), by Eyring's rule. */
export function rings({ walls, floor, roof }: Hall): number[] {
  const [l, w, h] = SIZE;
  const [side, flat] = [2 * h * (l + w), l * w];
  const all = side + 2 * flat;
  return BANDS.map((_, k) => {
    const a = (side * walls[k] + flat * (floor[k] + roof[k])) / all;
    return (0.161 * l * w * h) / (-all * Math.log(1 - a) + 4 * AIR[k] * l * w * h);
  });
}

/**
 * The echo for two ears, a little at a time (it is made behind the start screen, between pictures). Its strength: what is
 * played into it comes out as strong as it went in, in the middle of the spectrum.
 */
export function* hall(which: "night" | "day", rate: number): Generator<void, Float32Array[]> {
  const room = HALLS[which];
  const { walls, floor, roof, scatter } = room;
  const K = BANDS.length;
  const T = rings(room);
  let s = which === "day" ? 0x3c6ef372 : 0x1f83d9ab;
  const rnd = () => {
    s ^= s << 13;
    s ^= s >>> 17;
    s ^= s << 5;
    return s / 2147483648;
  };

  /* ---- each way by itself ---- */
  const n0 = Math.ceil(ALL * rate);
  const ways = [0, 1].map(() => BANDS.map(() => new Float32Array(n0 + 2)));
  // (Where the echo is as strong as the sound itself: with that everything has its measure.)
  const mid = (0.161 * SIZE[0] * SIZE[1] * SIZE[2]) / T[3];
  const reach = Math.sqrt(mid / (16 * Math.PI));
  const ears = [-1, 1].map((side) => ({ x: HEAR[0] + (side * APART) / 2, ax: side * 0.77, ay: 0.64 }));
  const near = Math.hypot(...FROM.map((v, i) => v - HEAR[i]));
  const far = near + SPEED * ALL;
  const turns = SIZE.map((v) => Math.ceil(far / (2 * v)));
  const kept = (k: number, sides: number, down: number, up: number) => Math.pow(1 - walls[k], sides / 2) * Math.pow(1 - floor[k], down / 2) * Math.pow(1 - roof[k], up / 2);
  for (let i = -turns[0]; i <= turns[0]; i++)
    for (let j = -turns[1]; j <= turns[1]; j++) {
      for (let u = -turns[2]; u <= turns[2]; u++) {
        for (let q = 0; q < 8; q++) {
          const [a, b, c] = [q & 1, (q >> 1) & 1, q >> 2];
          const at = [2 * i * SIZE[0] + (a ? -FROM[0] : FROM[0]), 2 * j * SIZE[1] + (b ? -FROM[1] : FROM[1]), 2 * u * SIZE[2] + (c ? -FROM[2] : FROM[2])];
          const sides = Math.abs(i - a) + Math.abs(i) + Math.abs(j - b) + Math.abs(j);
          const [down, up] = [Math.abs(u - c), Math.abs(u)];
          const many = sides + down + up;
          const away = Math.hypot(at[0] - HEAR[0], at[1] - HEAR[1], at[2] - HEAR[2]);
          // (Not the sound itself, nor what comes off the floor right after it: that is in the recordings.)
          if (!many || away > far || away - near < 6) continue;
          const own = BANDS.map((_, k) => kept(k, sides, down, up) * Math.exp((-AIR[k] * away) / 2));
          const straight = Math.pow(1 - scatter, many);
          // Some of it goes on as it came; the rest is broken up, and comes a little later.
          const bits = [[0, Math.sqrt(straight)]];
          for (let m = 0; m < BITS; m++) bits.push([-0.005 * many * Math.log(0.5 + 0.4999 * rnd()), (rnd() > 0 ? 1 : -1) * Math.sqrt((1 - straight) / BITS)]);
          ears.forEach((ear, e) => {
            const [dx, dy, dz] = [at[0] - ear.x, at[1] - HEAR[1], at[2] - HEAR[2]];
            // (No wall is a mirror: every way is a hand longer or shorter, and to each ear by a hand of its own.)
            const r = Math.hypot(dx, dy, dz) + 0.12 * Math.sqrt(many) * rnd();
            const v = (reach / r) * (0.94 + (0.58 * (dx * ear.ax + dy * ear.ay)) / r);
            for (const [later, part] of bits) {
              const t = (r - near) / SPEED + later;
              const x = t * rate;
              const o = Math.floor(x);
              if (o >= n0) continue;
              const by = v * part * Math.sqrt(1 - Math.min(1, Math.max(0, (t - EACH) / (ALL - EACH))));
              for (let k = 0; k < K; k++) {
                ways[e][k][o] += by * own[k] * (1 - x + o);
                ways[e][k][o + 1] += by * own[k] * (x - o);
              }
            }
          });
        }
        yield;
      }
    }

  /* ---- and then all of them together ---- */
  const n = Math.floor(room.heard * rate);
  const out = [new Float32Array(n), new Float32Array(n)];
  // How strong each band's noise begins (so that all of it together is as strong as the hall says), and how fast it goes.
  const from = T.map((t) => Math.sqrt(3 * (13.816 / (t * rate)) * (t / T[3])));
  const dies = T.map((t) => Math.exp(-6.908 / (t * rate)));
  // How alike the two ears hear it: low notes are too long for half a metre, high ones aren't alike at all.
  const alike = BANDS.map((f) => Math.sin((2 * Math.PI * f * APART) / SPEED) / ((2 * Math.PI * f * APART) / SPEED));
  // An octave each.
  const cuts = BANDS.map((f) => {
    const w = (2 * Math.PI * Math.min(f, 0.42 * rate)) / rate;
    const al = Math.sin(w) / (2 * Math.SQRT2);
    return [al / (1 + al), (-2 * Math.cos(w)) / (1 + al), (1 - al) / (1 + al)];
  });
  const kept_ = BANDS.map(() => [new Float64Array(4), new Float64Array(4)]);
  const hiss = [new Float32Array(BLOCK), new Float32Array(BLOCK)];
  const swells = new Float32Array(BLOCK);
  const end = 0.5 * rate;
  const last = [0, 0];
  const both = 1 / Math.hypot(1, SHARED);
  for (let a = 0; a < n; a += BLOCK) {
    const m = Math.min(BLOCK, n - a);
    const early = Math.max(0, Math.min(m, n0 - a));
    for (let i = 0; i < m; i++) swells[i] = Math.sqrt(Math.min(1, Math.max(0, ((a + i) / rate - EACH) / (ALL - EACH))));
    for (let k = 0; k < K; k++) {
      let g = from[k] * Math.pow(dies[k], a);
      const [p, q, by] = [alike[k], Math.sqrt(1 - alike[k] * alike[k]), dies[k]];
      for (let i = 0; i < m; i++) {
        const w = g * swells[i];
        const x = rnd();
        hiss[0][i] = w * x;
        hiss[1][i] = w * (p * x + q * rnd());
        g *= by;
      }
      const [b, a1, a2] = cuts[k];
      for (let e = 0; e < 2; e++) {
        const [d, x, way, z] = [out[e], hiss[e], ways[e][k], kept_[k][e]];
        for (let i = 0; i < early; i++) x[i] += way[a + i];
        let [x1, x2, y1, y2] = [z[0], z[1], z[2], z[3]];
        for (let i = 0; i < m; i++) {
          const y = b * (x[i] - x2) - a1 * y1 - a2 * y2;
          x2 = x1;
          x1 = x[i];
          y2 = y1;
          y1 = y;
          d[a + i] += y;
        }
        [z[0], z[1], z[2], z[3]] = [x1, x2, y1, y2];
      }
    }
    // (What the lower bands let through high up goes with the high ones; and it all ends in nothing.)
    const dull = 1 - Math.exp((-2 * Math.PI * (2600 + 15000 * Math.exp((-3.2 * a) / rate))) / rate);
    const [left, right] = out;
    let [y, z] = last;
    for (let i = a; i < a + m; i++) {
      y += (left[i] - y) * dull;
      z += (right[i] - z) * dull;
      const w = i > n - end ? both * (0.5 + 0.5 * Math.cos((Math.PI * (i - n + end)) / end)) : both;
      left[i] = w * (y + SHARED * z);
      right[i] = w * (z + SHARED * y);
    }
    [last[0], last[1]] = [y, z];
    yield;
  }
  return out;
}
