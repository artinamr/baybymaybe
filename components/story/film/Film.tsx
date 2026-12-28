"use client";

import { Canvas, useFrame, useStore, useThree } from "@react-three/fiber";
import { useEffect, useRef } from "react";
import * as THREE from "three";
import { World } from "./world";
import { loadModels } from "./pack";
import { makeGpuTimer } from "@/components/stage/gpuTimer";
import { Clock } from "./clock";
import { Dom } from "./dom";
import { Score } from "./audio";
import { FILM_LEN, RESTS } from "../timeline";
import { audio, cmd, events, film, type Quality } from "../store";

type Rig = { world: World; clock: Clock; dom: Dom; score: Score };

const q = typeof window === "undefined" ? new URLSearchParams() : new URLSearchParams(window.location.search);
const DEV_AT = q.get("at");
const FREEZE = q.get("freeze") === "1";
const HUD = q.get("hud") !== "0";
const PERF = q.get("perf") === "1";
const CAM = q.get("cam")?.split(",").map(Number) ?? null;

function detect(): { phone: boolean; quality: Quality } {
  if (typeof window === "undefined") return { phone: false, quality: 1 };
  const coarse = matchMedia("(pointer: coarse)").matches;
  const small = Math.min(window.innerWidth, window.innerHeight) < 600;
  const phone = coarse && small;
  const forced = q.get("q");
  if (forced === "low") return { phone: true, quality: 0 };
  if (forced === "high") return { phone, quality: 2 };
  if (forced === "0" || forced === "1" || forced === "2") return { phone: phone || forced === "0", quality: Number(forced) as Quality };
  return { phone, quality: phone ? 0 : 1 };
}

const DETECT = detect();

