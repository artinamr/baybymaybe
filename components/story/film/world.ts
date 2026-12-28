import * as THREE from "three";
import { Post, makeGrade, type Grade } from "./post";
import { Wall, WALL_Z, type Ripple } from "./wall";
import { Floor, Mirror, quay } from "./floor";
import { Sea, SEA } from "./sea";
import { sky } from "./atmos";
import { Stage } from "./tables";
import { OldLine, lampK } from "./oldline";
import { LAMP, NewLine, SHELF } from "./newline";
import { LIT } from "./pack";
import { Jobs, type Counts, type JobEvent } from "./jobs";
import { bakeEnvs } from "./envs";
import { Figure } from "./figure";
import { apply, blend, haul, newPose, stand, walk, pathLength, pointAt } from "./people";
import { cameraSmooth, newCam, phoneAdjust } from "./camera";
import { KEY, LIGHT, SOFT } from "./mats";
import { LAMPS, X } from "./line";
import { B, hoursAt, nightAt } from "./script";
import { clamp01, lerp, range, smooth, smoother } from "./ease";
import { initFonts } from "./ui";
import { FILM_LEN } from "../timeline";
import type { PartId } from "@/content/story";
import { film, type Quality } from "../store";

/**
 * THE WORLD: one hall, one line, one person, and the wall that keeps the
 * time; all of it a function of the film's clock P (script.ts), plus real
 * time for breath, falls and small life.
 */

export type Frame = { dt: number; time: number; P: number; pointer: { x: number; y: number; has: boolean } };

const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
/** Up on the step at the wheel's rim. */
const OWNER_OLD = V(24.44, 0.425, 2.72);
const OWNER_NEW = V(24.86, 0, 3.1);
/** At six they stand half turned to us, the table at their side. */
const SIX_YAW = 0.62;

export class World {
  readonly scene = new THREE.Scene();
  readonly camera: THREE.PerspectiveCamera;
  readonly post: Post;
  readonly grade: Grade = makeGrade();
  readonly phone: boolean;
  readonly quality: Quality;
  readonly reduced: boolean;
  readonly sim: Counts;
  readonly wall: Wall;
  readonly jobs: Jobs;
  info = { hours: 19.6, speed: 0 };
  events: JobEvent[] = [];
  hover: PartId | null = null;
  /** It has been drawn behind the door. */
  idle = false;
  camOverride: { eye: { x: number; y: number; z: number }; at: { x: number; y: number; z: number }; fov: number; ppx?: number; ppy?: number } | null = null;
  readonly parts: { id: PartId; box: THREE.Box3; on: [number, number] }[] = [];

  readonly gl: THREE.WebGLRenderer;
  private floor: Floor;
  private mirror: Mirror | null;
  readonly sea: Sea;
  private quay = quay();
  private touch = new THREE.Vector4(0, 0, 0, 0);
  private stage: Stage;
  private oldLine: OldLine;
  private newLine: NewLine;
  private owner = new Figure();
  private poseA = newPose();
  private poseB = newPose();
  private pose = newPose();
  private sun: THREE.DirectionalLight;
  private screenLight: THREE.PointLight;
  private samLight: THREE.PointLight;
  private youLight: THREE.PointLight;
  private env: { night: THREE.Texture; day: THREE.Texture };
  private cam = newCam();
  private prevP = -1;
  private driftX = 0;
  private driftY = 0;
  private shake = 0;
  private hideInMirror: THREE.Object3D[] = [];

