// Nothing appears, vanishes or jumps in view, without a browser: every tile of
// the story film, the two people, the stamps and the claws, step by step
// through the whole film as it plays. Lists anything that
//   APPEARS / GOES   turns on or off while its place is in the frame
//   JUMPS            moves more than 0.45 m in one step (a tile falling at full
//                    speed does about 0.2 at the default step)
// Occlusion is not known here (a tile behind a machine is "in the frame"), nor
// the dark of the turn: look at the frames either side of a line before calling
// it a pop. usage: node tools/qa/story-pops.mjs [step=0.005] [from=0] [to=FILM_LEN]
import { FILM_LEN, THREE, at, buildWorld, runs } from "./story-world.mjs";

const [step = 0.005, from = 0, to = FILM_LEN] = process.argv.slice(2).map(Number);
const world = await buildWorld();
const J = world.jobs;
const frustum = new THREE.Frustum();
const ball = new THREE.Sphere();
const m = new THREE.Matrix4();
const inView = (p, r) => frustum.intersectsSphere(ball.set(p, r));
const objs = { Sam: J.sam ?? null, owner: world.owner.root };
world.oldLine.stamps.forEach((s, i) => (objs[`stamp ${i + 1}`] = s));
world.oldLine.claws.forEach((c, i) => (objs[`claw ${i + 1}`] = c.arm));
for (const k of Object.keys(objs)) if (!objs[k]) delete objs[k];
const N = J["there"].length;
const prev = new Map();
const found = [];
// (Played, not frozen: about six seconds a screen.)
const dt = step * 6;
let time = 20;
at(world, from, time);
const shown = (o) => {
  for (let q = o; q; q = q.parent) if (!q.visible) return false;
  return true;
};
for (let P = from; P <= to + 1e-9; P += step) {
  time += dt;
  at(world, P, time, Math.min(0.05, dt));
  const cam = world.camera;
  cam.updateMatrixWorld();
  frustum.setFromProjectionMatrix(m.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse));
  const look = (id, on, p, r) => {
    const was = prev.get(id);
    const seen = inView(p, r);
    if (was) {
      if (on && !was.on && seen) found.push({ P: +P.toFixed(3), id, what: "appears", p: p.clone() });
      else if (!on && was.on && inView(was.p, r)) found.push({ P: +P.toFixed(3), id, what: "goes", p: was.p });
      else if (on && was.on && (seen || was.seen)) {
        const d = p.distanceTo(was.p);
        if (d > 0.45) found.push({ P: +P.toFixed(3), id, what: `jumps ${d.toFixed(2)} m`, p: p.clone() });
      }
    }
    prev.set(id, { on, p: p.clone(), seen });
  };
  const M = J["mats"];
  const p = new THREE.Vector3();
  for (let i = 0; i < N; i++) {
    const o = i * 16;
    // (A tile shrunk to nothing is not there.)
    const s = Math.hypot(M[o], M[o + 1], M[o + 2]);
    look(`tile ${i}`, !!J["there"][i] && s > 0.05, p.set(M[o + 12], M[o + 13], M[o + 14]), 0.3);
  }
  for (const [k, o] of Object.entries(objs)) look(k, shown(o), o.getWorldPosition(p), 0.4);
}
// Gathered: how many, of what, over which stretch.
found.forEach((f) => (f.kind = f.what.split(" ")[0]));
for (const kind of ["appears", "goes", "jumps"]) {
  const list = runs(
    [...new Set(found.filter((f) => f.kind === kind).map((f) => f.P))].map((P) => ({ P })),
    () => true
  ).flatMap((r) => r.rows);
  const groups = [];
  for (const { P } of list) {
    const g = groups[groups.length - 1];
    if (g && P - g.to < step * 4) g.to = P;
    else groups.push({ from: P, to: P });
  }
  console.log(`${kind.toUpperCase()}: ${groups.length} stretch(es)`);
  for (const g of groups) {
    const f = found.filter((x) => x.kind === kind && x.P >= g.from && x.P <= g.to);
    const a = f[0];
    console.log(`  P ${g.from}..${g.to}  ${f.length} time(s), ${new Set(f.map((x) => x.id)).size} thing(s), first ${a.id} ${a.what} at ${a.p.toArray().map((x) => x.toFixed(1)).join(", ")}`);
  }
}
