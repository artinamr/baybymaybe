// The story film's hall, built in Node without a browser or a GPU, for the
// checks that need its places and movements, not its picture (story-camera,
// story-flow, story-pops). Not a tool of its own.
import { readFile } from "node:fs/promises";
import { createJiti } from "jiti";

// Canvases (the tiles' print, the boards, the wall's pictures) draw nothing here: a silent stand-in is enough.
const ctx2d = new Proxy(
  {},
  {
    get: (_, k) =>
      k === "measureText"
        ? () => ({ width: 10 })
        : k === "createLinearGradient" || k === "createRadialGradient"
          ? () => ({ addColorStop() {} })
          : k === "getImageData"
            ? (_x, _y, w, h) => ({ data: new Uint8ClampedArray(4 * w * h) })
            : () => {},
    set: () => true,
  }
);
const canvas = () => ({ width: 0, height: 0, style: {}, getContext: () => ctx2d });
globalThis.document = { createElement: canvas, body: {}, documentElement: {}, fonts: { ready: Promise.resolve() } };
globalThis.getComputedStyle = () => ({ getPropertyValue: () => "" });

const root = new URL("../../", import.meta.url);
const jiti = createJiti(new URL("index.js", root).href, { alias: { "@": new URL(".", root).pathname.replace(/^\/([A-Za-z]:)/, "$1") } });
export const film = (f) => jiti.import(new URL(`components/story/film/${f}`, root).href);
export const THREE = await jiti.import("three");
export const { MeshBVH } = await jiti.import("three-mesh-bvh");
export const { FILM_LEN } = await jiti.import(new URL("components/story/timeline.ts", root).href);
export const { cameraSmooth, newCam } = await film("camera.ts");

// The rooms the materials reflect are drawn on the GPU: not needed here.
THREE.PMREMGenerator.prototype.fromScene = () => ({ texture: new THREE.Texture(), dispose() {} });

// The models come off the disk instead of the network.
globalThis.fetch = async (url) => new Response(await readFile(new URL(`public${String(url)}`, root)));

/** The film's world, `W` x `H`, on a stand-in renderer (it only sets flags on it while it builds). */
export async function buildWorld(W = 1440, H = 900) {
  await (await film("pack.ts")).loadModels();
  const { World } = await film("world.ts");
  const gl = { shadowMap: { enabled: false, type: 0 }, getContext: () => ({}), capabilities: { maxSamples: 4 }, extensions: { has: () => false }, getRenderTarget: () => null, setRenderTarget() {} };
  const world = new World(gl, { phone: W < 600, quality: 1, reduced: false });
  world.setSize(W, H, 1);
  return world;
}
/** Run the film to P (frozen: everything lands where the film puts it). */
export const at = (world, P, time = 8, dt = 0) => world.update({ dt, time, P, pointer: { x: 0, y: 0, has: false } });

/** Neighbouring rows that match a test, as [{ from, to, rows }]. */
export function runs(rows, test) {
  const out = [];
  let cur = null;
  for (const r of rows) {
    if (test(r)) {
      if (!cur) out.push((cur = { from: r.P, to: r.P, rows: [] }));
      cur.to = r.P;
      cur.rows.push(r);
    } else cur = null;
  }
  return out;
}