  constructor(gl: THREE.WebGLRenderer, opts: { phone: boolean; quality: Quality; reduced: boolean }) {
    this.gl = gl;
    this.phone = opts.phone;
    this.quality = opts.quality;
    this.reduced = opts.reduced;
    gl.shadowMap.enabled = true;
    gl.shadowMap.type = THREE.PCFShadowMap;
    this.camera = new THREE.PerspectiveCamera(36, 16 / 9, 0.1, 240);
    this.camera.layers.enable(SOFT);
    this.camera.layers.enable(SEA);
    this.post = new Post(4, 6, opts.quality > 0);
    this.env = bakeEnvs(gl);
    this.scene.environment = this.env.night;

    this.floor = new Floor();
    this.scene.add(this.floor.mesh);
    this.mirror = opts.quality > 0 ? new Mirror(opts.quality > 1 ? 0.5 : 0.4) : null;
    this.floor.u.tMirror.value = this.mirror?.rt.texture ?? blackTex();
    this.floor.u.uMirror.value = this.mirror ? 1 : 0;

    this.wall = new Wall();
    this.scene.add(this.wall.group, this.quay, sky());

    this.stage = new Stage();
    this.jobs = new Jobs(this.scene);
    this.jobs.still = opts.reduced;
    this.sea = new Sea(this.jobs.u.tFace, this.jobs.u.uClay, !gl.extensions?.has("EXT_color_buffer_float"));
    this.scene.add(this.sea.group);
    this.post.also = new THREE.Scene();
    this.post.also.add(this.sea.depth);
    this.jobs.mirrorCam = this.mirror?.cam ?? null;
    this.sim = this.jobs.counts;
    this.oldLine = new OldLine(this.stage, this.jobs.travel);
    this.newLine = new NewLine(this.scene, this.stage);
    this.scene.add(this.stage.old, this.stage.neu, this.oldLine.over, this.owner.root);
    this.hideInMirror = [this.floor.mesh];

    // One light with a shadow: the lamps by night (masked to their pools), the day after.
    this.sun = new THREE.DirectionalLight(0xffffff, 1);
    this.sun.castShadow = true;
    const map = opts.quality === 0 ? 1024 : 2048;
    this.sun.shadow.mapSize.set(map, map);
    this.sun.shadow.bias = -0.0004;
    this.sun.shadow.normalBias = 0.018;
    this.sun.shadow.camera.near = 1;
    this.sun.shadow.camera.far = 50;
    this.scene.add(this.sun, this.sun.target);
    this.post.sun = this.sun;
    this.screenLight = new THREE.PointLight(0xdfe8ff, 0, 9, 1.7);
    this.samLight = new THREE.PointLight(0xff8a2e, 0, 2.6, 1.8);
    this.youLight = new THREE.PointLight(0xffc48a, 0, 5, 1.7);
    this.scene.add(this.screenLight, this.samLight, this.youLight);
    // Everything is placed once a frame (at the end of `update`), not once for each time the scene is drawn.
    this.scene.matrixWorldAutoUpdate = false;

    const box = (id: PartId, c: THREE.Vector3, s: THREE.Vector3, on: [number, number]) => this.parts.push({ id, box: new THREE.Box3().setFromCenterAndSize(c, s), on });
    const OLD: [number, number] = [0, 15];
    const NEW: [number, number] = [18, 27.9];
    box("phone", V(X.gate, 3, 0), V(0.6, 6, 3.4), OLD);
    box("inbox", V(X.tray, 2.6, 0), V(2.4, 5.2, 1.6), OLD);
    for (const x of X.beds) box("admin", V(x, 1.4, 0.2), V(1.7, 2.8, 1.5), OLD);
    box("ending", V(44.4, 1.2, 0.4), V(3.4, 2.4, 2.2), OLD);
    box("owner", V(22.6, 2.2, 2.75), V(5.2, 4.6, 1.0), OLD);
    box("site", V(X.gate, 3, 0), V(0.6, 6, 3.4), NEW);
    box("reply", V(X.tray, 3.3, -1.2), V(4.7, 2.8, 0.5), NEW);
    box("shelf", V(SHELF.x, 0.95, SHELF.z), V(1, 0.6, 0.5), NEW);
    box("booking", V(X.beds[0], 2.9, -1.14), V(3, 2.2, 0.4), NEW);
    box("quote", V(X.beds[1], 2.9, -1.14), V(3, 2.2, 0.4), NEW);
    box("invoice", V(X.beds[2], 2.9, -1.14), V(3, 2.2, 0.4), NEW);
    box("followup", V(41.05, 3.24, -1.2), V(4.2, 2.5, 0.5), NEW);
    box("you", V(25.2, 0.95, 3.1), V(1.5, 1.9, 0.9), NEW);

    initFonts().then(() => {
      this.jobs.reprint();
      this.oldLine.reprint();
      this.newLine.reprint();
      this.fontsIn++;
    });
  }
  private fontsIn = 0;

  setSize(w: number, h: number, dpr: number) {
    this.camera.aspect = w / h;
    this.post.setSize(w * dpr, h * dpr);
    this.mirror?.setSize(w * dpr, h * dpr);
  }

  /* ---------------------------------------------------------------- */

