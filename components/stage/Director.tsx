"use client";

import { useFrame, useThree } from "@react-three/fiber";
import { useMemo, useRef } from "react";
import * as THREE from "three";
import { evaluate, M0, plan, smoother } from "@/lib/choreo";
import { warmBridge } from "@/lib/project";
import { blendPose, fragTarget, isSlice, pose, poseMatrix, prepareFormations, prepareLock, prepared, sfx, sl, sliceMatrix, sliceTarget, TOWER_HI, TOWER_LO, type FormationCtx } from "@/lib/formations";
import { CORE, SLICE0, SLICE_COUNT, STONE } from "@/lib/geo/types";
import { getStone } from "@/lib/geo/crystal";
import { fragTex } from "@/lib/fragTex";
import { layout } from "@/lib/layout";
import { PRIORITY, sceneState } from "@/lib/sceneState";
import { bus, intro, pointer, scroll, ui } from "@/lib/stores";
import { dev, devNum, FROZEN_TIME_S } from "@/lib/dev";
import { covered, filmS } from "@/lib/chapters";
import { DEG, clamp01, easeBurst, easeInOutCubic, easeInOutSine, easeIntro, easeOutSine, lerp, range } from "@/lib/ease";
import { spring, springTo } from "@/lib/springs";

/**
 * THE DIRECTOR — runs first every frame (PRIORITY.director).
 *
 *  1. evaluate(S): camera keys, places, the formation plan, uniforms.
 *  2. Layers the TIME-based life on top: the load intro, Ken Burns, idle yaw
 *     and pointer tilt, the ridge thread, seam pulses, the core's turn, the
 *     lean toward the pointer, the lock-in flash of every shard as it lands.
 *  3. Blends every fragment between two formations (staggered, on arcs,
 *     spiralling), gives it weight (its own critically damped spring), lifts
 *     the shards near the cursor out of their form, and writes its world
 *     matrix + glow/flash/fade/core-light to fragTex.
 */

type Thread = { ridge: number; t0: number; dur: number; live: boolean };

const devYaw = devNum("yaw");
const Y_AXIS = new THREE.Vector3(0, 1, 0);
const INTRO_MS = 1500;
const THREAD_MS = 1280; // 520 crown + 760 pavilion
/** The invitation's glint: how long (s) it takes to run up the stone, and where it starts and ends along its direction (0.196, 0.976, 0.098) in the stone's own space, a little beyond the culet and the apex. */
const SWEEP_S = 1.15;
const sweepD = (p: readonly [number, number, number]) => 0.196 * p[0] + 0.976 * p[1] + 0.098 * p[2];
const SWEEP_H0 = sweepD(STONE.culet) - 0.15;
const SWEEP_H1 = sweepD(STONE.apex) + 0.15;
const PULSE_MS = 1100;

