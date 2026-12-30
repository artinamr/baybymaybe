"use client";

import { Canvas, useFrame, useThree } from "@react-three/fiber";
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
  const setDpr = useThree((s) => s.setDpr);
  const pace = useRef(new Pace());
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
        state: () => ({ P: film.P, Ps: film.Ps, playing: film.playing, sound: film.sound, rests: RESTS, lost: world.sim.lost, kept: world.sim.kept, yours: world.sim.yoursIn, hover: world.hover, dpr: gl.getPixelRatio() }),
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

  /** The canvas holds the film's last paper. */
  const paper = useRef(false);
  useEffect(() => {
    rig.current?.world.setSize(size.width, size.height, dpr);
    paper.current = false;
  }, [size.width, size.height, dpr]);

  useFrame((state, delta) => {
    const r = rig.current;
    if (!r) return;
    if (!film.started) {
      const st = document.documentElement.dataset.st;
      if (st === "door" || st === "wait") {
        behindDoor(r.world, pointer.current, state.clock.elapsedTime, delta, film.reduced);
        // (The sharpness this machine can hold is found here, before the film starts.)
        if (!FREEZE && !PERF && !film.reduced) pace.current.watch(30, gl.getPixelRatio(), setDpr);
      }
      return;
    }
    const dt = FREEZE ? 0 : Math.min(0.05, delta);
    const time = FREEZE ? 8 : state.clock.elapsedTime;
    // (Reduced motion: the grain holds still; the fades use real time.)
    r.clock.update(dt, performance.now());
    const P = r.clock.Ps;
    const p = pointer.current;
    // Past the film (the offer, the words, the footer cover it), nothing is drawn
    // but its paper, once: it shows behind the footer's corners.
    const past = P > FILM_LEN - 0.04;
    if (past && paper.current) {
      r.dom.update(P, r.world, p);
      r.score.update(P, r.world, dt);
      return;
    }
    paper.current = past;
    r.world.update({ dt, time, P: Math.min(P, FILM_LEN - 0.04), pointer: p });
    r.world.render(time);
    frames.current++;
    if (!FREEZE && !PERF) pace.current.watch(60, gl.getPixelRatio(), setDpr);
    if (r.dom.update(P, r.world, p)) r.score.land();
    r.score.update(P, r.world, dt);
  }, 1);

  return null;
}

/**
 * How sharp the picture is drawn, fitted to the machine. The gaps between
 * frames are watched a window at a time. Slow (a median past 19 ms): the scale
 * comes down, by more the slower it is, to 0.7 at the least. Steady for a
 * while: it tries a little more, and if that is too much it goes back and
 * stays there. And where a softer picture is no quicker (a browser saving the
 * battery draws 30 a second whatever it is given), the sharpness comes back.
 */
class Pace {
  private scale = 0;
  private ceiling = 0;
  private gaps: number[] = [];
  private last = 0;
  private good = 0;
  /** Windows to let pass: the start's own hitches, and the one after a change. */
  private skip = 1;
  private trying = 0;
  private before = 0;
  private spent = 0;
  /** The gap the screen itself keeps, once that is known. */
  private cap = 16.7;
  /** Where the way down began: the gap then, and the scale. */
  private from = { gap: 0, scale: 0 };

  watch(size: number, now: number, set: (scale: number) => void) {
    const t = performance.now();
    if (!this.ceiling) this.ceiling = this.scale = now;
    if (this.last) {
      this.gaps.push(Math.min(200, t - this.last));
      this.spent += this.gaps[this.gaps.length - 1];
    }
    this.last = t;
    // (A window is so many frames, or most of a second of very slow ones.)
    if (this.gaps.length < size && (this.gaps.length < 8 || this.spent < 900)) return;
    this.spent = 0;
    const median = this.gaps.sort((a, b) => a - b)[this.gaps.length >> 1];
    this.gaps.length = 0;
    if (this.skip > 0) {
      this.skip--;
      return;
    }
    const slow = median > this.cap * 1.14;
    if (slow && this.scale > 0.7) {
      if (!this.from.gap) this.from = { gap: median, scale: this.scale };
      if (this.trying > 0) this.to((this.ceiling = this.before), set);
      else this.to(this.scale * (median > this.cap * 1.55 ? Math.max(0.62, Math.sqrt((this.cap * 0.93) / median)) : 0.85), set);
      this.trying = 0;
      this.good = 0;
    } else if (slow) {
      // (As sharp as it will go down to, and no quicker for it: the screen's own pace, not the picture's.)
      if (this.from.gap && median > this.from.gap * 0.94 && median < 36) {
        this.cap = median;
        this.to(this.from.scale, set);
      }
      this.from.gap = 0;
    } else if (median < this.cap * 1.055 && this.scale < this.ceiling && ++this.good >= 4) {
      this.from.gap = 0;
      this.before = this.scale;
      this.to(this.scale * 1.1, set);
      this.trying = 3;
      this.good = 0;
    } else if (this.trying > 0) this.trying--;
  }

  private to(scale: number, set: (scale: number) => void) {
    this.scale = Math.max(0.7, Math.min(this.ceiling, +scale.toFixed(2)));
    this.skip = 1;
    set(this.scale);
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
  // The ceiling: the screen's own ratio up to 1.5 (the type is DOM, so the
  // picture need not be sharper than that); the Director steps it down on a
  // machine that cannot hold the frame (phones: 1.75, their screens are small).
  const start = Math.min(typeof window === "undefined" ? 1 : window.devicePixelRatio || 1, DETECT.phone ? 1.75 : 1.5);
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