  update(f: Frame) {
    const { P, time, dt } = f;
    const snap = dt === 0 || Math.abs(P - this.prevP) > 0.5;
    const hours = hoursAt(P);
    this.info.speed = dt > 0 ? (P - this.prevP) / dt : 0;
    this.info.hours = hours;

    this.lens(f);
    const view = this.cam.at;

    /* the turn */
    const wave = range(P, ...B.wave);
    const day = P >= B.wave[1] ? 1 : 0;
    // Slow at first, round the owner; then the whole hall.
    const spread = Math.pow(wave, 1.7);
    LIGHT.uDay.value = day;
    LIGHT.uSpread.value = P < B.wave[1] ? smooth(range(P, B.wave[0] - 0.14, B.wave[0] + 0.06)) : 0;
    LIGHT.uDayR.value = spread * 64;
    const env = P < B.wave[0] + 0.06 ? this.env.night : this.env.day;
    if (this.scene.environment !== env) this.scene.environment = env;

    /* things */
    const lay = P < B.rise[0] + 0.1 ? 0 : P < B.wave[0] ? 8.6 * smooth(range(P, B.rise[0] + 0.06, B.rise[1] - 0.3)) : P >= B.settle[1] ? 1e4 : 8.6 + 116 * Math.pow(range(P, B.wave[0], B.settle[1] - 0.02), 1.3);
    this.stage.update(range(P, B.rise[0] + 0.18, B.rise[1]), range(P, ...B.grow));
    this.quay.position.y = -7 * smoother(range(P, B.rise[0] + 0.2, B.rise[1]));
    this.quay.visible = P < B.rise[1];
    this.floor.u.uLaid.value = lay;
    this.floor.mesh.visible = lay > 10;
    this.sea.update({ dt, time, rise: range(P, B.rise[0], B.rise[1]), spin: 1.1 * range(P, B.rise[0], B.settle[1]), lay, live: this.reduced ? 0 : 1, eye: this.cam.eye, touch: this.touch, day: P >= B.settle[1] });
    this.jobs.update({ P, prevP: this.prevP < 0 ? P : this.prevP, dt, time, snap, viewX: view.x });
    this.events = this.jobs.events;
    this.oldLine.update(P, time, dt, this.jobs, snap);
    if (P >= B.wave[0] - 0.1) this.newLine.update(P, time, 0.93);
    this.newLine.beam.visible = P > B.wave[0] + 0.24;
    this.people(P, time);
    this.face(P, hours);
    this.wall.wave(wave >= 1 ? 1 : spread);
    this.lights(P, time, wave);
    this.wall.update(dt, time, snap, this.reduced ? 0 : 1 - 0.7 * wave);
    this.pointer(f.pointer, P, dt);
    this.look(P);

    // What the film's moments sound like (audio.ts reads these), and shake the lens a hair.
    if (dt > 0 && P > this.prevP && P - this.prevP < 0.3) {
      const at = (t: number, k: number) => {
        if (this.prevP < t && P >= t && !this.reduced) this.shake = Math.max(this.shake, k);
      };
      B.type.forEach(([a, b]) => {
        for (let i = 0; i < 5; i++) at(a + ((i + 0.5) / 5) * (b - a), 0.35);
      });
      at(B.paid, 1);
      at(B.land, 0.4);
      at(B.fall[1] - 0.08, 0.7);
    }
    if (snap) this.wall.calm();
    else if (!this.reduced) this.answer(P);
    this.shake *= Math.exp(-dt * 9);
    this.prevP = P;
    this.jobs.cull(this.camera, this.sun, this.reach);
    this.scene.updateMatrixWorld();
  }
  /** Half the width of the shadow map's box. */
  private reach = 0;

  /** What the wall makes of what happens in front of it: its plates turn over in a ring, out from where it was. */
  private answer(P: number) {
    const w = this.wall;
    const p0 = this.prevP;
    if (Math.abs(P - p0) > 0.3) return;
    const at = (t: number, x: number, y: number, amp: number, o: Partial<Ripple> = {}) => {
      if ((p0 < t && P >= t) || (P < t && p0 >= t)) w.ripple({ x, y, amp, ...o });
    };
    // The old half: it takes the blows.
    B.type.forEach(([a, b], i) => {
      for (let n = 0; n < 5; n++) at(a + ((n + 0.5) / 5) * (b - a), X.beds[i] + 1.2, 2.2, 0.5, { reach: 4.5, width: 0.7 });
    });
    at(B.paid, X.beds[2] - 1.6, 2.2, 1.2, { reach: 14, width: 1.3 });
    // The new: every step that is done goes out over it.
    at(B.nSent, 7.4, 3, 1.15);
    at(B.nReply + 0.05, 16.3, 4, 1.3, { reach: 16, width: 1.3 });
    at(B.nPick, 16.3, 4, 1.1);
    at(B.nAsk + 0.08, 16.3, 4, 0.9);
    at(B.nBook, 30.2, 4, 1.1);
    at(B.nQuote, 34.2, 4, 1.1);
    at(B.nAccept, 34.2, 4, 1.15);
    at(B.nInvoice, 38.2, 4, 1.1);
    at(B.nPaid, 38.2, 4, 1.3, { reach: 16, width: 1.3 });
    for (let i = 0; i < 5; i++) at(lerp(...B.nStars, (i + 0.5) / 5), 40.2, 4, 0.8, { reach: 6, width: 0.7 });
    // A year goes over: twelve months, one after another, from one end of the hall to the other.
    for (let i = 0; i < 12; i++) at(lerp(...B.nYear, i / 12), -90, 6, 1, { reach: Infinity, speed: 46, width: 0.95, delay: -2.45 });
    at(B.nBooked, 40.2, 4, 1.3, { reach: 16, width: 1.3 });
    at(B.nLamp, 25.6, 1.2, 1.1, { reach: 14 });
  }

