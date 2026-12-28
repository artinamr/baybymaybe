import * as THREE from "three";

/**
 * WHAT THE FACTORY REFLECTS. Two rooms no one ever sees, one for each half:
 * the night's (dark, a few long warm lamps overhead, a cold window down one
 * side: enamel and brass read by their highlights) and the day's (a white
 * studio, brighter above, with long soft panels). Baked once, behind the door.
 */

type Panel = [w: number, h: number, x: number, y: number, z: number, r: number, g: number, b: number];

function room(shell: [number, number, number][], panels: Panel[]) {
  const s = new THREE.Scene();
  const g = new THREE.BoxGeometry(40, 20, 40);
  // Box faces: +x -x +y -y +z -z.
  const mats = shell.map((c) => new THREE.MeshBasicMaterial({ color: new THREE.Color(...c), side: THREE.BackSide }));
  s.add(new THREE.Mesh(g, mats));
  for (const [w, h, x, y, z, r, gg, b] of panels) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(r, gg, b), side: THREE.DoubleSide }));
    m.position.set(x, y, z);
    m.lookAt(0, 0, 0);
    s.add(m);
  }
  return s;
}

export function bakeEnvs(gl: THREE.WebGLRenderer) {
  const pm = new THREE.PMREMGenerator(gl);
  const night = room(
    [
      [0.012, 0.014, 0.022],
      [0.02, 0.026, 0.042],
      [0.03, 0.026, 0.022],
      [0.006, 0.006, 0.007],
      [0.02, 0.022, 0.03],
      [0.01, 0.01, 0.013],
    ],
    [
      // The lamps, in a row overhead.
      [2.2, 1.1, -12, 9, 2, 8, 5.4, 3.1],
      [2.2, 1.1, -5, 9.2, 3, 9, 6.0, 3.4],
      [2.2, 1.1, 2, 9.2, 3, 9, 6.0, 3.4],
      [2.2, 1.1, 9, 9, 2, 8, 5.4, 3.1],
      // A tall cold window behind the camera's left shoulder, and a sliver on the right.
      [5.5, 13, -17, 3, 7, 1.7, 1.95, 2.5],
      [1.6, 13, 17, 3, 10, 1.9, 2.0, 2.3],
      // And one behind, high: it draws the far edge of everything.
      [16, 2.4, -2, 8.4, -17, 1.9, 1.75, 1.6],
      // A long low line of light across the front: an edge on every rail and tile.
      [30, 0.5, 0, 2.6, 18, 1.5, 1.35, 1.2],
      [26, 0.35, 0, 7.4, -18, 0.8, 0.62, 0.45],
    ]
  );
  const day = room(
    [
      [0.8, 0.79, 0.77],
      [0.86, 0.86, 0.87],
      [1.25, 1.24, 1.22],
      [0.66, 0.65, 0.63],
      [0.82, 0.81, 0.8],
      [0.84, 0.83, 0.81],
    ],
    [
      [34, 5, 0, 9.6, 4, 2.6, 2.58, 2.5],
      [5, 12, -18, 3, 8, 2.1, 2.15, 2.3],
      [2, 13, 18, 3, 8, 1.8, 1.75, 1.7],
      // Dark strips: white glaze needs an edge to reflect.
      [32, 0.7, 0, 0.6, 18, 0.12, 0.12, 0.14],
      [0.8, 14, -9, 4, 18, 0.2, 0.2, 0.23],
      [0.8, 14, 11, 4, 18, 0.2, 0.2, 0.23],
      [32, 0.8, 0, 2, -18, 0.25, 0.25, 0.28],
    ]
  );
  const a = pm.fromScene(night, 0.012);
  const b = pm.fromScene(day, 0.012);
  pm.dispose();
  for (const s of [night, day])
    s.traverse((o) => {
      const m = o as THREE.Mesh;
      if (!m.isMesh) return;
      m.geometry.dispose();
      for (const x of Array.isArray(m.material) ? m.material : [m.material]) x.dispose();
    });
  return { night: a.texture, day: b.texture };
}
