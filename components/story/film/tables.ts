import * as THREE from "three";
import { Batch, block } from "./model";
import { part, soft } from "./mats";
import { STRIP, WHEEL_HOLE } from "./floor";
import { settle, smooth } from "./ease";
import { rnd } from "./line";

/**
 * THE TURNTABLES: the floor under the line is a row of slabs, each with the
 * old machine standing on it and the new one hanging, folded, underneath. At
 * the turn's wave the old machine folds down, the slab goes over, and the new
 * one stands up out of it: the same place, the other way of working.
 */

/** The parts of a machine, by what they are made of (each a draw call). */
export class Kit {
  /** Painted and glazed; bare metal; rubber, wood and iron. */
  readonly paint = new Batch();
  readonly metal = new Batch();
  readonly matte = new Batch();
}
export const KIT_MATS = {
  paint: part(0.34, 0, 1.05),
  metal: part(0.3, 1, 1.15),
  matte: part(0.62, 0, 0.9),
};

export type Table = {
  x0: number;
  x1: number;
  /** The group that turns (at the floor), and the two machines on it. */
  group: THREE.Group;
  old: THREE.Group;
  neu: THREE.Group;
  slab: THREE.Mesh;
  d: number;
  /** How far over it is (0 old up … 1 new up). */
  k: number;
};

export class Tables {
  readonly list: Table[] = [];
  readonly root = new THREE.Group();

  constructor(private floorMat: THREE.Material) {}

  /** A turntable from x0 to x1 (the wheel's own is a square). */
  add(x0: number, x1: number, build: { old?: (k: Kit, g: THREE.Group) => void; neu?: (k: Kit, g: THREE.Group) => void }, wheel = false): Table {
    const zc = wheel ? (WHEEL_HOLE.z0 + WHEEL_HOLE.z1) / 2 : 0;
    const depth = wheel ? WHEEL_HOLE.z1 - WHEEL_HOLE.z0 : STRIP * 2;
    const group = new THREE.Group();
    // It turns about the middle of its slab.
    group.position.set(0, -0.045, zc);
    const inner = new THREE.Group();
    inner.position.set(0, 0.045, -zc);
    const slab = new THREE.Mesh(block(x1 - x0 - 0.012, 0.09, depth - 0.012, 0.004), this.floorMat);
    slab.position.set((x0 + x1) / 2, 0, 0);
    slab.receiveShadow = true;
    slab.renderOrder = 2;
    const old = new THREE.Group();
    const neu = new THREE.Group();
    old.add(inner);
    const under = new THREE.Group();
    under.position.set(0, -0.045, 0);
    under.rotation.x = Math.PI;
    const inner2 = new THREE.Group();
    inner2.position.set(0, 0, -zc);
    under.add(inner2);
    neu.add(under);
    // (Seen from under, the new machine's own up is down: the slab's underside is its floor.)
    old.position.y = 0;
    group.add(slab, old, neu);
    for (const [fn, g] of [
      [build.old, inner],
      [build.neu, inner2],
    ] as const) {
      if (!fn) continue;
      const kit = new Kit();
      fn(kit, g);
      for (const key of ["paint", "metal", "matte"] as const) {
        if (kit[key].empty) continue;
        const m = new THREE.Mesh(kit[key].build(), KIT_MATS[key]);
        m.castShadow = m.receiveShadow = true;
        g.add(m);
      }
    }
    this.root.add(group);
    const t: Table = { x0, x1, group, old, neu, slab, d: Math.hypot((x0 + x1) / 2 - 24.4, wheel ? 0 : 3), k: 0 };
    this.list.push(t);
    return t;
  }

  /** The wave: `k` 0..1 as it spreads over the floor; `grow` 0..1 as the new machines stand up behind it. */
  update(k: number, grow: number) {
    const R = k * 62;
    for (const t of this.list) {
      const u = k <= 0 ? 0 : k >= 1 ? 1 : Math.min(1, Math.max(0, (R - t.d) / 12));
      t.k = u;
      const turnK = smooth(Math.min(1, Math.max(0, (u - 0.18) / 0.62)));
      t.group.rotation.x = -settle(turnK, 0.4) * Math.PI;
      t.group.position.y = -0.045 + Math.sin(turnK * Math.PI) * 0.55;
      // The old folds flat into the slab, then the slab goes.
      const fold = 1 - smooth(Math.min(1, u / 0.42)) * 0.985;
      t.old.scale.y = Math.max(0.012, fold);
      t.old.visible = u < 0.62;
      const g = grow >= 1 ? 1 : settle(Math.min(1, Math.max(0, (grow * 1.7 - t.d / 34 - rnd(t.x0) * 0.08) / 0.7)), 0.55);
      t.neu.scale.y = Math.max(0.012, g);
      t.neu.visible = u > 0.4;
    }
  }
}

export { soft };