/** The frame loop: one place where the clock, the world, the words and the sound move together. */
function Director() {
  const gl = useThree((s) => s.gl);
  const size = useThree((s) => s.size);
  const dpr = useThree((s) => s.viewport.dpr);
  const store = useStore();
  const fit = useRef<Fit | null>(null);
  const rig = useRef<Rig | null>(null);
  const pointer = useRef({ x: 0, y: 0, cx: 0, cy: 0, has: false, moved: 0 });
  const frames = useRef(0);

  // Build, compile and warm the film behind the door.
  useEffect(() => {
    let alive = true;
    film.quality = DETECT.quality;
    film.progress = Math.max(film.progress, 0.18);
    gl.setClearColor(0x050507, 1);
    gl.outputColorSpace = THREE.SRGBColorSpace;
    gl.toneMapping = THREE.NoToneMapping;
    const run = async () => {
      // Let the door paint before the heavy part.
      await Promise.all([loadModels(), new Promise((r) => setTimeout(r, 30))]);
      if (!alive) return;
      const world = new World(gl, { ...DETECT, reduced: film.reduced });
      film.progress = 0.42;
      world.setSize(size.width, size.height, dpr);
      if (PERF) {
        const w = window as unknown as { __perf?: { gpu?: Record<string, { sum: number; n: number }> } };
        world.post.timer = makeGpuTimer(gl.getContext() as WebGL2RenderingContext, (w.__perf ??= {}));
      }
      if (CAM && CAM.length >= 7) world.camOverride = { eye: new THREE.Vector3(CAM[0], CAM[1], CAM[2]), at: new THREE.Vector3(CAM[3], CAM[4], CAM[5]), fov: CAM[6] };
      world.update({ dt: 0, time: 0, P: 0, pointer: { x: 0, y: 0, has: false } });
      film.progress = 0.5;
      try {
        const was: [THREE.Object3D, boolean][] = [];
        world.scene.traverse((o) => {
          was.push([o, o.visible]);
          o.visible = true;
        });
        await gl.compileAsync(world.scene, world.camera);
        for (const [o, v] of was) o.visible = v;
      } catch {
        /* compileAsync is an optimisation; drawing compiles anything left */
      }
      if (!alive) return;
      film.progress = 0.82;
      // Draw a few frames from the film's far ends, so every program is ready.
      for (const P of [0, 2.3, 3.5, 6.0, 8.34, 12.56, 14.4, 15.8, 16.2, 16.7, 17.7, 20.5, 21.4, 22.6, 25.4, 26.9]) {
        world.update({ dt: 0, time: 0, P, pointer: { x: 0, y: 0, has: false } });
        world.render(0);
      }
      // (The window may have changed size while all this went on.)
      const now = store.getState();
      world.setSize(now.size.width, now.size.height, now.viewport.dpr);
      fit.current = new Fit(gl, world);
      const k = Number(q.get("scale"));
      if (k > 0) world.post.setScale(k);
      else if (!FREEZE && !PERF) fit.current.measure();
      world.update({ dt: 0, time: 0, P: 0, pointer: { x: 0, y: 0, has: false } });
      const clock = new Clock();
      const dom = new Dom();
      const score = new Score();
      rig.current = { world, clock, dom, score };
      clock.onTap = () => cmd.drop();
      cmd.play = () => clock.play();
      cmd.pause = () => clock.pause();
      cmd.toggle = () => clock.toggle();
      cmd.next = () => clock.step(1);
      cmd.prev = () => clock.step(-1);
      cmd.goto = (P) => clock.goto(P);
      cmd.sound = (on) => {
        if (on && audio.ctx) score.attach(audio.ctx);
        score.setOn(on);
      };
      cmd.drop = () => {
        const P = clock.Ps;
        const st = P < 5.0 ? "website" : P < 7.8 ? "inbox" : P < 10.6 ? "admin" : P < 15.0 ? "followup" : P > 18.0 ? "new" : null;
        if (!st) return;
        if (world.sim.drop(st)) score.drop();
      };
      if (film.sound && audio.ctx) cmd.sound(true);
      film.progress = 1;
      film.ready = true;
      events.emit("ready");
      // Look-dev: land anywhere in the film without reloading (the stills script uses it).
      (window as unknown as { __story?: object }).__story = {
        jump: (P: number) => clock.jump(P),
        frames: () => frames.current,
        state: () => ({ P: film.P, Ps: film.Ps, playing: film.playing, sound: film.sound, rests: RESTS, lost: world.sim.lost, kept: world.sim.kept, yours: world.sim.yoursIn, hover: world.hover, dpr: gl.getPixelRatio(), scale: world.post.scale }),
        // Cost of a frame at P: the update (CPU) and the draw, and what the draw holds.
        bench: (P: number, n = 20) => {
          const f = { dt: 1 / 60, time: 10, P, pointer: { x: 0, y: 0, has: false } };
          let t = performance.now();
          for (let i = 0; i < n; i++) world.update({ ...f, time: 10 + i / 60 });
          const upd = (performance.now() - t) / n;
          gl.info.autoReset = false;
          gl.info.reset();
          world.render(10);
          const info = { calls: gl.info.render.calls, triangles: gl.info.render.triangles, points: gl.info.render.points, lines: gl.info.render.lines };
          gl.info.autoReset = true;
          const ctx = gl.getContext();
          t = performance.now();
          for (let i = 0; i < 3; i++) world.render(10);
          ctx.finish();
          const draw = (performance.now() - t) / 3;
          return { P, updateMs: +upd.toFixed(2), drawMsSwiftShader: +draw.toFixed(1), ...info, programs: gl.info.programs?.length ?? 0, size: [gl.domElement.width, gl.domElement.height] };
        },
        world,
        Score,
      };
    };
    run().catch(() => {
      film.failed = true;
      events.emit("failed");
    });
    const onStart = () => {
      const r = rig.current;
      if (!r || r.clock.lenis) return;
      r.clock.start(gl.domElement);
      if (DEV_AT !== null) {
        const P = Number(DEV_AT) || 0;
        requestAnimationFrame(() => r.clock.jump(P));
      } else {
        window.scrollTo(0, 0);
        // The wall writes the film's name; the first words come in under it.
        requestAnimationFrame(() => r.clock.goto(0.32));
      }
      if (!HUD) document.documentElement.setAttribute("data-st-clean", "");
      if (film.sound && audio.ctx) cmd.sound(true);
    };
    const offStart = events.on("start", onStart);
    const offRead = events.on("reading", () => {
      rig.current?.clock.stop();
    });
    // If the door was already passed (look-dev), start as soon as we're ready.
    const offReady = events.on("ready", () => {
      if (film.started) onStart();
    });
    const move = (e: PointerEvent) => {
      const p = pointer.current;
      p.cx = e.clientX;
      p.cy = e.clientY;
      p.x = (e.clientX / window.innerWidth) * 2 - 1;
      p.y = -((e.clientY / window.innerHeight) * 2 - 1);
      p.has = e.pointerType === "mouse" || e.pointerType === "pen";
      p.moved = performance.now();
    };
    const leave = () => (pointer.current.has = false);
    window.addEventListener("pointermove", move, { passive: true });
    document.addEventListener("pointerleave", leave);
    return () => {
      alive = false;
      offStart();
      offRead();
      offReady();
      window.removeEventListener("pointermove", move);
      document.removeEventListener("pointerleave", leave);
      rig.current?.clock.stop();
      rig.current?.score.dispose();
      rig.current = null;
      // (Nothing keeps the hall in memory once the page is left.)
      delete (window as unknown as { __story?: object }).__story;
    };
    // Built once for this canvas.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [gl]);

  // The window has a new size: the canvas has just been given it, and is empty.
  // Draw it again at once, before the browser can show that.
  useEffect(
    () =>
      store.subscribe((s, was) => {
        if (s.size === was.size && s.viewport.dpr === was.viewport.dpr) return;
        const r = rig.current;
        if (!r) return;
        r.world.setSize(s.size.width, s.size.height, s.viewport.dpr);
        r.world.render(s.clock.elapsedTime);
      }),
    [store]
  );

  useFrame((state, delta) => {
    const r = rig.current;
    if (!r) return;
    if (!film.started) {
      const st = document.documentElement.dataset.st;
      if (st === "door" || st === "wait") {
        behindDoor(r.world, pointer.current, state.clock.elapsedTime, delta, film.reduced);
      }
      return;
    }
    const dt = FREEZE ? 0 : Math.min(0.05, delta);
    const time = FREEZE ? 8 : state.clock.elapsedTime;
    // (Reduced motion: the grain holds still; the fades use real time.)
    r.clock.update(dt, performance.now());
    const P = r.clock.Ps;
    const p = pointer.current;
    // Past the film (the offer, the words, the footer cover it), nothing is drawn.
    if (P > FILM_LEN - 0.04) {
      r.dom.update(P, r.world, p);
      r.score.update(P, r.world, dt);
      return;
    }
    r.world.update({ dt, time, P, pointer: p });
    r.world.render(time);
    frames.current++;
    if (!FREEZE && !PERF) fit.current?.watch(state.clock.elapsedTime);
    if (r.dom.update(P, r.world, p)) r.score.land();
    r.score.update(P, r.world, dt);
  }, 1);

  return null;
}

/**
 * HOW SHARP THE PICTURE IS DRAWN, fitted to the machine once, behind the door:
 * three of the film's heavy moments are drawn there at two sizes with the
 * clock on them, and what a frame costs at any size follows. The sharpest the
 * machine can hold is kept for the whole film. (Not by watching the gaps
 * between frames: a browser saving the battery, or a busy moment behind the
 * door, looks just like a slow card.)
 *
 * It is the scene's own size that changes, never the canvas's: a canvas given
 * a new size goes black for a frame.
 */
class Fit {
  /** Down to this, and no further: past it the edges can no longer be put back. */
  static readonly LEAST = 0.6;
  /** And no more pixels than this (a very fine screen shows no difference). */
  static readonly MOST = 4.3e6;
  scale = 1;
  private px = new Uint8Array(4);
  private slow = 0;
  private gaps: number[] = [];
  private last = 0;

  constructor(private gl: THREE.WebGLRenderer, private world: World) {}

  /** Wait until the card has drawn everything it was asked for. */
  private done() {
    const c = this.gl.getContext();
    c.readPixels(0, 0, 1, 1, c.RGBA, c.UNSIGNED_BYTE, this.px);
  }
  private cost(P: number, k: number, n: number) {
    this.world.post.setScale(k);
    const at = { dt: 0, time: 0, P, pointer: { x: 0, y: 0, has: false } };
    this.world.update(at);
    this.world.render(0);
    this.done();
    const t = performance.now();
    for (let i = 0; i < n; i++) {
      this.world.update(at);
      this.world.render(0);
    }
    this.done();
    return (performance.now() - t) / n;
  }

  measure() {
    const W = this.world;
    const { width, height } = this.gl.domElement;
    let least = Math.min(1, Math.sqrt(Fit.MOST / Math.max(1, width * height)));
    // (The storm is brief, and may take the whole of its frame; the rest leaves room.)
    for (const [P, budget] of [
      [6.0, 11.5],
      [8.34, 11.5],
      [16.2, 14.5],
      [21.0, 11.5],
    ] as const) {
      const half = this.cost(P, 0.5, 2);
      // (No card at all: nothing to be gained by looking further.)
      if (half > 60) {
        least = Fit.LEAST;
        break;
      }
      const one = this.cost(P, 1, 3);
      const px = Math.max(0.01, (one - half) / 0.75);
      const fixed = Math.max(0, one - px);
      least = Math.min(least, Math.sqrt(Math.max(0.05, (budget - fixed) / px)));
    }
    this.set(least);
    // Too slow even so: the beams in the air go (they need the whole scene drawn once more).
    if (least < Fit.LEAST * 0.92) W.post.depthOn = false;
    W.update({ dt: 0, time: 0, P: 0, pointer: { x: 0, y: 0, has: false } });
    W.render(0);
  }
  private set(k: number) {
    // (Close to all of it is all of it: the step up to the screen has a cost of its own.)
    this.scale = k > 0.94 ? 1 : Math.max(Fit.LEAST, Math.floor(k * 25) / 25);
    this.world.post.setScale(this.scale);
  }

  /** In the film: only a machine that has clearly slowed (hot, or busy) gives way, and only downward. */
  watch(time: number) {
    const t = performance.now();
    if (this.last) this.gaps.push(t - this.last);
    this.last = t;
    if (this.gaps.length < 90) return;
    const median = this.gaps.sort((a, b) => a - b)[45];
    this.gaps.length = 0;
    this.slow = median > 24 ? this.slow + 1 : 0;
    if (this.slow < 2 || this.scale <= Fit.LEAST) return;
    this.slow = 0;
    // Is it the picture, or the browser keeping its own pace?
    this.done();
    const s = performance.now();
    this.world.render(time);
    this.done();
    if (performance.now() - s > 15) this.set(this.scale * 0.84);
  }
}

/** While the door is up the hall stands behind it, idling: its lamps, the wall's slow swell, the plates under your pointer. */
function behindDoor(world: World, pointer: { x: number; y: number; has: boolean }, time: number, delta: number, reduced: boolean) {
  if (reduced && world.idle) return;
  world.idle = true;
  world.update({ dt: Math.min(0.05, delta), time, P: 0, pointer });
  world.render(time);
}

const SHADOWS = { type: THREE.PCFShadowMap };

/** THE FILM: its own canvas. Loaded on /story/ only, behind the door. */
export default function Film() {
  // The screen's own pixels (up to some six million of them), and that is that: the canvas
  // keeps them. How much of them the scene is drawn at is the Fit's to say.
  const start = typeof window === "undefined" ? 1 : Math.min(window.devicePixelRatio || 1, DETECT.phone ? 1.75 : 2.5, Math.sqrt(6.4e6 / Math.max(1, window.innerWidth * window.innerHeight)));
  return (
    <Canvas
      gl={{ antialias: false, alpha: false, depth: true, stencil: false, powerPreference: "high-performance" }}
      dpr={start}
      flat
      // (Left out, the canvas switches the shadow map off again after the world has switched it on.)
      shadows={SHADOWS}
      frameloop="always"
      style={{ position: "absolute", inset: 0 }}
      onCreated={({ gl }) => {
        gl.setClearColor(0x050507, 1);
      }}
    >
      <Director />
    </Canvas>
  );
}
