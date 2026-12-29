// The moving footage and the numbers the page counts it with. The clips are cut by tools/cut.py
// and the sheets packed by tools/cast.py; the page finds its way in them by the tables in
// src/content. When one changes without the other, this says so.
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { PLAYS, SHEETS, WALL } from "../src/content/cast.mjs";
import { FIRST, FPS, KINDS } from "../src/content/kinds.mjs";
import { BEATS, CAPTIONS, CUTS, END, STOP } from "../src/content/reel.mjs";

const quiet = { matches: false, addEventListener() {} };
Object.assign(globalThis, { matchMedia: () => quiet, addEventListener() {}, scrollY: 0 });
const { around, bill } = await import("../src/js/around.js");

const file = (name) => readFileSync(new URL(`../public/${name}`, import.meta.url));
/** Every box of this name in an mp4, wherever it lies. */
function boxes(b, name, from = 0, to = b.length, found = []) {
  for (let i = from; i + 8 <= to; ) {
    const size = b.readUInt32BE(i) || to - i, kind = b.toString("latin1", i + 4, i + 8);
    if (kind === name) found.push(b.subarray(i + 8, i + size));
    if (["moov", "trak", "mdia", "minf", "stbl"].includes(kind)) boxes(b, name, i + 8, i + size, found);
    i += Math.max(8, size);
  }
  return found;
}
/** What an mp4 says about itself: its picture's size, how many frames, and how long. */
function film(name) {
  const b = file(`video/${name}`), track = boxes(b, "trak").find((t) => boxes(t, "hdlr")[0].toString("latin1", 8, 12) === "vide");
  const head = boxes(track, "tkhd")[0], time = boxes(track, "mdhd")[0], late = time[0] ? 20 : 12, order = b.toString("latin1");
  return {
    w: head.readUInt32BE(head.length - 8) / 65536, h: head.readUInt32BE(head.length - 4) / 65536,
    frames: boxes(track, "stts").flatMap((t) => Array.from({ length: t.readUInt32BE(4) }, (_, i) => t.readUInt32BE(8 + i * 8))).reduce((n, k) => n + k, 0),
    seconds: (time[0] ? Number(time.readBigUInt64BE(late + 4)) : time.readUInt32BE(late + 4)) / time.readUInt32BE(late),
    sounds: boxes(b, "hdlr").some((t) => t.toString("latin1", 8, 12) === "soun"),
    early: order.indexOf("moov") < order.indexOf("mdat"),
  };
}
/** A webp's size: the canvas of an extended one, or the frame of a plain one. */
function picture(name) {
  const b = file(`img/${name}`), kind = b.toString("latin1", 12, 16);
  if (kind === "VP8X") return [b.readUIntLE(24, 3) + 1, b.readUIntLE(27, 3) + 1];
  if (kind === "VP8 ") return [b.readUInt16LE(26) & 0x3fff, b.readUInt16LE(28) & 0x3fff];
  const bits = b.readUInt32LE(21);
  return [(bits & 0x3fff) + 1, ((bits >> 14) & 0x3fff) + 1];
}

test("every film can start before all of it is here, and those nobody asked for make no sound", () => {
  for (const name of ["wall", "wall-small", "us", "talk", "voice", "song", "reel", "reel-small"]) {
    const f = film(`${name}.mp4`);
    assert.ok(f.early, `${name}.mp4 has its table at the end, so it can't start while it loads`);
    if (!name.startsWith("reel")) assert.ok(!f.sounds, `${name}.mp4 has a sound track nobody hears`);
  }
});

test("the wall's video has a cell for every clip that plays, and never runs out before the next cut", () => {
  const longest = Math.max(...BEATS.slice(1).map((c, i) => c - BEATS[i]));
  for (const c of BEATS) assert.ok(CUTS.includes(c) || CAPTIONS.some(([t]) => t === c), `${c} is no cut and no line of the reel`);
  for (const name of ["wall", "wall-small"]) {
    const f = film(`${name}.mp4`), { cols, rows, w, h } = SHEETS[name];
    assert.deepEqual([f.w, f.h], [cols * w, rows * h], `${name}.mp4 is ${f.w} by ${f.h}`);
    assert.equal(cols * rows, PLAYS.length);
    assert.ok(f.seconds >= longest, `${name}.mp4 runs ${f.seconds} s, the wall goes ${longest} s without a cut`);
  }
  assert.equal(film("wall.mp4").frames, film("wall-small.mp4").frames);
});