  /* ---- the camera -------------------------------------------------- */

  private lens(f: Frame) {
    const { P, time, dt } = f;
    const c = this.cam;
    cameraSmooth(P, c, FILM_LEN);
    phoneAdjust(c, this.camera.aspect);
    const cam = this.camera;
    if (this.camOverride) {
      const o = this.camOverride;
      c.eye.set(o.eye.x, o.eye.y, o.eye.z);
      c.at.set(o.at.x, o.at.y, o.at.z);
      c.fov = o.fov;
      c.ppx = o.ppx ?? 0.5;
      c.ppy = o.ppy ?? 0.41;
    }
    const dist = c.eye.distanceTo(c.at);
    // Alive: a slow drift, a breath of the pointer. (Reduced motion: none.)
    if (!this.reduced && !this.camOverride) {
      const a = Math.min(1, dist / 9);
      const tx = f.pointer.has ? f.pointer.x : 0;
      const ty = f.pointer.has ? f.pointer.y : 0;
      const e = 1 - Math.exp(-dt * 2.4);
      this.driftX += (tx - this.driftX) * e;
      this.driftY += (ty - this.driftY) * e;
      _r.subVectors(c.at, c.eye).normalize().cross(_up).normalize();
      c.eye.addScaledVector(_r, (Math.sin(time * 0.23) * 0.09 + this.driftX * 0.34) * a);
      c.eye.y += (Math.sin(time * 0.31 + 1.2) * 0.05 + this.driftY * 0.16) * a;
      if (this.shake > 0.004) {
        c.eye.y += Math.sin(time * 61) * 0.008 * this.shake;
        c.eye.addScaledVector(_r, Math.sin(time * 47) * 0.005 * this.shake);
      }
    }
    cam.position.copy(c.eye);
    cam.up.set(Math.sin(c.roll), Math.cos(c.roll), 0);
    cam.lookAt(c.at);
    cam.fov = c.fov;
    cam.updateProjectionMatrix();
    // Where the subject sits: a shift of the picture, so nothing leans.
    cam.projectionMatrix.elements[8] = 1 - 2 * c.ppx;
    cam.projectionMatrix.elements[9] = 2 * c.ppy - 1;
    cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
    cam.updateMatrixWorld(true);
    this.grade.near = dist;
  }

  /* ---- the one who runs it ------------------------------------------ */

  private people(P: number, time: number) {
    const a = this.poseA;
    const b = this.poseB;
    if (P < B.wave[0] + 0.12) {
      // At the wheel, all day and all night.
      const tired = smooth(range(P, 5, 14));
      haul(a, OWNER_OLD, this.oldLine.angle, time, tired);
      const off = smoother(range(P, B.handsOff[0], B.handsOff[1] + 0.05));
      if (off > 0) {
        const up = smooth(range(P, B.rise[0], B.rise[0] + 0.4));
        // They step back from it as it goes, and turn to look at what is rising.
        _v.copy(OWNER_OLD);
        _v.y = lerp(OWNER_OLD.y, 0, smooth(range(P, B.rise[0] + 0.1, B.rise[1])));
        stand(b, _v, lerp(-Math.PI / 2, 0.35, smooth(range(P, B.handsOff[1], B.rise[0] + 0.24))), time, V(24.9, lerp(1.8, 3.6, up), 7));
        // The hands come away and hang there a moment, still curled.
        blend(a, b, off, this.pose);
      } else blend(a, a, 0, this.pose);
      apply(this.owner, this.pose);
      return;
    }
    // Home for the night; back at the table before the camera comes round to it.
    const night = P > B.nNight[0] - 0.02 && P < B.nMorning - 0.1;
    this.owner.root.visible = !night;
    if (night) return;
    if (P < B.settle[1] + 0.1) {
      // They turn from what they were doing to the line that stands there now: a step or two, in the thick of it.
      const k = smooth(range(P, B.wave[0] + 0.12, B.settle[1]));
      _v.lerpVectors(_from.copy(OWNER_OLD).setY(0), OWNER_NEW, k);
      const up = V(lerp(24.9, 24.6, k), 3.6, lerp(7, 0, k));
      stand(a, _v, lerp(0.35, Math.PI * 0.86, k), time, up);
      // (The feet are lifted one after the other as they come round.)
      const st = k * 4;
      if (k > 0 && k < 1) a.feet[Math.floor(st) % 2].p.y += Math.sin((st % 1) * Math.PI) * 0.07;
      apply(this.owner, a);
      return;
    }
    if (P < B.nLeave[0]) {
      // The line that stands there; then the board; by evening, the table.
      const k1 = smooth(range(P, 17.95, 18.35));
      const k2 = smooth(range(P, 25.5, 25.95));
      const look = V(24.6, 3.6, 0).lerp(_v.set(26.6, 1.3, 0), k1).lerp(_v.set(25.9, 1.35, 3.0), k2);
      const yaw = lerp(lerp(Math.PI * 0.86, Math.PI * 0.7, k1), SIX_YAW, k2);
      stand(a, OWNER_NEW, yaw, time, look);
      // Six o'clock: a hand to the lamp.
      const k = smoother(range(P, B.nLamp - 0.2, B.nLamp - 0.02)) * (1 - smoother(range(P, B.nLamp + 0.03, B.nLeave[0] - 0.01)));
      if (k > 0) {
        const h = a.hands[0];
        h.p.lerp(_v.set(LAMP.x - 0.02, LAMP.y + 0.05, LAMP.z + 0.1), k);
      }
      apply(this.owner, a);
      return;
    }
    const path = [OWNER_NEW, V(24.4, 0, 4.2), V(20.6, 0, 6.4), V(10.5, 0, 9.4)];
    // They go; halfway across the hall they stop and look up at the time; then home.
    const half = 4.5;
    const go = smoother(range(P, B.nLeave[0], B.nPause[0]));
    const on = smoother(range(P, B.nPause[1], B.nLeave[1]));
    walk(b, path, go * half + on * (pathLength(path) * 0.86 - half), time, 0);
    if (P < B.nPause[0] - 0.1) {
      stand(a, OWNER_NEW, SIX_YAW, time, V(25.9, 1.35, 3.0));
      blend(a, b, smooth(range(P, B.nLeave[0], B.nLeave[0] + 0.1)), this.pose);
    } else {
      stand(a, pointAt(path, half), lerp(-1.05, -2.1, smooth(range(P, B.nPause[0] - 0.1, B.nPause[0] + 0.04)) * (1 - smooth(range(P, B.nPause[1] - 0.04, B.nPause[1] + 0.1)))), time, V(22.6, 9.5, -8));
      blend(b, a, smooth(range(P, B.nPause[0] - 0.1, B.nPause[0])) * (1 - smooth(range(P, B.nPause[1], B.nPause[1] + 0.1))), this.pose);
    }
    apply(this.owner, this.pose);
  }

