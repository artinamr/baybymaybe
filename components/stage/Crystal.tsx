"use client";

import { useThree } from "@react-three/fiber";
import { useEffect } from "react";
import * as THREE from "three";
import { CrystalPass } from "./crystalPass";
import { crystalRow, WORD_BEYOND, WORD_S } from "@/lib/crystal";
import { COL_K } from "@/lib/formations";
import { drawName, setWord, words } from "@/lib/wordPlane";
import { onYours, yours } from "@/lib/yours";
import { layout } from "@/lib/layout";
import { ready, scroll } from "@/lib/stores";
import { dev } from "@/lib/dev";
import { DEG } from "@/lib/ease";

/** The one pass (the Lens draws it). */
export const crystalPass: { current: CrystalPass | null } = { current: null };

/** Stand the word's plane where the hold's own camera sees the page's word. */
function placeWord(W: number, H: number) {
  const el = document.querySelector<HTMLElement>("[data-glass-word]");
  if (!el) return;
  const r = crystalRow(WORD_S, layout.current, new Array<number>(10).fill(0));
  const [az, el_, fov] = [r[3] * DEG, r[4] * DEG, r[6] * DEG];
  const tan = Math.tan(fov / 2);
  const dist = Math.exp(r[5]) / (2 * tan);
  const pivot = new THREE.Vector3(r[0], r[1], r[2]);
  const eye = new THREE.Vector3(Math.sin(az) * Math.cos(el_), Math.sin(el_), Math.cos(az) * Math.cos(el_)).multiplyScalar(dist).add(pivot);
  const cam = new THREE.PerspectiveCamera();
  cam.position.copy(eye);
  cam.lookAt(pivot);
  cam.updateMatrixWorld();
  const word = words.ai;
  word.ref.copy(cam.matrixWorld);
  word.tan = tan;
  word.depth = dist + WORD_BEYOND * COL_K;
  word.shift.set((r[7] - 0.5) * 2, (0.5 - r[8]) * 2);
  setWord(word, el, el.dataset.glassWord ?? "", W, H);
}

/**
 * The clear stone's programs and its word, made ready while the page is still
 * under its loader or at rest in the hero: nothing of it is compiled, drawn or
 * uploaded for the first time in the middle of the film.
 */
export function Crystal() {
  const { gl, size } = useThree();

  useEffect(() => {
    let dead = false;
    const pass = new CrystalPass(gl);
    const start = () => {
      if (dead) return;
      // The hero's own glass and the lens go first: this scene is five screens
      // away. Someone who jumps straight to it can't wait for that.
      const wanted = dev.freeze || (ready.compiled && scroll.S > 1.5);
      if (!wanted && !(ready.lens && ready.full)) {
        setTimeout(start, 80);
        return;
      }
      pass.compile().then(() => {
        if (dead) return;
        crystalPass.current = pass;
        performance.mark("nd:crystal");
        document.documentElement.dataset.crystal = "1";
      });
    };
    start();
    return () => {
      dead = true;
      crystalPass.current = null;
      pass.dispose();
    };
  }, [gl]);

  useEffect(() => {
    let dead = false;
    // (Set again only when the line has a new size: a letter typed redraws nothing.)
    let drawn = "";
    document.fonts?.ready.then(() => {
      if (dead) return;
      placeWord(size.width, size.height);
      if (words.ai.tex) gl.initTexture(words.ai.tex);
      name();
    });
    const name = () => {
      const el = document.querySelector<HTMLElement>("[data-yours]");
      if (!el || !yours.size) return;
      const id = `${yours.size}|${yours.width}`;
      if (id === drawn) return;
      drawn = id;
      yours.box = drawName(el, el.textContent ?? "", Math.max(yours.width, 8), yours.size);
      if (words.yours.tex) gl.initTexture(words.yours.tex);
    };
    const off = onYours(name);
    return () => {
      dead = true;
      off();
    };
  }, [gl, size.width, size.height]);

  return null;
}
