// The story's camera, checked against the hall's geometry, without a browser.
//
// Builds the world exactly as the film does and flies the film's own smoothed
// camera through it, in film time P. At every step the hall is where the film
// puts it (the tables turning over, the stamps, the claws, the two people), and
// each solid thing within reach is measured triangle by triangle:
//   CLEARANCE  how close the eye comes to any surface; < 0.2 m FAIL, < 0.5 m warn
//   TILES      a tile within 0.6 m of the lens; < 0.25 m FAIL
//   GROUND     the eye under 0.25 m above the floor, or behind the wall: FAIL
// usage: node tools/qa/story-camera.mjs [step=0.01] [from=0] [to=FILM_LEN] [--phone]
import { FILM_LEN, MeshBVH, THREE, at, buildWorld, runs } from "./story-world.mjs";

const args = process.argv.slice(2);
const phoneAt = args.indexOf("--phone");
if (phoneAt >= 0) args.splice(phoneAt, 1);
const [step = 0.01, from = 0, to = FILM_LEN] = args.map(Number);
const world = await (phoneAt >= 0 ? buildWorld(390, 844) : buildWorld());
const REACH = 3;

const bvhs = new Map();
const bvhOf = (g) => {
  if (!bvhs.has(g)) bvhs.set(g, new MeshBVH(g.clone(), { indirect: true }));
  return bvhs.get(g);
};
const shown = (o) => {
  for (let q = o; q; q = q.parent) if (!q.visible) return false;
  return true;
};
const local = new THREE.Vector3();
const inv = new THREE.Matrix4();
const m = new THREE.Matrix4();
const hit = { point: new THREE.Vector3(), distance: 0 };
const sph = new THREE.Sphere();
const skip = new Set([world.jobs.mesh, world.jobs.shoes, world.floor.mesh]);
world.wall.group.traverse((o) => skip.add(o));

/** The nearest solid surface to the eye, and whose it is. */
function nearest(eye) {
  let best = { d: 9, who: "" };
  const measure = (g, mat, o) => {
    if (!g.boundingSphere) g.computeBoundingSphere();
    const s = mat.getMaxScaleOnAxis();
    if (s < 1e-3) return;
    sph.copy(g.boundingSphere).applyMatrix4(mat);
    if (eye.distanceTo(sph.center) - sph.radius > Math.min(REACH, best.d)) return;
    local.copy(eye).applyMatrix4(inv.copy(mat).invert());
    const r = bvhOf(g).closestPointToPoint(local, hit, 0, REACH / s);
    if (r && hit.distance * s < best.d) best = { d: hit.distance * s, who: o.name || o.parent?.name || o.material.name || `mesh ${o.id} (${o.material.type})` };
  };
  world.scene.traverse((o) => {
    if (!o.isMesh || skip.has(o)) return;
    const mat = Array.isArray(o.material) ? o.material[0] : o.material;
    // Light, beams and glows are not solid.
    if (!mat || mat.transparent || mat.type === "ShaderMaterial" || mat.blending === THREE.AdditiveBlending || !shown(o)) return;
    if (o.isInstancedMesh)
      for (let i = 0; i < o.count; i++) {
        o.getMatrixAt(i, m);
        measure(o.geometry, m.premultiply(o.matrixWorld), o);
      }
    else measure(o.geometry, o.matrixWorld, o);
  });
  return best;
}

const rows = [];
const t0 = performance.now();
for (let P = from; P <= to + 1e-9; P += step) {
  at(world, P);
  const eye = world.camera.position;
  const n = nearest(eye);
  let tile = 9;
  const T = world.jobs["mats"];
  const there = world.jobs["there"];
  for (let i = 0; i < there.length; i++) if (there[i]) tile = Math.min(tile, Math.hypot(T[i * 16 + 12] - eye.x, T[i * 16 + 13] - eye.y, T[i * 16 + 14] - eye.z) - 0.35);
  rows.push({ P: +P.toFixed(3), clear: n.d, who: n.who, tile, low: eye.y < 0.25 || eye.z < -2.2, eye: eye.toArray().map((x) => +x.toFixed(2)) });
}
let fails = 0;
const report = (title, key, warn, fail) => {
  const list = runs(rows, (r) => r[key] < warn);
  console.log(`${title}: ${list.length}`);
  for (const r of list) {
    const w = r.rows.reduce((a, b) => (b[key] < a[key] ? b : a));
    const f = w[key] < fail;
    if (f) fails++;
    console.log(`  ${f ? "FAIL" : "warn"} P ${r.from}..${r.to}  closest ${w[key].toFixed(2)} m at P ${w.P}, eye ${w.eye.join(", ")}  ${key === "clear" ? w.who : ""}`);
  }
};
report("CLEARANCE (within 0.5 m of a surface)", "clear", 0.5, 0.2);
report("TILES (within 0.6 m of the lens)", "tile", 0.6, 0.25);
const tight = rows.reduce((a, b) => (b.clear < a.clear ? b : a));
console.log(`  (the tightest place: ${tight.clear < 9 ? `${tight.clear.toFixed(2)} m from ${tight.who} at P ${tight.P}` : `nothing solid within ${REACH} m`})`);
const low = runs(rows, (r) => r.low);
console.log(`GROUND: ${low.length}`);
for (const r of low) console.log(`  FAIL P ${r.from}..${r.to}  eye ${r.rows[0].eye.join(", ")}`);
fails += low.length;
console.log(`${fails ? "FAIL" : "PASS"}: ${fails} problem run(s), ${rows.length} places, ${((performance.now() - t0) / 1000).toFixed(0)} s`);
process.exitCode = fails ? 1 : 0;