  /* ---- what the wall says ------------------------------------------- */

  private face(P: number, hours: number) {
    const w = this.wall;
    const f = `|${this.fontsIn}`;
    const say = (s: string, x: number, y: number, h: number, from = x, spread = 0.02) => w.show(`${s}@${x}${f}`, (p) => p.text(s, x, y, h), from, spread);
    const clear = (from = 24, spread = 0.02) => w.show(`none${f}`, () => {}, from, spread);

    // Behind the door the wall is blank; the film's name is the first thing it writes.
    if (!film.started) return clear(-14, 0);
    if (P < 0.62) return say("The quiet leak", 9.2, 15.2, 5.2, -14, 0.022);
    if (P < B.tap) return clear(9, 0.02);
    // The seconds, beside the phone; then how many did not wait.
    if (P < 3.12) return say(`${Math.min(3, 1 + Math.floor((P - B.tap) / 0.17))}s`, 15.4, 8.8, 4.8);
    if (P < 3.98) return say("53%", 8.6, 9.2, 5.6);
    if (P < 5.0) return clear(7);
    // The night, on the wall: the time, and the moon going over.
    if (P < 7.92) {
      // A few hours at a time, each long enough to be read.
      const morning = P >= B.night[1];
      const label = P < B.night[0] ? "7:40pm" : morning ? "9:13am" : hours < 21.3 ? "8pm" : hours < 24.2 ? "11pm" : hours < 27.4 ? "2am" : hours < 30.8 ? "4am" : "8am";
      const k = clamp01((hours - 20) / 10.5);
      const moon = !morning && hours > 23.4 && hours < 30.6;
      // (Where the lens can see it past the belt: high while it looks up at the pile, lower when it comes back down.)
      const down = hours >= 30.8;
      if (P >= 7.3) return clear(20);
      const mx = Math.round(lerp(6, 33, k) / 0.72) * 0.72;
      const my = 19.4 + Math.sin(k * Math.PI) * 3;
      return w.show(
        `${label}|${moon ? mx : ""}${f}`,
        (p) => {
          if (down) p.text(label, 18.6, 12.3, 3.5);
          else p.text(label, 20.8, 16.6, 4.2);
          if (moon) {
            p.disc(mx, my, 1.5);
            p.disc(mx - 0.86, my + 0.48, 1.26, false);
          }
        },
        17,
        0.02
      );
    }
    // At the desk it counts: once, twice, three times. After the job is paid it has nothing to say.
    if (P < 10.3) {
      if (P < B.type[0][0]) return clear(17);
      const i = P < B.type[1][0] ? 0 : P < B.type[2][0] ? 1 : 2;
      // (Between the claw that waits there and the press.)
      return say(["Once", "Twice", "3 times"][i], X.beds[i] + [4.4, 5.75, 5.9][i], 7.7, [2.8, 2.25, 1.85][i], X.beds[i]);
    }
    if (P < 13.92) return clear(37, 0.02);
    if (P < 14.88) return say("11:47pm", 24.4, 14.6, 6.6, 24, 0.012);
    if (P < B.back[0]) return clear(24, 0);
    // The same evening again.
    if (P < 18.06) return say("7:38pm", 24.4, 14.6, 6.6, 24, 0.012);
    // The same evening again, and what the clock says each time something is done.
    if (P < 18.2) return clear(24, 0.01);
    if (P < 19.7) return P < B.nSent ? say("7:38pm", 18.6, 9.2, 3.8, 7) : say("7:40pm", -0.4, 11.6, 3.4, 7);
    if (P < B.nReply) return clear(12);
    if (P < B.nNight[0]) return say("7:41pm", 8.2, 11.6, 2.7, 16);
    if (P < B.nMorning)
      return w.show(
        `3:12${f}`,
        (p) => {
          p.text("3:12am", 6.0, 11.9, 2.3);
          p.disc(41, 13, 1.5);
          p.disc(41.86, 13.48, 1.26, false);
        },
        16
      );
    if (P < B.nYear[0]) return clear(P < 24 ? 16 : 38, 0.02);
    if (P < 25.6)
      return w.show(
        `year${f}`,
        (p) => {
          p.text("One", 48.5, 10.3, 2.0);
          p.text("year on", 48.5, 7.4, 2.0);
        },
        38
      );
    if (P < 27.18) return clear(30, 0.02);
    if (P < 28.2) return say("6:00pm", 24.4, 14.6, 6.6, 24, 0.012);
    return clear(24, 0.02);
  }

