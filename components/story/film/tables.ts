import * as THREE from "three";
import { settle, smooth, smoother } from "./ease";
import { rnd } from "./line";

/**
 * THE STAGE. At the turn everything old goes down as one, quay and all, like
 * a stage lift; and each new thing comes up through the new floor where it
 * will stand, the ones nearest the owner first.
 */

/** Everything new is under the floor when it is this far down. */
const DEEP = 8.4;

export class Stage {
  readonly old = new THREE.Group();
  readonly neu = new THREE.Group();
  private list: { g: THREE.Group; d: number; r: number }[] = [];

  /** Something of the new line, standing at x. */
  add(x: number, ...o: THREE.Object3D[]) {
    const g = new THREE.Group();
    g.add(...o);
    this.neu.add(g);
    this.list.push({ g, d: Math.min(1, Math.abs(x - 24.4) / 20), r: rnd(x) });
    return g;
  }

  /** `sink` 0..1: the old going down. `grow` 0..1: the new coming up. */
  update(sink: number, grow: number) {
    this.old.visible = sink < 1;
    this.old.position.y = -11 * smoother(sink);
    for (const t of this.list) {
      const g = grow >= 1 ? 1 : Math.min(1, Math.max(0, (grow * 1.9 - t.d - t.r * 0.1) / 0.8));
      t.g.visible = g > 0;
      t.g.position.y = g >= 1 ? 0 : -DEEP * (1 - settle(smooth(g), 0.22));
    }
  }
}