export function Director() {
  const { camera, size } = useThree();
  const stone = useMemo(() => getStone(), []);
  useMemo(() => {
    prepareFormations(stone);
    warmBridge();
    fragTex.setCentres(stone.frags);
  }, [stone]);

  const A = useMemo(pose, []);
  const Bp = useMemo(pose, []);
  const P = useMemo(pose, []);
  const M = useMemo(() => new THREE.Matrix4(), []);
  const quat = useMemo(() => new THREE.Quaternion(), []);
  const euler = useMemo(() => new THREE.Euler(0, 0, 0, "YXZ"), []);
  const ctx = useMemo<FormationCtx>(
    () => ({
      stoneQuat: quat,
      home: new THREE.Vector3(),
      K: 1,
      gap: 0,
      lift: 0,
      coreSpin: 0,
      burstT: 0,
      lockC: plan.lockC,
    }),
    [quat]
  );
  const swirlQ = useMemo(() => new THREE.Quaternion(), []);
  const ndc = useMemo(() => new THREE.Vector3(), []);
  const ndc2 = useMemo(() => new THREE.Vector2(), []);
  const v = useMemo(() => new THREE.Vector3(), []);
  const head = useMemo(() => new THREE.Vector3(), []);
  const ray = useMemo(() => new THREE.Raycaster(), []);
  const rayO = useMemo(() => new THREE.Vector3(), []);
  const rayD = useMemo(() => new THREE.Vector3(), []);
  const hit = useMemo(() => new THREE.Vector3(), []);
  const invM = useMemo(() => new THREE.Matrix4(), []);

  const st = useRef({
    time: 0,
    yawSpring: spring(0),
    pitchSpring: spring(0),
    hoverLight: 0,
    thread: { ridge: -1, t0: -1, dur: THREAD_MS, live: false } as Thread,
    introThreadFired: false,
    potFired: false,
    lastHoverThread: -10,
    /** The hero's invitation: whether the pointer (or keyboard focus) was on the stone last frame, and its glint sweep. */
    inviteWas: false,
    sweepT0: -10,
    pulseT0: -1,
    pulseKind: 0,
    lastS: 0,
    /** The hero's quiet invitation: a thread of light down a ridge every few seconds. */
    lastIdleThread: 0,
    /** When the stone last shattered (−1: not yet). */
    breakT0: -1,
    /** The well's own slow turn once the light works it (rad). */
    turn: 0,
    /** The 3D's own scroll clock: follows scroll.S with weight (−1 = not started). */
    S: -1,
    /** 1 while the stone is whole (fragments locked rigid), easing to 0 when it breaks. */
    rigid: 1,
    springsLive: false,
    /** Cursor stir + tilt for the sculptures. */
    px: 0,
    py: 0,
    stirT: 0,
    stir: 0,

    cursorAmt: spring(0),
    /** The hand on the plates (sprung), and its last second: every plate answers a little later than the one before. */
    handX: spring(0),
    handY: spring(0),
    past: new Float32Array(96 * 3),
    pastN: 0,
    sink: 0,
  });

  // Every fragment follows its target on its own critically damped spring —
  // pieces carry momentum, overshoot nothing, and settle at slightly different
  // rates, so a formation change reads as matter moving, not a tween.
  const springs = useMemo(
    () =>
      stone.frags.map((f, i) => ({
        pos: new THREE.Vector3(),
        vel: new THREE.Vector3(),
        quat: new THREE.Quaternion(),
        scale: new THREE.Vector3(1, 1, 1),
        // Tight enough that the choreography reads crisp, loose enough for weight.
        omega: 6.5 + 2.5 * ((i * 0.618034) % 1),
        phase: i * 1.713,
        /** Blend progress last frame (for the lock-in flash) and the flash itself. */
        lastM: 0,
        flash: 0,
        /** When the cursor last made this piece catch the light (s). */
        glintT: -10,
        /** A plate: how far it was laid / turned last frame (it catches the light as it lands). */
        lastSeat: 0,
        lastDone: 0,
      })),
    [stone]
  );
  const flightAxis = useMemo(() => new THREE.Vector3(), []);
  const flightQ = useMemo(() => new THREE.Quaternion(), []);
  const drift = useMemo(() => new THREE.Quaternion(), []);
  const driftAxis = useMemo(() => new THREE.Vector3(), []);

  useFrame((_, rawDt) => {
    const s = st.current;
    const dt = Math.min(rawDt, 1 / 20);
    s.time = dev.freeze ? FROZEN_TIME_S : s.time + dt;
    const time = s.time;
    sceneState.frozen = dev.freeze;
    sceneState.time = time;
    sceneState.dt = dt;
    const L = layout.current;
    const reduced = typeof window !== "undefined" && document.documentElement.hasAttribute("data-reduced");
    const still = reduced || dev.freeze;
    // Events (glints, the crack) never fire on a cut: a jump lands, it does not flash.
    const quiet = still || scroll.cut;
    // The film follows the scroll with a little weight of its own (on top of
    // Lenis), so a flick of the wheel becomes a glide, never a jolt.
    // (A jump cuts: the film lands on the new frame at once.)
    if (s.S < 0 || dev.freeze || reduced || scroll.cut || Math.abs(scroll.S - s.S) > 3) s.S = scroll.S;
    else s.S += (scroll.S - s.S) * (1 - Math.exp(-dt * 4.5));
    // The film runs on its own clock: it holds while a page section is on screen.
    const S = filmS(s.S);
    sceneState.S = S;
    sceneState.covered = covered(scroll.S);

    evaluate(S, time, L, sceneState);
    if (plan.lockNew) prepareLock(stone, plan.lockEye);
    const cam = sceneState.cam;

    /* ---- intro + hero life (fades out as the hero scrolls away) ------- */
    const heroK = 1 - range(S, 0.2, 0.8);
    let introK = 1;
    if (intro.state === "wait") introK = 0;
    else if (intro.state === "run" && !intro.skipped && !dev.freeze) introK = easeIntro(clamp01(intro.ms / INTRO_MS));
    if (reduced) introK = 1;
    let yaw = plan.yaw;
    if (S < 1.0 && !cam.path) {
      // Intro: the product shot becomes a monument — pull back, recentre, turn.
      const dollyIn = lerp(1.28, 1, introK);
      const introMs = intro.state === "wait" ? 0 : intro.ms;
      const kbT = Math.max(0, (introMs - INTRO_MS) / 1000);
      let kb = lerp(1, 0.965, easeOutSine(clamp01(kbT / 24)));
      if (kbT > 24) kb *= 1 + 0.004 * Math.sin((2 * Math.PI * (kbT - 24)) / 14);
      if (still) kb = 1;
      const k = lerp(1, dollyIn * kb, 1 - range(S, 0, 1));
      cam.dist *= k;
      cam.ppx = lerp(0.68, cam.ppx, introK) + 0.004 * pointer.nx * heroK * (pointer.has ? 1 : 0);
      cam.ppy = lerp(0.51, cam.ppy, introK);
      cam.pos.set(
        cam.pivot.x + cam.dist * Math.sin(cam.az) * Math.cos(cam.el),
        cam.pivot.y + cam.dist * Math.sin(cam.el),
        cam.pivot.z + cam.dist * Math.cos(cam.az) * Math.cos(cam.el)
      );
      yaw = lerp(38 * DEG, yaw, introK);
    }
    // Idle yaw + pointer tilt in the hero; a slow breath in the finale.
    const idle = still ? 0 : 18 * DEG * Math.sin((2 * Math.PI * time) / 38);
    const pYaw = pointer.has ? 4 * DEG * pointer.nx : 0;
    const pPitch = pointer.has ? 2 * DEG * pointer.ny : 0;
    springTo(s.yawSpring, (idle + pYaw) * heroK * introK, 4.5, dt);
    const pitchIdle = reduced ? 0 : 0.8 * DEG * Math.sin((2 * Math.PI * time) / 51);
    const finaleK = S > M0 - 1.0 ? range(S, M0 - 1.0, M0 - 0.6) * (1 - range(S, M0, M0 + 0.1)) : 0;
    springTo(s.pitchSpring, (pitchIdle + pPitch) * heroK + (pPitch * 0.3 + pitchIdle) * finaleK, 4.5, dt);
    yaw += s.yawSpring.x;
    if (devYaw !== null) yaw = devYaw * DEG;
    // At the end, pointer tilt ≤ ±1.5° so the stone breathes but never swings.
    if (S >= M0) yaw += (pointer.has ? 1.5 * DEG * pointer.nx : 0) * (1 - range(S - M0, 0.3, 0.5));
    const bob = reduced ? 0 : 0.004 * Math.sin((2 * Math.PI * time) / 9) * heroK;
    euler.set(s.pitchSpring.x, yaw, 0, "YXZ");
    quat.setFromEuler(euler);
    sceneState.stone.yaw = yaw;
    sceneState.stone.pitch = s.pitchSpring.x;
    sceneState.stone.bob = bob;
    const sm = sceneState.stone.matrix;
    const K = sceneState.stone.scale;
    sm.makeRotationFromQuaternion(quat);
    sm.scale(v.set(K, K, K));
    sm.elements[12] = sceneState.stone.home.x;
    sm.elements[13] = sceneState.stone.home.y + bob;
    sm.elements[14] = sceneState.stone.home.z;

    /* ---- threads ------------------------------------------------------ */
    const u = sceneState.u;
    if (!s.introThreadFired && intro.state !== "wait" && intro.ms >= 1900 && S < 0.9 && !reduced) {
      s.introThreadFired = true;
      s.thread = { ridge: frontLeftRidge(yaw), t0: time, dur: THREAD_MS, live: true };
    }
    // The door to the story: the moment the pointer (or keyboard focus) comes
    // onto the stone it answers — the thread runs down its ridge at once and a
    // white glint sweeps up through the glass (each piece catches it in turn).
    const invite = (ui.hoverStone || ui.focusStone) && S < 0.6;
    if (invite && !s.inviteWas && !reduced) {
      if (!s.thread.live) {
        s.lastHoverThread = time;
        s.thread = { ridge: frontLeftRidge(yaw), t0: time, dur: THREAD_MS, live: true };
      }
      if (time - s.sweepT0 > 1.6) s.sweepT0 = time;
    }
    s.inviteWas = invite;
    // The glint: fast off the culet, slowing as it reaches the crown, then gone.
    const sw = (time - s.sweepT0) / SWEEP_S;
    if (sw >= 0 && sw < 1.2 && !still && !scroll.cut) {
      const e = 1 - Math.pow(1 - Math.min(1, sw), 2);
      u.sweepHead = SWEEP_H0 + (SWEEP_H1 - SWEEP_H0) * e;
      u.sweepAmp = sw < 0.8 ? 1 : Math.max(0, 1 - (sw - 0.8) / 0.4);
    } else u.sweepAmp = 0;
    if (invite && time - s.lastHoverThread > 3 && !s.thread.live && !reduced) {
      s.lastHoverThread = time;
      s.thread = { ridge: frontLeftRidge(yaw), t0: time, dur: THREAD_MS, live: true };
    }
    // At rest in the hero the stone keeps inviting: a thread of light every few seconds.
    if (S < 0.15 && intro.state === "done" && time - s.lastIdleThread > 7.5 && !s.thread.live && !reduced) {
      s.lastIdleThread = time;
      s.thread = { ridge: frontLeftRidge(yaw), t0: time, dur: THREAD_MS * 1.25, live: true };
    }
    // …and at the end the colossus answers it: the same thread of light down
    // its ridge, where the film began — slower, as befits its size.
    if (S > M0 + 0.3 && time - s.lastIdleThread > 7.5 && !s.thread.live && !reduced) {
      s.lastIdleThread = time;
      s.thread = { ridge: frontLeftRidge(yaw - cam.az), t0: time, dur: THREAD_MS * 1.8, live: true };
    }
    s.hoverLight = lerp(s.hoverLight, invite ? 1 : 0, 1 - Math.exp(-dt / 0.13));
    u.cursorLight *= 1 + 0.5 * s.hoverLight;
    if (s.thread.live) {
      const p = (time - s.thread.t0) / (s.thread.dur / 1000);
      if (p >= 1.2) {
        s.thread.live = false;
        u.threadRidge = -1;
        u.threadAmp = 0;
      } else {
        const crownT = 520 / THREAD_MS;
        const hp = clamp01(p);
        const headT = hp < crownT ? 0.343 * easeInOutSine(hp / crownT) : 0.343 + 0.657 * easeInOutSine((hp - crownT) / (1 - crownT));
        u.threadRidge = s.thread.ridge;
        u.threadHead = headT;
        u.threadAmp = p < 1 ? 1 : 1 - (p - 1) / 0.2;
        if (!s.potFired && S < 0.9) {
          const r = stone.ridges[s.thread.ridge];
          ridgePoint(r, headT, head);
          head.applyMatrix4(sm).project(camera);
          const yPx = (1 - (head.y * 0.5 + 0.5)) * size.height;
          if (yPx >= L.hero.potCapTop) {
            s.potFired = true;
            bus.emit("thread:potential", { x: (head.x * 0.5 + 0.5) * size.width });
          }
        }
      }
    } else {
      u.threadRidge = -1;
      u.threadAmp = 0;
    }

    /* ---- seam pulses (on crossing, re-armed on reversal) --------------- */
    if (s.lastS < 1.7 && S >= 1.7) {
      s.pulseT0 = time;
      s.pulseKind = 0;
    }
    if (S < 1.6 || S > 2.4) s.pulseT0 = s.pulseT0 > 0 && time - s.pulseT0 < PULSE_MS / 1000 ? s.pulseT0 : -1;
    if (s.pulseT0 >= 0 && !reduced) {
      const p = (time - s.pulseT0) / (PULSE_MS / 1000);
      if (p > 1) {
        s.pulseT0 = -1;
        u.pulseAmp = 0;
      } else {
        const q = s.pulseKind === 0 ? p : 1 - p;
        if (q < 0.55) {
          const a = (q / 0.55) * Math.PI * 2 + Math.PI / 2;
          v.set(Math.cos(a) * 0.707, 0.006, Math.sin(a) * 0.707);
        } else {
          const k = (q - 0.55) / 0.45;
          v.set(0, lerp(0, -1.94, k), lerp(0.707, 0, k));
        }
        v.applyMatrix4(sm);
        u.pulsePos.copy(v);
        u.pulseAmp = Math.sin(Math.PI * clamp01(p));
      }
    } else u.pulseAmp = 0;

    // The shatter hits the camera, lightly.
    if (s.lastS < 2.3 && S >= 2.3 && !quiet) s.breakT0 = time;
    // THE LOCK: the moment the wreckage becomes a stone, one glint runs up the
    // whole of it, as one surface.
    if (s.lastS < 3.46 && S >= 3.46 && S < 3.7 && !quiet && time - s.sweepT0 > 1.6) s.sweepT0 = time;
    sceneState.cam.shake = s.breakT0 >= 0 ? 0.45 * Math.exp(-(time - s.breakT0) / 0.22) : 0;
    s.lastS = S;

    /* ---- the forms' own life -------------------------------------------- */
    ctx.gap = plan.gap;
    ctx.lift = plan.lift;
    ctx.home.copy(plan.home);
    ctx.K = plan.K;
    ctx.burstT = plan.burstT;
    // The tower stands still; once the light works it, the well turns slowly on its own.
    // (Not while a sheet covers it; and a square turned a quarter is the same
    // square, so what it has gathered never comes to more than an eighth
    // either way by the time another form takes the plates.)
    if (!still && plan.form === 3 && !sceneState.covered) s.turn += dt * 0.05 * plan.ai;
    else s.turn -= Math.round(s.turn / (Math.PI / 2)) * (Math.PI / 2);
    if (S < 4.6) s.turn = 0;
    // (It eases back to nothing as the tower comes down past the lens.)
    sl.turn = s.turn * smoother(range(S, 4.6, 4.9));
    sl.towerYaw += sl.turn;

    // The core turns on its own clock; a quick sweep of the cursor hurries it.
    const inSculpt = S > 2.85 && S < 6.0;
    if (pointer.has) {
      const speed = Math.hypot(pointer.x - s.px, pointer.y - s.py) / Math.max(dt, 1e-3);
      s.px = pointer.x;
      s.py = pointer.y;
      if (inSculpt) s.stirT = Math.max(s.stirT, Math.min(1.6, speed / 1400));
    }
    s.stir += (s.stirT - s.stir) * (1 - Math.exp(-dt * (s.stirT > s.stir ? 5 : 1.1)));
    s.stirT *= Math.exp(-dt * 5);
    const stirK = 1 + 2.2 * s.stir;
    if (still) ctx.coreSpin = 1.2;
    else ctx.coreSpin += 0.22 * stirK * dt;

    // THE HAND ON THE PLATES. In the tower it twists them, the twist running
    // up from the foot; from above it draws the well aside, the depth
    // following late, like a hanging chain.
    const closed = plan.form === 4 ? range(S, 6.0, 6.4) : 0;
    const hold = plan.form === 2 ? range(S, 4.1, 4.4) : plan.form === 3 ? 1 : plan.form === 4 ? Math.max(1 - closed, range(S, 6.9, 7.1) * (1 - range(S, 8.4, 8.55))) : 0;
    const handOn = pointer.has && !reduced && !dev.freeze ? hold : 0;
    springTo(s.handX, handOn ? pointer.nx * hold : 0, 5, dt);
    springTo(s.handY, handOn ? pointer.ny * hold : 0, 5, dt);
    {
      const N = 96;
      s.pastN = (s.pastN + 1) % N;
      s.past[s.pastN * 3] = time;
      s.past[s.pastN * 3 + 1] = s.handX.x;
      s.past[s.pastN * 3 + 2] = s.handY.x;
      const ca = Math.cos(cam.az);
      const sa = Math.sin(cam.az);
      const well = plan.form >= 3 ? range(S, 4.9, 5.1) : 0;
      for (let k = 0; k < SLICE_COUNT; k++) {
        const up = clamp01((k - TOWER_LO) / (TOWER_HI - TOWER_LO));
        const depth = 1 - up;
        // The hand as it was, this plate's delay ago.
        const ago = time - (well > 0.5 ? depth * 0.42 : up * 0.5);
        let q = s.pastN;
        for (let n = 0; n < N - 1; n++) {
          const pq = (q - 1 + N) % N;
          if (s.past[q * 3] <= ago || s.past[pq * 3] > s.past[q * 3]) break;
          q = pq;
        }
        const hx = s.past[q * 3 + 1];
        const hy = s.past[q * 3 + 2];
        // (In the vault: a turn that grows into the depth, no drawing aside: the lens is inside it.)
        sl.wind[k] = hx * (0.5 * up * (1 - well) + lerp(0.7, 0.42, closed) * depth * well);
        const reach = 1.5 * depth * depth * well * (1 - closed);
        // (On the screen: right is (cos az, −sin az), up is away from the lens.)
        const bx = (hx + (still ? 0 : 0.1 * Math.sin(time * 0.31))) * reach;
        const by = (hy + (still ? 0 : 0.1 * Math.cos(time * 0.23))) * reach;
        sl.bendX[k] = ca * bx - sa * by;
        sl.bendZ[k] = -sa * bx - ca * by;
      }
    }
    const aspect = size.width / Math.max(1, size.height);

    // The light inside the glass follows the cursor (level here; where, per piece, below).
    const wantCursor = pointer.has && !still && S < 6 && performance.now() - pointer.lastMove < 6000 ? 1 : 0;
    // (Past the hero the light answers the hand only faintly: a shard filled
    // with it reads as flat indigo.)
    springTo(s.cursorAmt, wantCursor * (S > 2.3 ? 0.28 : 0.6), 3, dt);
    u.cursorAmt = s.cursorAmt.x;
    if (pointer.has) {
      ndc2.set(pointer.nx, pointer.ny);
      ray.setFromCamera(ndc2, camera);
    }

    // Rigid while the stone is whole: it must never wobble apart. Released
    // quickly when it breaks, re-locked gently.
    // So is the wreckage in its places: from the place to stand it is exact.
    const whole = plan.a === plan.b;
    s.rigid += ((whole ? 1 : 0) - s.rigid) * (1 - Math.exp(-dt * (whole ? 5 : 9)));
    if (scroll.cut) s.rigid = whole ? 1 : 0;
    const snap = !s.springsLive || still || scroll.cut;
    const loose = 1 - s.rigid;
    // The vault's step back up to its own place: the camera's springs go with it.
    sceneState.cam.frameDelta.set(0, 0, 0);
    if (Math.abs(plan.sink - s.sink) > 3 && !scroll.cut) sceneState.cam.frameDelta.y = plan.sink - s.sink;
    s.sink = plan.sink;

    // The cursor catches the light on any glass it passes over, past the hero —
    // but only while it is moving: a hand sweeping over polished stone.
    const sweeping = pointer.has && !reduced && !still && S > 2.4 && performance.now() - pointer.lastMove < 120;
    const tanHalf = Math.tan(((camera as THREE.PerspectiveCamera).fov * DEG) / 2);
    // How much of the light is at a plate right now (it flares as it works one).
    let passSum = 0;
    // Which set of pieces is on: the cut takes over from the shards (choreo.ts).
    const coreBack = smoother(range(S, 3.02, 3.3)) * (1 - smoother(range(S, 3.89, 3.93)));
    const noShards = plan.heal ? plan.cut <= -10 : plan.cut >= 10;
    const noSlices = plan.heal ? plan.cut >= 10 : plan.cut <= -10;

    const frags = stone.frags;
    for (let i = 0; i < frags.length; i++) {
      const f = frags[i];
      const sp = springs[i];

      /* ---- a plate ---------------------------------------------------- */
      if (isSlice(i)) {
        if (noSlices) {
          hide(i, M);
          continue;
        }
        sliceTarget(i - SLICE0, P);
        // It catches the light as it lands, and as the light turns it home.
        if (sp.lastSeat < 0.9 && sfx.seat >= 0.9 && !quiet) sp.flash = 1;
        if (sp.lastDone < 0.8 && sfx.done >= 0.8 && !quiet) sp.flash = Math.max(sp.flash, 0.9);
        sp.lastSeat = sfx.seat;
        sp.lastDone = sfx.done;
        sp.flash *= Math.exp(-dt / 0.42);
        passSum += sfx.pass;
        sliceMatrix(P, M);
        fragTex.writeFrag(i, M, 0.14 + 0.3 * sfx.pass, sp.flash, 0, 0.3 * sfx.pass + 0.2 * sfx.trail);
        continue;
      }

      const pr = prepared(i);
      const isCore = i === CORE;
      if (!isCore && noShards) {
        hide(i, M);
        continue;
      }
      if (isCore && plan.free) {
        // Free of the shards: the light on the plates' own axis.
        P.pos.set(0, plan.coreY, 0);
        P.quat.setFromAxisAngle(Y_AXIS, ctx.coreSpin);
        P.scale.setScalar(plan.coreK);
        sp.lastM = 1;
      } else {
        fragTarget(plan.a, f, ctx, A);
        let m = plan.mix;
        if (plan.a !== plan.b) {
          // Per-fragment stagger inside the window.
          let d = 0;
          let span = 1;
          if (plan.stagger === 1) {
            d = 0.3 * pr.crackK;
            span = 0.7;
          } else if (plan.stagger === 3) {
            d = 0.34 * pr.rand;
            span = 0.66;
          }
          m = clamp01((m - d) / span);
          fragTarget(plan.b, f, ctx, Bp);
          // A burst leaves fast and slows for a long time; the rest glide.
          const e = plan.stagger === 1 ? easeBurst(m) : easeInOutCubic(m);
          const eL = clamp01(e);
          blendPose(A, Bp, e, f.out, plan.arc, P);
          // Thrown, not slid: in flight a piece tumbles a little about the axis
          // across its path (most at mid-flight) and arrives square.
          if (plan.stagger !== 1 && !isCore) {
            flightAxis.subVectors(Bp.pos, A.pos);
            const dist = flightAxis.length();
            if (dist > 1e-3) {
              flightAxis.cross(Y_AXIS);
              if (flightAxis.lengthSq() < 1e-6) flightAxis.set(1, 0, 0);
              flightAxis.normalize();
              const spin = Math.min(1.1, (dist / Math.max(1, P.scale.x)) * 0.3) * (0.55 + 0.45 * pr.rand) * Math.sin(Math.PI * eL);
              flightQ.setFromAxisAngle(flightAxis, spin);
              P.quat.premultiply(flightQ);
            }
          }
          // The spiral: swept round the vertical axis mid-flight, straight at both ends.
          if (plan.swirl !== 0) {
            const ang = plan.swirl * Math.sin(Math.PI * e);
            const cx = plan.swirlC.x;
            const cz = plan.swirlC.z;
            const dx = P.pos.x - cx;
            const dz = P.pos.z - cz;
            const c = Math.cos(ang);
            const sn = Math.sin(ang);
            P.pos.x = cx + dx * c + dz * sn;
            P.pos.z = cz - dx * sn + dz * c;
            swirlQ.setFromAxisAngle(Y_AXIS, ang);
            P.quat.premultiply(swirlQ);
          }
          sp.lastM = m;
        } else {
          P.pos.copy(A.pos);
          P.quat.copy(A.quat);
          P.scale.copy(A.scale);
          sp.lastM = 1;
        }
      }
      if (isCore && coreBack > 0) {
        // Lined up, the stone must look whole and solid: its light goes back
        // along the line of sight, behind the last shard, and comes home
        // behind the plates (from the place to stand neither can be seen).
        const back = 1 + 0.9 * coreBack;
        P.pos.sub(plan.lockC).multiplyScalar(back).add(plan.lockC);
        P.scale.multiplyScalar(back);
      }
      sp.flash *= Math.exp(-dt / 0.5);

      // Suspended pieces breathe: a slow float and a drift of rotation.
      if (loose > 0.001 && !reduced) {
        const ph = sp.phase;
        P.pos.x += 0.012 * loose * Math.sin(time * 0.61 + ph);
        P.pos.y += 0.016 * loose * Math.sin(time * 0.47 + ph * 1.3);
        P.pos.z += 0.012 * loose * Math.cos(time * 0.53 + ph * 0.7);
        driftAxis.set(Math.sin(ph), Math.cos(ph * 1.7), Math.sin(ph * 0.9)).normalize();
        drift.setFromAxisAngle(driftAxis, 0.025 * loose * Math.sin(time * 0.33 + ph));
        P.quat.multiply(drift);
      }

      if (sweeping && !isCore && plan.lock < 0.2 && time - sp.glintT > 1.4 && P.scale.x > 0.05) {
        ndc.copy(P.pos).project(camera);
        const r = (f.radius * P.scale.x) / Math.max(0.1, camera.position.distanceTo(P.pos) * tanHalf);
        const d = Math.hypot((ndc.x - pointer.nx) * aspect, ndc.y - pointer.ny);
        if (ndc.z < 1 && d < r * 0.8) {
          sp.glintT = time;
          sp.flash = Math.max(sp.flash, 0.8);
        }
      }

      // Spring toward the target; blend back to the exact target while rigid.
      if (snap || (isCore && plan.free)) {
        sp.pos.copy(P.pos);
        sp.vel.set(0, 0, 0);
        sp.quat.copy(P.quat);
        sp.scale.copy(P.scale);
      } else {
        const w = sp.omega;
        const ax = w * w * (P.pos.x - sp.pos.x) - 2 * w * sp.vel.x;
        const ay = w * w * (P.pos.y - sp.pos.y) - 2 * w * sp.vel.y;
        const az = w * w * (P.pos.z - sp.pos.z) - 2 * w * sp.vel.z;
        sp.vel.x += ax * dt;
        sp.vel.y += ay * dt;
        sp.vel.z += az * dt;
        sp.pos.addScaledVector(sp.vel, dt);
        sp.quat.slerp(P.quat, 1 - Math.exp(-dt * w * 0.85));
        sp.scale.lerp(P.scale, 1 - Math.exp(-dt * w));
      }
      if (s.rigid > 0.001) {
        P.pos.lerpVectors(sp.pos, P.pos, s.rigid);
        P.quat.slerpQuaternions(sp.quat, P.quat, s.rigid);
        P.scale.lerpVectors(sp.scale, P.scale, s.rigid);
      } else {
        P.pos.copy(sp.pos);
        P.quat.copy(sp.quat);
        P.scale.copy(sp.scale);
      }
      poseMatrix(P, M);

      // Where the cursor's light sits inside this piece (stone object space).
      if (pointer.has && u.cursorAmt > 0.001) {
        invM.copy(M).invert();
        rayO.copy(ray.ray.origin).applyMatrix4(invM);
        rayD.copy(ray.ray.direction).transformDirection(invM);
        const tt = Math.max(0, -rayO.dot(rayD));
        hit.copy(rayO).addScaledVector(rayD, tt);
        const dist = hit.length();
        const lim = f.radius * 0.8;
        if (dist > lim) hit.multiplyScalar(lim / dist);
        hit.add(f.centroid);
        const cp = u.cursorPiece[i];
        const k = 1 - Math.exp(-dt * 7);
        cp.x += (hit.x - cp.x) * k;
        cp.y += (hit.y - cp.y) * k;
        cp.z += (hit.z - cp.z) * k;
        const nearR = Math.exp(-((dist / (f.radius * 1.3)) ** 2));
        cp.w += (nearR - cp.w) * k;
      }

      // Glow / flash / core light.
      let glow = plan.a === "F7" ? 0.25 : 1;
      let flash = sp.flash;
      let boost = 0;
      if (isCore) {
        // The core: hidden inside the whole stone; laid bare by the burst; the
        // light that works down the well; burning inside the closed stone.
        const m = sp.lastM;
        const hidden = (plan.a === "F0" && plan.b === "F0") || (plan.a === "F0" && plan.b !== "F0" && m < 0.04) || (plan.a === "F7" && !plan.free);
        // Dark glass with a light burning INSIDE it: its facets still catch
        // the room, never a violet fill.
        let lvl = 1.35;
        if (plan.form >= 2) lvl = 1.5 + 0.4 * Math.min(1, passSum * 0.3) + (still ? 0 : 0.1 * Math.sin(time * 2.1));
        boost = hidden ? 0 : lvl;
        glow = 1;
        flash = 0;
        // Where its light falls from (the glass round it catches it).
        u.corePos.copy(P.pos);
      }
      fragTex.writeFrag(i, M, glow, flash, 0, boost);
    }
    fragTex.writeDone();
    s.springsLive = true;
  }, PRIORITY.director);

  return null;
}