test("a clip on the wall starts on the still it replaces", () => {
  WALL.forEach(([sheet, cells, look, clip]) => {
    const { cols, rows } = SHEETS[sheet];
    for (const c of cells) assert.ok(c >= 0 && c < cols * rows, `${look} is in cell ${c} of ${cols * rows}`);
    if (clip >= 0) assert.deepEqual([sheet, cells], ["cast", [clip]], `${look} plays clip ${clip}`);
  });
  assert.deepEqual(WALL.map((x) => x[3]).filter((c) => c >= 0).sort((a, b) => a - b), PLAYS.map((_, i) => i), "each clip starts on one stone");
  const used = WALL.filter((x) => x[3] < 0).flatMap((x) => x[1]);
  assert.equal(new Set(used).size, used.length, "no still is on two stones");
});

test("in every shot all ten clips play, and none where it just was", () => {
  for (const [w, h, big] of [[1440, 900, true], [1366, 650, true], [2560, 1300, true], [390, 844, false], [768, 1024, false]]) {
    const pw = big ? Math.min(w * 0.24, 330) : Math.min(w * 0.62, 300), ph = (pw - 16) * 2.166 + 16, bar = big ? 64 : 60;
    const { near, pictures } = around({ w, h: big ? h : 448 + ph + 40, bar, foot: h - 76, big, ax: big ? w * 0.75 : w / 2, ay: big ? h / 2 : 448 + ph / 2, pw, ph, text: big ? w * 0.42 : w });
    const home = []; pictures.forEach(([, , , clip], j) => { if (clip >= 0) home[clip] = j; });
    const beside = home.map((j) => near[j].filter((k) => pictures[k][3] >= 0).map((k) => pictures[k][3])), rows = bill(beside, BEATS.length - 1);
    assert.equal(rows.length, BEATS.length - 1);
    assert.deepEqual(rows[0], PLAYS.map((_, i) => i), "the first shot is what the stills show");
    let alike = 0;
    rows.forEach((row, r) => {
      assert.equal(new Set(row).size, PLAYS.length, `shot ${r} shows a clip twice at ${w} by ${h}`);
      if (r) row.forEach((c, k) => assert.notEqual(c, rows[r - 1][k], `at ${w} by ${h} the cut to shot ${r} doesn't cut stone ${k}`));
      row.forEach((c, k) => { for (const j of beside[k]) if (PLAYS[c] === PLAYS[row[j]]) alike++; });
    });
    assert.ok(alike / 2 / rows.length <= 3, `${(alike / 2 / rows.length).toFixed(1)} pairs that look alike stand together in a shot at ${w} by ${h}`);
  }
});

test("the three kinds: every cut is where the film has it, and the words fit", () => {
  let still = 0;
  for (const [id, { clips, words }] of Object.entries(KINDS)) {
    const f = film(`${id}.mp4`), all = clips.reduce((a, b) => a + b, 0);
    assert.equal(f.frames, all, `${id}.mp4 has ${f.frames} frames, the page counts ${all}`);
    assert.ok(Math.abs(f.seconds - all / FPS) < 0.02, `${id}.mp4 runs ${f.seconds} s`);
    assert.equal(FIRST[id], still, `${id}'s first still`);
    still += clips.length;
    if (words) {
      words.forEach(([at], i) => { assert.ok(at < all && (!i || at - words[i - 1][0] >= 8), `“${words[i][1]}” is up for too short`); });
      assert.equal(words[0][0], 0);
    }
  }
  assert.equal(still, SHEETS.strips.cols, "a still for every clip, and none over");
});

test("the sheets are the size the page counts with", () => {
  for (const [name, { cols, rows, w, h }] of Object.entries(SHEETS)) if (!name.startsWith("wall")) assert.deepEqual(picture(`${name}.webp`), [cols * w, rows * h], `${name}.webp`);
});

test("the reel's table goes forward, and ends with the reel", () => {
  const f = film("reel.mp4");
  assert.ok(Math.abs(f.seconds - END) < 0.05 && STOP < END, `the reel runs ${f.seconds} s`);
  for (const row of [CUTS, CAPTIONS.map((c) => c[0])]) row.forEach((t, i) => assert.ok(i === 0 ? t === 0 : t > row[i - 1] && t <= END, `${t} comes after ${row[i - 1]}`));
});
