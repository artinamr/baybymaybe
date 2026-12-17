"use client";

import { useFrame, useThree } from "@react-three/fiber";
import { useEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { createInteriorBlit, createInteriorGeometry, createInteriorMaterial } from "@/shaders/interior";
import { obsidianUniforms } from "@/shaders/obsidian";
import { PRIORITY, sceneState } from "@/lib/sceneState";
import { plan } from "@/lib/choreo";
import { STONE } from "@/lib/geo/types";
import { dev, perfFlags } from "@/lib/dev";
import { pointer, ready } from "@/lib/stores";
import { compileFor } from "./compile";
import { makeGpuTimer } from "./gpuTimer";

/** Stone units outside the glass at which the inside starts to show, and is all there is. */
const OUT_0 = 0.075;
const OUT_1 = 0.02;
/** The lens never sits nearer a wall than this (stone units): a mirror at the lens is a black frame. */
const MARGIN = 0.012;
/**
 * The inside is drawn at this share of the canvas's size and scaled up: every
 * pixel of it walks the hull three times, and at full size that was 17 ms a
 * frame on an integrated GPU. The walls are a soft, deep background by
 * design; the heart (the real core) and the words are drawn over it at full
 * size, so what is sharp stays sharp.
 */
const SCALE = 0.56;

/**
 * INSIDE THE STONE. When the lens passes through the colossus's glass the film
 * is drawn by one full-screen pass (shaders/interior.ts) instead of the shards:
 * the same hull, the same place and size, seen from within. Whether the lens
 * is inside is GEOMETRY, not film time: the camera's own (sprung, hand-led)
 * position against the stone's planes, so the way in and the way out need no
 * timing and cannot drift.
 */
export function Interior() {
  const { gl, camera, scene } = useThree();
  const geo = useMemo(() => createInteriorGeometry(), []);
  const mat = useMemo(() => createInteriorMaterial(obsidianUniforms.uHull.value), []);
  // Its own small target, scene and camera (the pass needs neither matrices nor depth).
  const off = useMemo(() => {
    const rt = new THREE.WebGLRenderTarget(8, 8, {
      depthBuffer: false,
      type: THREE.HalfFloatType,
      minFilter: THREE.LinearFilter,
      magFilter: THREE.LinearFilter,
      generateMipmaps: false,
    });
    const sc = new THREE.Scene();
    const quad = new THREE.Mesh(geo, mat);
    quad.frustumCulled = false;
    sc.add(quad);
    return { rt, sc, quad, cam: new THREE.Camera() };
  }, [geo, mat]);
  const blit = useMemo(() => createInteriorBlit(off.rt.texture), [off]);
  const mesh = useRef<THREE.Mesh>(null);
  const state = useRef({ started: false, ok: false, warm: 0, last: 0, hand: 0 });
  const tmp = useMemo(() => ({ p: new THREE.Vector3(), d: new THREE.Vector3(), c: new THREE.Vector3(0, STONE.centerY, 0), buf: new THREE.Vector2() }), []);
  const gpuT = useMemo(() => (perfFlags.on ? makeGpuTimer(gl.getContext() as WebGL2RenderingContext, perfFlags) : null), [gl]);

  useEffect(
    () => () => {
      off.rt.dispose();
      geo.dispose();
      mat.dispose();
      blit.dispose();
    },
    [off, geo, mat, blit]
  );

  const drawSmall = () => {
    const prev = gl.getRenderTarget();
    const auto = gl.autoClear;
    gl.autoClear = false;
    gl.setRenderTarget(off.rt);
    gpuT?.begin("inside");
    gl.render(off.sc, off.cam);
    gpuT?.end();
    gl.setRenderTarget(prev);
    gl.autoClear = auto;
  };

  useFrame(() => {
    const m = mesh.current;
    const st = state.current;
    const u = sceneState.u;
    if (!m) return;
    gpuT?.poll();
    // The target follows the canvas (allocated before it is ever drawn into).
    gl.getDrawingBufferSize(tmp.buf);
    const w = Math.max(8, Math.round(tmp.buf.x * SCALE));
    const h = Math.max(8, Math.round(tmp.buf.y * SCALE));
    if (off.rt.width !== w || off.rt.height !== h) {
      off.rt.setSize(w, h);
      gl.initRenderTarget(off.rt);
    }
    // Its programs are made once the film's own are done (never in their way),
    // off the main thread; until they are ready there is no inside to show.
    if (!st.started && (ready.lens || dev.freeze)) {
      st.started = true;
      m.visible = true;
      Promise.all([compileFor(gl, off.quad, off.cam, off.sc, off.rt), compileFor(gl, m, camera, scene)]).then(() => {
        st.ok = true;
        st.warm = 3;
      });
      m.visible = false;
    }

    // Is the lens inside the colossus? Only once it stands whole.
    let inside = 0;
    const K = plan.K;
    const sealed = plan.a === "F7" && plan.b === "F7";
    const U = mat.uniforms;
    if (sealed && st.ok) {
      const cy = Math.cos(sceneState.stone.yaw);
      const sy = Math.sin(sceneState.stone.yaw);
      // World → stone: undo the stone's place, turn and size.
      const p = tmp.p.copy(camera.position).sub(plan.home).divideScalar(K);
      const px = cy * p.x - sy * p.z;
      const pz = sy * p.x + cy * p.z;
      p.x = px;
      p.z = pz;
      const hull = U.uHull.value;
      let sd = -Infinity;
      for (let i = 0; i < hull.length; i++) sd = Math.max(sd, hull[i].x * p.x + hull[i].y * p.y + hull[i].z * p.z - hull[i].w);
      const t = THREE.MathUtils.clamp((OUT_0 - sd) / (OUT_0 - OUT_1), 0, 1);
      inside = t * t * (3 - 2 * t);
      if (inside > 0.002) {
        // Keep the eye off the glass itself: drawn in toward the heart until clear.
        const c = tmp.c;
        let k = 1;
        const d = tmp.d.copy(p).sub(c);
        for (let i = 0; i < hull.length; i++) {
          const hp = hull[i];
          const nd = hp.x * d.x + hp.y * d.y + hp.z * d.z;
          if (nd > 1e-6) k = Math.min(k, (hp.w - MARGIN - (hp.x * c.x + hp.y * c.y + hp.z * c.z)) / nd);
        }
        p.copy(c).addScaledVector(d, Math.max(0.05, k));
        U.uCamS.value.copy(p);
        // Stone ← world for directions (a turn about Y by −yaw), column-major.
        U.uToStone.value.set(cy, 0, -sy, 0, 1, 0, sy, 0, cy);
        U.uInvProj.value.copy(camera.projectionMatrixInverse);
        U.uCamWorld.value.copy(camera.matrixWorld);
        // (A wide screen keeps the light off the left column, a phone off the lower part.)
        U.uLook.value.w = tmp.buf.y > tmp.buf.x * 1.05 ? 1 : 0;
        U.uPix.value = (2 * Math.tan(((camera as THREE.PerspectiveCamera).fov * Math.PI) / 360)) / h;
        const now = sceneState.time;
        const dt = Math.min(0.1, Math.max(0, now - st.last));
        st.last = now;
        // The heart in the mirrors is the real core's image: the same place, turn and size.
        const hc = tmp.d.copy(u.corePos).sub(plan.home).divideScalar(K);
        U.uHeartC.value.set(cy * hc.x - sy * hc.z, hc.y, sy * hc.x + cy * hc.z);
        U.uHeartSpin.value = u.coreSpin;
        U.uHeartS.value = Math.max(0.01, u.coreScale / K);
        U.uTime.value = now;
        U.uEnergy.value = u.insideEnergy;
        U.uSeam.value = u.insideSeam;
        st.hand += ((pointer.has ? 1 : 0) - st.hand) * (1 - Math.exp(-dt * 3));
        U.uPointer.value.set(pointer.nx, pointer.ny, st.hand);
        // The lens pass is shut in here (this is drawn straight to the page).
        sceneState.cam.aperture = 0;
        // Drawn small, here; the film's own pass lays it over the frame.
        drawSmall();
      } else inside = 0;
    }
    // The heart mirrors the white studio outside far less in here: black glass, its own light.
    scene.environmentIntensity = 1 - 0.62 * inside;
    u.inside = inside;
    blit.uniforms.uAlpha.value = inside;
    m.visible = inside > 0;
    // A program's FIRST draw can still stall, however ready it says it is
    // (the driver finishes its own copy then: 100 ms here, measured). Spend
    // that once, unseen, as soon as the programs are in (the small pass into
    // its target, and the lay-over at zero strength, which changes nothing on
    // the page), not on the frame the lens goes through the glass.
    if (st.warm > 0 && inside === 0) {
      st.warm--;
      drawSmall();
      m.visible = true;
    }
  }, PRIORITY.scene);

  return <mesh ref={mesh} geometry={geo} material={blit} frustumCulled={false} renderOrder={50} visible={false} />;
}