/** Take a piece out of the picture: nothing to draw, far above everything that looks for the lowest one. */
function hide(i: number, M: THREE.Matrix4) {
  M.makeScale(0, 0, 0);
  M.elements[13] = 1e4;
  fragTex.writeFrag(i, M, 0, 0, 0, 0);
}

/** The meridian whose girdle corner is left of centre and nearest the camera. */
function frontLeftRidge(yaw: number): number {
  let best = 0;
  let bestScore = -Infinity;
  for (let r = 0; r < 4; r++) {
    const a = (r * Math.PI) / 2;
    const x = Math.cos(a) * Math.cos(yaw) + Math.sin(a) * Math.sin(yaw);
    const z = -Math.cos(a) * Math.sin(yaw) + Math.sin(a) * Math.cos(yaw);
    const score = z - 0.6 * Math.max(0, x);
    if (score > bestScore) {
      bestScore = score;
      best = r;
    }
  }
  return best;
}

/** Point on a meridian polyline at aRidgeT = t (by height). */
function ridgePoint(line: THREE.Vector3[], t: number, out: THREE.Vector3) {
  const y = 1.012 - t * 2.952;
  for (let i = 0; i < line.length - 1; i++) {
    const a = line[i];
    const b = line[i + 1];
    if ((y <= a.y && y >= b.y) || i === line.length - 2) {
      const k = a.y === b.y ? 0 : (a.y - y) / (a.y - b.y);
      return out.lerpVectors(a, b, THREE.MathUtils.clamp(k, 0, 1));
    }
  }
  return out.copy(line[0]);
}
