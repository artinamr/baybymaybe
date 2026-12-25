"use client";

import { useFrame, useThree } from "@react-three/fiber";
import { useEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { PRIORITY, sceneState } from "@/lib/sceneState";
import { pointer, scroll } from "@/lib/stores";
import { smoothstep } from "@/lib/ease";
import { spring, springSnap, springTo, type Spring } from "@/lib/springs";

/** Low on purpose: a heavy, floating camera that glides into every framing. */
const OMEGA = 3.2;
/** 0..1 while the hall turns between the claims (lib/crystal.ts). */
const band = (S: number) => smoothstep(7.3, 7.7, S) * (1 - smoothstep(8.55, 8.95, S));
/** The hand's parallax past the hero (rad): the camera drifts a breath round the subject. */
const PAR_YAW = 0.024;
const PAR_PITCH = 0.014;
const Y_UP = new THREE.Vector3(0, 1, 0);

/**
 * Applies sceneState.cam to the camera through critically damped springs
 * (inertia on fast scroll, never overshoot).
 *
 * The principal point is applied with setViewOffset, not by aiming off-centre:
 * the pivot stays on the optical axis (no keystone on the stone) and the whole
 * image slides so the pivot lands at (ppx, ppy). A positive x offset shows the
 * part of the full image to the RIGHT, i.e. moves content LEFT — so the pivot
 * lands at x = 0.5W − offX, giving offX = (0.5 − ppx)·W (same for y, both down).
 */
export function CameraRig() {
  const { camera, size } = useThree();
  const cam = camera as THREE.PerspectiveCamera;
  const sp = useMemo(() => Array.from({ length: 10 }, () => spring(0)), []);
  const film = useMemo(() => spring(0), []);
  const started = useRef(false);
  const target = useMemo(() => new THREE.Vector3(), []);
  const last = useRef({ fov: 0, ppx: -1, ppy: -1, w: 0, h: 0 });
  const par = useMemo(() => ({ x: spring(0), y: spring(0), v: new THREE.Vector3(), r: new THREE.Vector3() }), []);

  // No film (the canvas has gone): no words wait for it.
  useEffect(
    () => () => {
      scroll.film = NaN;
    },
    []
  );

  useFrame((_, rawDt) => {
    const dt = Math.min(rawDt, 1 / 20);
    const c = sceneState.cam;
    const goal = [c.pos.x, c.pos.y, c.pos.z, c.target.x, c.target.y, c.target.z, c.fov, c.ppx, c.ppy, c.roll];
    // A hard cut (a jump from the nav) lands at once; otherwise the camera glides.
    const snap = !started.current || sceneState.frozen || c.cut || scroll.cut;
    // Ride the film's moving frame (the fall) exactly; springs smooth the rest.
    const fd = c.frameDelta;
    if (!snap && fd.lengthSq() > 0) {
      sp[0].x += fd.x;
      sp[1].x += fd.y;
      sp[2].x += fd.z;
      sp[3].x += fd.x;
      sp[4].x += fd.y;
      sp[5].x += fd.z;
    }
    started.current = true;
    // While the hall turns round the lens the camera keeps closer to the film:
    // the claims wait for it to finish.
    const omega = OMEGA + 4 * band(sceneState.S);
    const out = sp.map((s: Spring, i) => (snap ? springSnap(s, goal[i]) : springTo(s, goal[i], omega, dt)));
    // The words keep the camera's own time (lib/stores.ts scroll.film).
    scroll.film = snap ? springSnap(film, sceneState.S) : springTo(film, sceneState.S, omega, dt);

    cam.position.set(out[0], out[1], out[2]);
    target.set(out[3], out[4], out[5]);
    // PARALLAX: past the hero (liked exactly as it is) the camera answers the
    // hand — it drifts a degree round the subject toward the pointer, slowly,
    // so the glass shifts against the page and the room: depth you can feel.
    const S = sceneState.S;
    const parK = snap ? 0 : Math.min(1, Math.max(0, (S - 0.95) / 0.5));
    const want = pointer.has && parK > 0;
    // At THE LOCK (choreo.ts) a step aside takes the stone apart: the hand
    // reaches further there, and when it rests the lens comes home and the
    // stone is whole again.
    const rest = c.heal > 0 ? c.heal * Math.min(1, Math.max(0, (performance.now() - pointer.lastMove - 350) / 500)) : 0;
    const reach = parK * c.par * (1 - rest);
    const w = 1.6 + 2.2 * c.heal;
    springTo(par.x, want ? pointer.nx * reach : 0, w, dt);
    springTo(par.y, want ? pointer.ny * reach : 0, w, dt);
    if (Math.abs(par.x.x) + Math.abs(par.y.x) > 1e-4) {
      par.v.subVectors(cam.position, target);
      par.v.applyAxisAngle(Y_UP, par.x.x * PAR_YAW);
      par.r.crossVectors(par.v, Y_UP);
      if (par.r.lengthSq() > 1e-8) par.v.applyAxisAngle(par.r.normalize(), par.y.x * PAR_PITCH);
      cam.position.copy(target).add(par.v);
    }
    // The landing's jolt: a few frames of decaying shake, scaled to the framing.
    if (c.shake > 0.002) {
      const t = performance.now() / 1000;
      const amp = c.shake * 0.012 * cam.position.distanceTo(target);
      cam.position.x += amp * Math.sin(t * 71.3);
      cam.position.y += amp * Math.sin(t * 57.1 + 1.3);
      cam.position.z += amp * Math.sin(t * 63.7 + 2.1);
    }
    cam.up.set(0, 1, 0);
    cam.lookAt(target);
    // The bank: the camera leans into its turns (a drone, not a dolly).
    if (Math.abs(out[9]) > 1e-5) cam.rotateZ(out[9]);

    const fov = out[6];
    const ppx = out[7];
    const ppy = out[8];
    // Near/far follow the framing: close inside the colossus, the flat's horizon far off.
    const near = THREE.MathUtils.clamp(cam.position.distanceTo(target) * 0.012, 0.05, 1.2);
    const L = last.current;
    if (Math.abs(near - cam.near) > 0.02 * near) {
      cam.near = near;
      cam.far = 700;
      L.fov = -1;
    }
    if (Math.abs(fov - L.fov) > 1e-4 || Math.abs(ppx - L.ppx) > 1e-5 || Math.abs(ppy - L.ppy) > 1e-5 || L.w !== size.width || L.h !== size.height) {
      L.fov = fov;
      L.ppx = ppx;
      L.ppy = ppy;
      L.w = size.width;
      L.h = size.height;
      cam.fov = fov;
      cam.aspect = size.width / size.height;
      cam.setViewOffset(size.width, size.height, (0.5 - ppx) * size.width, (0.5 - ppy) * size.height, size.width, size.height);
      cam.updateProjectionMatrix();
    }
  }, PRIORITY.camera);

  return null;
}