  private eye_ = 0;
  /* ---- light -------------------------------------------------------- */

  private lights(P: number, time: number, wave: number) {
    LAMPS.forEach((_, i) => {
      LIGHT.uPools.value[i].w = lampK(i, P, time);
    });
    // The hall goes out round one light, over the one in the middle of it: that one never does.
    const eye_ = smooth(range(P, B.lampsOut[0] + 0.02, B.lampsOut[1] - 0.08)) * (1 - smooth(range(P, B.wave[0] + 0.1, B.wave[1])));
    const own = LIGHT.uPools.value[4];
    own.z = lerp(LAMPS[4].r, 5.0, eye_);
    own.w = Math.max(own.w, 0.6 * eye_);
    this.eye_ = eye_;
    KEY.value = eye_;
    const on = 1 - smooth(range(P, B.lampsOut[0], B.lampsOut[1]));
    const float = smooth(range(P, B.lampsOut[1], B.rise[1])) * (1 - smooth(range(P, B.wave[0], B.wave[1])));
    // (The lamps' light turns into the day's while it is still only round the owner.)
    const d = P >= B.wave[0] ? 1 : 0;
    const dk = smooth(range(P, B.wave[0], B.wave[0] + 0.2));
    // 3am, in the new place: the lights go down; the answer does not.
    const n3 = nightAt(P);
    const six = smooth(range(P, 25.7, 26.2));
    const dark = smooth(range(P, B.nLamp, B.nLeave[0] + 0.2)) * (1 - smooth(range(P, 28.0, 28.7)));

    LIGHT.uFill.value = 0.06 * on + 0.085 * float;
    LIGHT.uShade.value.setRGB(lerp(1, 0.86, six), lerp(1, 0.96, six), lerp(1, 1.2, six));
    this.scene.environmentIntensity = P >= B.wave[0] + 0.06 ? lerp(lerp(0.4, 0.05, n3), 0.32, Math.max(six * 0.6, dark)) : 1.15 * on + 0.1 + 0.22 * eye_ + 0.1 * float;

    const s = this.sun;
    const t = s.target.position;
    const c = this.cam;
    // The shadow map follows the view: tight when close, wide for the hall.
    const reach = Math.min(26, Math.max(5.6, c.eye.distanceTo(c.at) * 0.72));
    this.reach = Math.max(reach, this.sun.shadow.camera.right);
    t.set(lerp(c.at.x, c.eye.x, 0.12), 0, lerp(c.at.z, c.eye.z, 0.1));
    if (d) {
      // While the year goes by, the shadows go round.
      const y = range(P, B.nYear[0], B.nYear[1] + 0.02);
      const days = this.reduced || y <= 0 || y >= 1 ? 0 : (((y * 4 + 0.5) % 1) - 0.5) * smooth(y * 6) * smooth((1 - y) * 6);
      const low = Math.max(six, 0);
      _v.set(lerp(-9, -16, low) + days * 26, lerp(15, 9.7, low), lerp(12, 8.5, low)).normalize();
      LIGHT.uSunDir.value.copy(_v);
      s.position.copy(t).addScaledVector(_v, 24);
      if (dk < 1) s.position.lerp(_from.set(t.x + 2, 19, t.z + 11), 1 - dk);
      s.color.setRGB(1, lerp(0.985, 0.76, six), lerp(0.96, 0.47, six));
      s.intensity = lerp(lerp(3.5 + 2.4 * six, 0.08, n3), 5.6, 1 - dk) * (1 - 0.25 * Math.min(1, Math.abs(days) * 2));
    } else {
      s.position.set(t.x + 2, 19, t.z + 11);
      s.color.setRGB(1, 0.89, 0.77).lerp(_white, 0.6 * float);
      s.intensity = 5.6;
    }
    const sc = s.shadow.camera;
    if (Math.abs(sc.right - reach) > 0.2) {
      sc.left = -reach;
      sc.right = reach;
      sc.top = reach;
      sc.bottom = -reach;
      sc.updateProjectionMatrix();
    }
    // The map moves by whole texels, seen from the light: its edges stand still while the lens moves.
    {
      const texel = (2 * sc.right) / s.shadow.mapSize.x;
      _z.subVectors(s.position, t).normalize();
      _x.crossVectors(_up, _z).normalize();
      _y.crossVectors(_z, _x);
      for (const ax of [_x, _y]) {
        const at = t.dot(ax);
        const by = Math.round(at / texel) * texel - at;
        t.addScaledVector(ax, by);
        s.position.addScaledVector(ax, by);
      }
    }
    s.target.updateMatrixWorld();

    // The phone's page lights the ones waiting for it.
    this.screenLight.position.set(5.5, 2.3, 0);
    this.screenLight.intensity = d ? 0 : (P < B.tap ? 5 : 9) * on * (P < 7.5 ? 1 : 0.6);
    // Sam's amber: hardly there, but the one warm thing in the dark.
    this.samLight.position.copy(this.jobs.samPose.p).add(_v.set(0, -0.2, 0.42));
    this.samLight.intensity = 0.9 * this.jobs.samGlow.value * float;
    // Your lamp: over the table by day's end, or the bubble's light at 3am.
    if (n3 > 0.01) {
      this.youLight.position.set(17, 2.9, 1.0);
      this.youLight.color.setRGB(0.75, 0.68, 1);
      this.youLight.intensity = 16 * n3;
    } else {
      this.youLight.position.set(LAMP.x, LAMP.y - 0.1, LAMP.z);
      this.youLight.color.setRGB(1, 0.72, 0.42);
      this.youLight.intensity = d ? 2.2 * six * this.newLine.lamp : 0;
    }

    LIT.uLit.value = 0.36 * n3;
    const w = smooth(wave);
    const dim = 1 - 0.94 * n3;
    // The air: thick and blue-black over the sea by night, thin and bright by day.
    // (From far back there is more of it in the way than an eye would allow: it thins, and the hall keeps its blacks.)
    const thin = lerp(1, 0.5, smooth(range(this.cam.eye.z, 11, 27)));
    LIGHT.uAir.value.set(lerp(0.034, 0.004, w) * thin, lerp(0.2, 0.12, w), -1, lerp(0.006, 0.0022, w) * thin);
    LIGHT.uAirLo.value.setRGB(lerp(0.031, 0.52 - 0.04 * six, w) * dim, lerp(0.034, 0.53 - 0.03 * six, w) * dim, lerp(0.041, 0.555, w) * dim);
    LIGHT.uAirHi.value.setRGB(lerp(0.0075, 0.44, w) * dim, lerp(0.0085, 0.46, w) * dim, lerp(0.0115, 0.5, w) * dim);
    LIGHT.uAirGlow.value.setRGB(lerp(0.036, 0.06, w) * dim, lerp(0.038, 0.06, w) * dim, lerp(0.045, 0.06, w) * dim);
    const wu = this.wall.u;
    wu.uTopL.value.setRGB(0.5, 0.53, 0.6).multiplyScalar(0.62 * on + 0.12 + 0.6 * float);
    wu.uLampL.value.setRGB(1.0, 0.72, 0.45).multiplyScalar(0.68);
    wu.uGlow.value = 0.62 * on + 0.06;
    wu.uSky.value.setRGB(lerp(0.42, 0.35, six), lerp(0.435, 0.385, six), 0.47).multiplyScalar(dim);
    wu.uSun.value.setRGB(lerp(0.8, 0.95, six), lerp(0.77, 0.7, six), lerp(0.7, 0.42, six)).multiplyScalar(dim);
    wu.uMoon.value = 1.5 * n3;
    this.floor.u.uMirror.value = this.mirror ? 1 : 0;
  }

