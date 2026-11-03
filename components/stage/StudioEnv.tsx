"use client";

import { useFrame, useThree } from "@react-three/fiber";
import { useEffect, useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { ready } from "@/lib/stores";
import { PRIORITY } from "@/lib/sceneState";

/** A panel of light: position, scale (w, h), intensity, colour (white if none). */
type Former = [x: number, y: number, z: number, w: number, h: number, intensity: number, color?: string];

/**
 * The room the obsidian reflects — not the room the page shows (SPEC §4.5).
 *
 * Polished black glass on white paper is lit like a product shot: a dark
 * studio, a few NARROW bright strips for the crisp ridge lines, and — the part
 * the first pass lacked — BROAD, dim softboxes all round, so every facet at
 * every angle catches some gradient instead of returning the dark room as a
 * flat black cut-out. With the facets' slight undulation (shaders/obsidian.ts)
 * the softboxes become long flowing sheens across each face.
 */
const FORMERS: Former[] = [
  // Narrow strips — the edge lines.
  [-3.2, 1.2, 3.4, 0.16, 9, 9],
  [3.6, 0.6, -2.6, 0.12, 8, 7],
  [0, 5.5, 1, 7, 0.14, 4],
  [0, -0.4, 6, 14, 0.08, 2.5],
  [2.2, 3.5, 4.5, 0.1, 5, 3],
  // Broad softboxes — every facet catches a gradient from somewhere.
  [0, 8, 0, 7, 7, 1.5, "#EFEEE9"],
  // The crown's facets tilt ~27° up, so they see the sky BEHIND the camera —
  // without this panel they return nothing and read pure black. Graded bands,
  // not one panel: a single wide panel is caught whole by a facet and reads as
  // grey plastic; bands of falling intensity with one crisp line read as a
  // studio gradient on polished glass.
  [0, 7.6, 5, 11, 1.4, 1.0, "#EFEEE9"],
  [0, 6.2, 6.1, 11, 1.1, 0.45, "#EFEEE9"],
  [0, 5.2, 6.7, 11, 0.9, 0.18, "#EFEEE9"],
  [0, 4.5, 7, 11, 0.1, 3],
  [-6, 5.5, -2, 5, 3, 0.7, "#ECEAE5"],
  [-7, 1.5, 1, 4, 9, 0.55, "#ECEAE5"],
  [7, 0.5, 3, 4, 9, 0.4, "#E9E7F2"],
  [0, 2, -9, 12, 6, 0.3, "#ECEAE5"],
  // The paper floor, graded: a dim wide bounce and a brighter pool near the
  // stone, so the pavilion's facets get a sheen that falls off, not a flat grey.
  [0, -6, 0, 18, 18, 0.45, "#F6F5F2"],
  [0, -4, 3, 5, 3, 0.8, "#F6F5F2"],
  // A trace of brand colour on the far edges.
  [-4, -1.5, -3.5, 0.2, 5, 2.2, "#5B3DF0"],
  [5, -2, -4, 3, 3, 1.2, "#3B2A9E"],
];

/**
 * The room as drei's <Environment> (children, frames = 1, resolution 512)
 * and <Lightformer form="rect"> built it, object for object and in the same
 * order, so the cube it draws is the same to the bit: a scene with the
 * background colour, one double-sided unlit plane per light (its colour ×
 * its intensity, turned to face the origin) and a cube camera into a
 * half-float cube target. (drei's <Environment> brought its loaders, presets
 * and ground projection into the stage chunk, 25 KB gzipped, none of which
 * ever ran here.)
 */
function studioRoom() {
  const room = new THREE.Scene();
  room.background = new THREE.Color("#0B0B0F");
  const fbo = new THREE.WebGLCubeRenderTarget(512);
  fbo.texture.type = THREE.HalfFloatType;
  for (const [x, y, z, w, h, intensity, color] of FORMERS) {
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ toneMapped: false, side: THREE.DoubleSide }));
    mesh.scale.set(w, h, 1);
    mesh.position.set(x, y, z);
    room.add(mesh);
    mesh.material.color.set(color ?? "white");
    mesh.material.color.multiplyScalar(intensity);
    mesh.quaternion.identity();
    mesh.lookAt(0, 0, 0);
  }
  const camera = new THREE.CubeCamera(0.1, 1000, fbo);
  room.add(camera);
  return { room, fbo, camera };
}

/** Baked once into a cube map (zero per-frame cost); PlaceEnv converts it for the glass. */
export function StudioEnv() {
  const gl = useThree((s) => s.gl);
  const scene = useThree((s) => s.scene);
  const studio = useMemo(studioRoom, []);
  // Let go of on unmount as R3F let go of drei's: the cube target, and the
  // room's planes with their materials.
  useEffect(
    () => () => {
      studio.fbo.dispose();
      studio.room.traverse((o) => {
        if (o instanceof THREE.Mesh) {
          o.geometry.dispose();
          (o.material as THREE.Material).dispose();
        }
      });
    },
    [studio],
  );
  // Drawn as drei drew it: at mount, in the commit, with autoClear on.
  useLayoutEffect(() => {
    const autoClear = gl.autoClear;
    gl.autoClear = true;
    studio.camera.update(gl, studio.room);
    gl.autoClear = autoClear;
    const was = scene.environment;
    scene.environment = studio.fbo.texture;
    return () => {
      scene.environment = was;
    };
  }, [gl, scene, studio]);

  const frames = useRef(0);
  useFrame(() => {
    if (frames.current < 3 && ++frames.current === 2) ready.cube = true;
  }, PRIORITY.scene);

  return null;
}
