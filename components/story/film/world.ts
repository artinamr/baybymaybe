import * as THREE from "three";
import { Post, makeGrade, type Grade } from "./post";
import { Wall, PLATES, WALL_Z, type Ripple } from "./wall";
import { Floor, Mirror, floorMat } from "./floor";
import { Tables, KIT_MATS } from "./tables";
import { OldLine, lampK } from "./oldline";
import { NewLine, SHELF } from "./newline";
import { Jobs, type Counts, type JobEvent } from "./jobs";
import { bakeEnvs } from "./envs";
import { Figure } from "./figure";
import { apply, blend, crank, newPose, stand, walk, pathLength } from "./people";
import { cameraSmooth, newCam, phoneAdjust } from "./camera";
import { COL, LIGHT, SOFT } from "./mats";
import { LAMPS, X, Z } from "./line";
import { B, hoursAt } from "./script";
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
const HUB = V(X.wheel, 1.25, Z.wheel);
const OWNER_OLD = V(24.4, 0.05, Z.owner);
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
  camOverride: { eye: { x: number; y: number; z: number }; at: { x: number; y: number; z: number }; fov: number } | null = null;
  readonly parts: { id: PartId; box: THREE.Box3; on: [number, number] }[] = [];

  private gl: THREE.WebGLRenderer;
  private floor: Floor;
  private mirror: Mirror | null;
  private tables: Tables;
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
    this.camera = new THREE.PerspectiveCamera(36, 16 / 9, 0.1, 160);
    this.camera.layers.enable(SOFT);
    this.camera.layers.enable(PLATES);
    this.post = new Post(4, 6, opts.quality > 0);
    this.env = bakeEnvs(gl);
    this.scene.environment = this.env.night;
    this.scene.background = new THREE.Color(0, 0, 0);
    this.scene.fog = new THREE.Fog(0x000000, 30, 90);

    this.floor = new Floor();
    this.scene.add(this.floor.mesh);
    this.mirror = opts.quality > 0 ? new Mirror(opts.quality > 1 ? 0.5 : 0.4) : null;
    this.floor.u.tMirror.value = this.mirror?.rt.texture ?? blackTex();
    this.floor.u.uMirror.value = this.mirror ? 1 : 0;

    this.wall = new Wall();
    this.scene.add(this.wall.group);

    this.tables = new Tables(floorMat(this.floor.u));
    this.jobs = new Jobs(this.scene);
    this.jobs.still = opts.reduced;
    this.jobs.mirrorCam = this.mirror?.cam ?? null;
    this.sim = this.jobs.counts;
    this.oldLine = new OldLine(this.tables, this.jobs.travel);
    this.newLine = new NewLine(this.scene, this.tables);
    this.scene.add(this.tables.root, this.oldLine.over, this.owner.root);
    this.hideInMirror = [this.floor.mesh, ...this.tables.list.map((t) => t.slab)];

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
    this.screenLight = new THREE.PointLight(0xdfe8ff, 0, 9, 1.7);
    this.samLight = new THREE.PointLight(0xff8a2e, 0, 2.6, 1.8);
    this.youLight = new THREE.PointLight(0xffc48a, 0, 5, 1.7);
    this.scene.add(this.screenLight, this.samLight, this.youLight);
    // Everything is placed once a frame (at the end of `update`), not once for each time the scene is drawn.
    this.scene.matrixWorldAutoUpdate = false;

    const box = (id: PartId, c: THREE.Vector3, s: THREE.Vector3, on: [number, number]) => this.parts.push({ id, box: new THREE.Box3().setFromCenterAndSize(c, s), on });
    const OLD: [number, number] = [0, 15];
    const NEW: [number, number] = [18, 27.9];
    box("phone", V(X.gate, 2, 0), V(0.4, 3.9, 2.0), OLD);
    box("inbox", V(X.tray, 1.4, 0), V(1.7, 2.8, 1.3), OLD);
    for (const x of X.beds) box("admin", V(x, 1.4, 0.2), V(1.7, 2.8, 1.5), OLD);
    box("ending", V(44.4, 1.2, 0.4), V(3.4, 2.4, 2.2), OLD);
    box("owner", V(24.6, 1.1, 2.95), V(1.8, 2.2, 1.0), OLD);
    box("site", V(X.gate, 2, 0), V(0.4, 3.9, 2.0), NEW);
    box("reply", V(X.tray, 3.0, -1.1), V(3.9, 2.4, 0.4), NEW);
    box("shelf", V(SHELF.x, 0.95, SHELF.z), V(1, 0.6, 0.5), NEW);
    box("booking", V(X.beds[0], 2.9, -1.14), V(3, 2.2, 0.4), NEW);
    box("quote", V(X.beds[1], 2.9, -1.14), V(3, 2.2, 0.4), NEW);
    box("invoice", V(X.beds[2], 2.9, -1.14), V(3, 2.2, 0.4), NEW);
    box("followup", V(41.05, 3.0, -1.1), V(3.5, 2.2, 0.4), NEW);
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
    LIGHT.uSpread.value = P > B.wave[0] - 0.02 && P < B.wave[1] ? 1 : 0;
    LIGHT.uDayR.value = spread * 64;
    const env = P > B.lampsOut[1] + 0.02 && P < B.wave[0] ? this.env.night : P < B.wave[0] ? this.env.night : this.env.day;
    if (this.scene.environment !== env) this.scene.environment = env;

    /* things */
    this.tables.update(spread, range(P, ...B.grow));
    this.floor.wave(spread);
    this.jobs.update({ P, prevP: this.prevP < 0 ? P : this.prevP, dt, time, snap, viewX: view.x });
    this.events = this.jobs.events;
    this.oldLine.update(P, time, dt, this.jobs, snap);
    if (P >= B.wave[0] - 0.1) this.newLine.update(P, time, 0.93);
    this.newLine.beam.visible = P > B.wave[0] + 0.24;
    this.people(P, time);
    this.face(P, hours);
    this.wall.wave(wave >= 1 ? 1 : spread);
    this.lights(P, time, wave);
    this.wall.update(dt, time, snap, this.reduced ? 0 : 1);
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
      c.ppx = c.ppy = 0.5;
      c.dof = 0;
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
    this.grade.focus = dist;
    this.grade.aperture = Math.max(0, c.dof);
  }

  /* ---- the one who runs it ------------------------------------------ */

  private people(P: number, time: number) {
    const a = this.poseA;
    const b = this.poseB;
    if (P < B.wave[0] + 0.12) {
      // At the wheel, all day and all night.
      const tired = smooth(range(P, 5, 14));
      crank(a, OWNER_OLD, HUB, 0.3, -this.oldLine.angle, time, tired);
      const off = smoother(range(P, B.handsOff[0], B.handsOff[1] + 0.05));
      if (off > 0) {
        const up = smooth(range(P, B.rise[0], B.rise[0] + 0.4));
        stand(b, OWNER_OLD, lerp(Math.PI / 2, 0.55, smooth(range(P, B.handsOff[1], B.rise[0] + 0.1))), time, V(24.9, lerp(1.35, 3.4, up), 7));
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
    if (P < B.nLeave[0]) {
      const look = P < 18 ? V(24.6, 3.6, 0) : P < 25.7 ? V(26.6, 1.3, 0) : V(25.5, 0.9, 3.3);
      const yaw = P < 18 ? Math.PI * 0.86 : P < 25.7 ? Math.PI * 0.7 : SIX_YAW;
      stand(a, OWNER_NEW, yaw, time, look);
      // Six o'clock: a hand to the lamp.
      const k = smoother(range(P, B.nLamp - 0.2, B.nLamp - 0.02)) * (1 - smoother(range(P, B.nLamp + 0.03, B.nLeave[0] - 0.01)));
      if (k > 0) {
        const h = a.hands[0];
        h.p.lerp(_v.set(25.36, 1.16, 2.9), k);
      }
      apply(this.owner, a);
      return;
    }
    const path = [OWNER_NEW, V(24.4, 0, 4.2), V(20.6, 0, 6.4), V(10.5, 0, 9.4)];
    const s = smoother(range(P, B.nLeave[0], B.nLeave[1] + 0.5)) * pathLength(path) * 0.86;
    walk(b, path, s, time, 0);
    stand(a, OWNER_NEW, SIX_YAW, time, V(25.5, 0.9, 3.3));
    blend(a, b, smooth(range(P, B.nLeave[0], B.nLeave[0] + 0.1)), this.pose);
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
    if (P < 0.62) return say("The quiet leak", 9.2, 7.1, 3.5, -14, 0.03);
    if (P < B.tap) return clear(9, 0.03);
    // The seconds, over the phone; then how many did not wait.
    if (P < 3.12) return say(`${Math.min(3, 1 + Math.floor((P - B.tap) / 0.17))}s`, 9.7, 3.55, 1.95);
    if (P < 3.98) return say("53%", 1.3, 3.75, 2.3);
    if (P < 5.0) return clear(7);
    // The night, on the wall: the time, and the moon going over.
    if (P < 7.92) {
      // A few hours at a time, each long enough to be read.
      const morning = P >= B.night[1];
      const label = P < B.night[0] ? "7:40pm" : morning ? "9:13am" : hours < 21.3 ? "8pm" : hours < 24.2 ? "11pm" : hours < 27.4 ? "2am" : hours < 30.8 ? "4am" : "8am";
      const k = clamp01((hours - 20) / 10.5);
      const moon = !morning && hours > 20 && hours < 30.6;
      const mx = Math.round(lerp(7.5, 27, k) / 0.64) * 0.64;
      const my = 9.0 + Math.sin(k * Math.PI) * 2.6;
      // In the morning the shot is closer: the time stands beside the pile.
      if (morning) return say("9:13", 14.6, 4.9, 2.3);
      return w.show(
        `${label}|${moon ? mx : ""}${f}`,
        (p) => {
          p.text(label, 14.6, 6.7, 2.9);
          if (moon) {
            p.disc(mx, my, 0.95);
            p.disc(mx - 0.55, my + 0.3, 0.8, false);
          }
        },
        17,
        0.02
      );
    }
    // At the desk it has nothing to say; it only feels the stamps come down. And after the job is paid: nothing.
    if (P < 13.92) return clear(P < 11 ? 17 : 37, 0.02);
    if (P < 14.88) return say("11:47pm", 24.4, 7.4, 4.6, 24, 0.012);
    if (P < B.back[0]) return clear(24, 0);
    // The evening runs back, in turns slow enough for the plates to say each one.
    if (P < 18.06) {
      const q = range(P, B.back[0], B.back[1] - 0.06);
      const back = ["11:47pm", "10:25pm", "9:10pm", "8:15pm", "7:38pm"];
      return say(back[Math.min(4, Math.floor(q * 4 + 1e-6))], 24.4, 7.4, 4.6, 24, 0.005);
    }
    // By day the line speaks for itself, and the wall answers it in ripples. One night: the moon, going over.
    if (P > B.nNight[0] && P < B.nMorning)
      return w.show(
        `moon${f}`,
        (p) => {
          p.disc(22.0, 5.1, 1.15);
          p.disc(22.65, 5.5, 1.0, false);
        },
        12
      );
    if (P < 26.86) return clear(P < 24 ? 12 : 30, 0.02);
    if (P < 28.2) return say("6:00pm", 24.4, 7.4, 4.6, 24, 0.012);
    return clear(24, 0.02);
  }

  /* ---- light -------------------------------------------------------- */

  private lights(P: number, time: number, wave: number) {
    LAMPS.forEach((_, i) => {
      LIGHT.uPools.value[i].w = lampK(i, P, time);
    });
    const on = 1 - smooth(range(P, B.lampsOut[0], B.lampsOut[1]));
    const float = smooth(range(P, B.lampsOut[1], B.rise[1])) * (1 - smooth(range(P, B.wave[0], B.wave[1])));
    const d = P >= B.wave[0] ? 1 : 0;
    // 3am, in the new place: the lights go down; the answer does not.
    const n3 = smooth(range(P, B.nNight[0] - 0.02, B.nNight[1])) * (1 - smooth(range(P, B.nMorning, B.nMorning + 0.16)));
    const six = smooth(range(P, 25.7, 26.2));
    const dark = smooth(range(P, B.nLamp, B.nLeave[0] + 0.2)) * (1 - smooth(range(P, 28.0, 28.7)));

    LIGHT.uFill.value = 0.02 * on + 0.42 * float;
    this.scene.environmentIntensity = d ? lerp(lerp(0.5, 0.12, n3), 0.4, Math.max(six * 0.6, dark)) : 0.62 * on + 0.1 + 0.7 * float;

    const s = this.sun;
    const t = s.target.position;
    const c = this.cam;
    // The shadow map follows the view: tight when close, wide for the hall.
    const reach = Math.min(26, Math.max(7.5, c.eye.distanceTo(c.at) * 0.72));
    this.reach = Math.max(reach, this.sun.shadow.camera.right);
    const snapTo = (v: number) => Math.round(v * 2) / 2;
    t.set(snapTo(lerp(c.at.x, c.eye.x, 0.12)), 0, snapTo(lerp(c.at.z, c.eye.z, 0.1)));
    if (d) {
      // While the year goes by, the shadows go round.
      const y = range(P, B.nYear[0], B.nYear[1] + 0.02);
      const days = this.reduced || y <= 0 || y >= 1 ? 0 : (((y * 4 + 0.5) % 1) - 0.5) * smooth(y * 6) * smooth((1 - y) * 6);
      const low = Math.max(six, 0);
      _v.set(lerp(-10, -17, low) + days * 26, lerp(17, 9.5, low), 9).normalize();
      LIGHT.uSunDir.value.copy(_v);
      s.position.copy(t).addScaledVector(_v, 24);
      s.color.setRGB(1, lerp(0.985, 0.84, six), lerp(0.96, 0.6, six));
      s.intensity = lerp(3.5 + 1.1 * six, 0.08, n3) * (1 - 0.25 * Math.min(1, Math.abs(days) * 2));
    } else {
      s.position.set(t.x + 2, 19, t.z + 11);
      s.color.copy(COL.tungsten).lerp(_white, 0.25 + 0.5 * float);
      s.intensity = 5.2;
    }
    const sc = s.shadow.camera;
    if (Math.abs(sc.right - reach) > 0.2) {
      sc.left = -reach;
      sc.right = reach;
      sc.top = reach;
      sc.bottom = -reach;
      sc.updateProjectionMatrix();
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
      this.youLight.position.set(25.43, 1.05, 2.9);
      this.youLight.color.setRGB(1, 0.72, 0.42);
      this.youLight.intensity = d ? 2.2 * six * this.newLine.lamp : 0;
    }

    const bg = this.scene.background as THREE.Color;
    const w = smooth(wave);
    const dim = 1 - 0.86 * n3;
    bg.setRGB(lerp(0.0035, 0.72, w) * dim, lerp(0.0036, 0.715, w) * dim, lerp(0.0045, 0.7, w) * dim);
    (this.scene.fog as THREE.Fog).color.copy(bg);
    (this.scene.fog as THREE.Fog).near = lerp(26, 34, w);
    (this.scene.fog as THREE.Fog).far = lerp(74, 110, w);
    this.wall.colours(w, d ? 0.0 : 0.4 * on + 0.03, wave >= 1, 1.1 * n3);
    this.floor.u.uMirror.value = this.mirror ? 1 : 0;
  }

  /* ---- the picture --------------------------------------------------- */

  private look(P: number) {
    const g = this.grade;
    const w = smooth(range(P, ...B.wave));
    const n3 = smooth(range(P, B.nNight[0] - 0.02, B.nNight[1])) * (1 - smooth(range(P, B.nMorning, B.nMorning + 0.16)));
    g.exposure = lerp(1.18, 1.0, w) * (1 + 0.5 * n3);
    g.bloom = lerp(0.55, 0.22, w) + 0.3 * n3;
    g.threshold = lerp(1.0, 1.25, w);
    g.vignette = lerp(0.42, 0.1, w);
    g.grain = lerp(0.045, 0.018, w);
    g.aberration = 0.3;
    g.contrast = lerp(0.12, 0.06, w);
    g.sat = lerp(1.0, 1.02, w);
    g.split = lerp(0.35, 0, w);
    g.shadow.set(-0.22, -0.02, 0.26);
    g.high.set(0.22, 0.08, -0.2);
    g.lift.set(0, 0, 0);
    g.gamma.set(1, 1, 1);
    g.gain.set(1, 1, 1);
    // The silence: the room goes down to almost nothing.
    g.black = 0;
    g.fill = smooth(range(P, B.end[0], B.end[1])) * 0.9;
    g.flashColor.set(0.965, 0.961, 0.949);
    g.paper = smooth(range(P, B.end[1] - 0.5, B.end[1] - 0.02));
    g.flash = 0;
    g.ao = lerp(0.85, 0.7, w);
  }

  /* ---- the pointer --------------------------------------------------- */

  private ray = new THREE.Raycaster();
  private lastWall = V(0, 0, 0);
  private pointer(p: { x: number; y: number; has: boolean }, P: number, dt: number) {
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
    if (this.mirror) {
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
const _v2 = new THREE.Vector2();
const _r = new THREE.Vector3();
const _up = new THREE.Vector3(0, 1, 0);
const _white = new THREE.Color(1, 1, 1);
export { KIT_MATS };