  /* ---- the picture --------------------------------------------------- */

  private look(P: number) {
    const g = this.grade;
    const w = smooth(range(P, ...B.wave));
    const n3 = nightAt(P);
    g.exposure = lerp(1.3, 0.98, w) * (1 + 0.3 * n3);
    g.bloom = lerp(0.55, 0.22, w) + 0.3 * n3;
    g.threshold = lerp(1.0, 1.25, w);
    g.vignette = lerp(0.3, 0.12, w);
    g.grain = lerp(0.03, 0.012, w);
    g.contrast = lerp(0.2, 0.22, w);
    g.sat = lerp(1.0, 1.02, w);
    g.split = lerp(0.1, 0, w);
    g.shadow.set(-0.08, -0.02, 0.1);
    g.high.set(0.22, 0.08, -0.2);
    g.fill = smooth(range(P, B.end[0], B.end[1])) * 0.9;
    g.fillColor.set(0.965, 0.961, 0.949);
    g.paper = smooth(range(P, B.end[1] - 0.5, B.end[1] - 0.02));
    const six = smooth(range(P, 25.7, 26.2));
    const on = 1 - smooth(range(P, B.lampsOut[0], B.lampsOut[1]));
    const far = lerp(1, 0.66, smooth(range(this.cam.eye.z, 11, 27)));
    g.shafts = 1 - smooth(range(P, B.end[0], B.end[1]));
    g.lampAir.set(1, 0.8, 0.58).multiplyScalar(0.034 * Math.max(on, 0.95 * this.eye_) * far);
    g.sunAir.set(1, lerp(0.95, 0.8, six), lerp(0.86, 0.56, six)).multiplyScalar(lerp(0.0055, 0.011, six) * (1 - 0.97 * n3));
  }

