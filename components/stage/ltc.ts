import * as THREE from "three";
import { LTC_B64, LTC_SCAN } from "./ltcData";

/**
 * THE AREA LIGHT'S TABLES, without three's 246 KB of number literals.
 *
 * A RectAreaLight (CursorLight) needs two 64×64 RGBA lookup tables, the
 * linearly transformed cosines fit (Heitz, Dupuy, Hill and Neubelt).
 * three ships them as decimal literals (RectAreaLightTexturesLib, 102 KB
 * gzipped: two thirds of the stage chunk). `ltcData.ts` holds the same
 * numbers, losslessly: each literal is a sign, a six-digit mantissa and a
 * power of ten, predicted from its neighbours in the table and stored as
 * the difference (scripts/ltc-encode.mjs; 47 KB gzipped).
 *
 * Decoding gives every literal's exact double (a six-digit integer divided
 * by an exact power of ten is correctly rounded, as the literal is), so the
 * textures below are bit for bit the ones three's
 * RectAreaLightUniformsLib.init() makes (`node scripts/ltc-encode.mjs
 * --check` compares them).
 */

const N = 64;
const PLANE = N * N;
/** 10^0 … 10^22, every one exact as a double. */
const POW10 = [1, 1e1, 1e2, 1e3, 1e4, 1e5, 1e6, 1e7, 1e8, 1e9, 1e10, 1e11, 1e12, 1e13, 1e14, 1e15, 1e16, 1e17, 1e18, 1e19, 1e20, 1e21, 1e22];

/** The value a key stands for: 0, or ±(six-digit mantissa) × 10^exponent. */
function value(k: number): number {
  if (k === 0) return 0;
  const a = Math.abs(k) - 1;
  const ex = Math.floor(a / 900000) - 60;
  const m = (a % 900000) + 100000;
  const v = ex >= 0 ? (ex <= 22 ? m * POW10[ex] : Number(`${m}e${ex}`)) : ex >= -22 ? m / POW10[-ex] : Number(`${m}e${ex}`);
  return k < 0 ? -v : v;
}

/** The literals of both tables, in three's order (16384 each). */
export function decodeLTC(): [Float64Array, Float64Array] {
  const bin = atob(LTC_B64);
  const n = 8 * PLANE;
  const keys = new Float64Array(n);
  const scan = new Float64Array(PLANE);
  for (let p = 0; p < 8; p++) {
    const pred = LTC_SCAN[2 * p];
    const flip = LTC_SCAN[2 * p + 1] === 1;
    for (let i = 0; i < PLANE; i++) {
      const j = p * PLANE + i;
      const z = (bin.charCodeAt(j) | (bin.charCodeAt(n + j) << 8) | (bin.charCodeAt(2 * n + j) << 16) | (bin.charCodeAt(3 * n + j) << 24)) >>> 0;
      const r = z % 2 === 1 ? -(z + 1) / 2 : z / 2;
      const row = i >> 6;
      const col = i & 63;
      let q = 0;
      if (pred === 1) q = col > 0 && row > 0 ? scan[i - 1] + scan[i - N] - scan[i - N - 1] : col > 0 ? scan[i - 1] : row > 0 ? scan[i - N] : 0;
      else if (pred === 2) q = col > 1 ? 2 * scan[i - 1] - scan[i - 2] : col > 0 ? scan[i - 1] : row > 0 ? scan[i - N] : 0;
      else if (pred === 3) q = row > 1 ? 2 * scan[i - N] - scan[i - 2 * N] : row > 0 ? scan[i - N] : col > 0 ? scan[i - 1] : 0;
      const key = q + r;
      scan[i] = key;
      // Plane p is table p >> 2, channel p & 3; scanned by rows, or by columns when flipped.
      const texel = flip ? col * N + row : i;
      keys[(p >> 2) * 4 * PLANE + texel * 4 + (p & 3)] = key;
    }
  }
  const a = new Float64Array(4 * PLANE);
  const b = new Float64Array(4 * PLANE);
  for (let i = 0; i < 4 * PLANE; i++) {
    a[i] = value(keys[i]);
    b[i] = value(keys[4 * PLANE + i]);
  }
  return [a, b];
}

/** Exactly as three's RectAreaLightTexturesLib.init() builds them. */
function textures(mat: Float64Array) {
  const float = new THREE.DataTexture(
    new Float32Array(mat),
    N,
    N,
    THREE.RGBAFormat,
    THREE.FloatType,
    THREE.UVMapping,
    THREE.ClampToEdgeWrapping,
    THREE.ClampToEdgeWrapping,
    THREE.LinearFilter,
    THREE.NearestFilter,
    1
  );
  float.needsUpdate = true;
  const h = new Uint16Array(mat.length);
  for (let i = 0; i < mat.length; i++) h[i] = THREE.DataUtils.toHalfFloat(mat[i]);
  const half = new THREE.DataTexture(
    h,
    N,
    N,
    THREE.RGBAFormat,
    THREE.HalfFloatType,
    THREE.UVMapping,
    THREE.ClampToEdgeWrapping,
    THREE.ClampToEdgeWrapping,
    THREE.LinearFilter,
    THREE.NearestFilter,
    1
  );
  half.needsUpdate = true;
  return { float, half };
}

/** In place of RectAreaLightUniformsLib.init(): the renderer's uniform library gets the four tables. */
export function initLTC(): void {
  const [m1, m2] = decodeLTC();
  const t1 = textures(m1);
  const t2 = textures(m2);
  const lib = THREE.UniformsLib as unknown as Record<string, THREE.DataTexture>;
  lib.LTC_FLOAT_1 = t1.float;
  lib.LTC_FLOAT_2 = t2.float;
  lib.LTC_HALF_1 = t1.half;
  lib.LTC_HALF_2 = t2.half;
}