  /* ---- the pointer --------------------------------------------------- */

  private ray = new THREE.Raycaster();
  private lastWall = V(0, 0, 0);
  private pointer(p: { x: number; y: number; has: boolean }, P: number, dt: number) {
    this.touch.w *= Math.exp(-dt * 2.4);
    if (!p.has) {
      this.hover = null;
      return;
    }
    this.ray.setFromCamera(_v2.set(p.x, p.y), this.camera);
    let best: PartId | null = null;
    let bd = Infinity;
    const hit = _v;
    for (const part of this.parts) {
      if (P < part.on[0] || P > part.on[1]) continue;
      if (this.ray.ray.intersectBox(part.box, hit)) {
        const d = hit.distanceTo(this.camera.position);
        if (d < bd) {
          bd = d;
          best = part.id;
        }
      }
    }
    this.hover = best;
    // The wall's plates stir where the pointer passes over them.
    if (!best && dt > 0 && !this.reduced) {
      const r = this.ray.ray;
      const g = (-0.9 - r.origin.y) / r.direction.y;
      if (r.direction.y < -0.02 && g > 0 && g < 60) {
        r.at(g, hit);
        const v = Math.hypot(hit.x - this.touch.x, hit.z - this.touch.z) / Math.max(dt, 0.008);
        this.touch.set(hit.x, hit.y, hit.z, Math.max(this.touch.w, v > 1.5 && v < 300 ? Math.min(1, v / 16) : 0));
      }
      const t = (WALL_Z - r.origin.z) / r.direction.z;
      if (t > 0) {
        r.at(t, hit);
        const v = hit.distanceTo(this.lastWall) / Math.max(dt, 0.008);
        if (v > 1.5 && v < 400) this.wall.stir(hit.x, hit.y, Math.min(1, v / 22));
        this.lastWall.copy(hit);
      }
    }
  }

  render(time: number) {
    this.wall.step(this.gl);
    this.sea.step(this.gl);
    if (this.mirror && this.floor.mesh.visible) {
      const vis = this.hideInMirror.map((o) => o.visible);
      for (const o of this.hideInMirror) o.visible = false;
      const auto = this.gl.shadowMap.autoUpdate;
      this.mirror.render(this.gl, this.scene, this.camera, this.floor.u.uMirrorM.value);
      // (The shadow map was drawn with it; the frame itself uses the same one.)
      this.gl.shadowMap.autoUpdate = false;
      this.hideInMirror.forEach((o, i) => (o.visible = vis[i]));
      this.post.render(this.gl, this.scene, this.camera, this.grade, time);
      this.gl.shadowMap.autoUpdate = auto;
      return;
    }
    this.post.render(this.gl, this.scene, this.camera, this.grade, time);
  }
}

function blackTex() {
  const t = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1);
  t.needsUpdate = true;
  return t;
}
const _v = new THREE.Vector3();
const _from = new THREE.Vector3();
const _v2 = new THREE.Vector2();
const _r = new THREE.Vector3();
const _up = new THREE.Vector3(0, 1, 0);
const _x = new THREE.Vector3();
const _y = new THREE.Vector3();
const _z = new THREE.Vector3();
const _white = new THREE.Color(1, 1, 1);
