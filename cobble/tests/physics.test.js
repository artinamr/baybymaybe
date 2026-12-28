import test from "node:test";
import assert from "node:assert/strict";
import { hull, outline, pebble, world } from "../src/js/physics.js";

const pile = (n, W = 900, floor = 800, w = 104, h = 76) => {
  const p = world();
  p.wall(0, -1, -floor); p.wall(1, 0, 0); p.wall(-1, 0, -W);
  for (let i = 0; i < n; i++) p.add({ pts: outline(pebble(i + 1), w / 2, h / 2), x: 90 + ((i * 271) % (W - 180)), y: floor - 120 - i * 70, a: (i % 5) * 0.3 - 0.6 });
  return p;
};
test("an outline is convex and faces out", () => {
  for (let s = 0; s < 40; s++) {
    const p = outline(pebble(s), 50, 36);
    assert.ok(p.length >= 9);
    const w = world(), b = w.add({ pts: p, x: 0, y: 0 });
    b.wn.forEach(([nx, ny], i) => { for (const [x, y] of b.wp) assert.ok((x - b.wp[i][0]) * nx + (y - b.wp[i][1]) * ny < 1e-6); });
    assert.ok(b.r < 66 && b.m > 0);
  }
});
test("a pile comes to rest on the floor, sleeps, and nothing sinks in", () => {
  const p = pile(20);
  let t = 0;
  while (!p.asleep && t < 12) { p.tick(1 / 60); t += 1 / 60; }
  assert.ok(p.asleep, `still moving after ${t.toFixed(1)} s`);
  assert.ok(t < 6, `took ${t.toFixed(1)} s`);
  for (const b of p.bodies) { assert.ok(Math.max(...b.wp.map((q) => q[1])) < 802, "through the floor"); assert.ok(b.x > 0 && b.x < 900); }
  assert.ok(p.overlap() < 2.5, `overlap ${p.overlap().toFixed(2)}`);
});
test("asleep costs nothing and stays put", () => {
  const p = pile(12);
  p.settle(10);
  const was = p.bodies.map((b) => [b.x, b.y, b.a]);
  for (let i = 0; i < 100; i++) assert.equal(p.tick(1 / 60), false);
  assert.deepEqual(p.bodies.map((b) => [b.x, b.y, b.a]), was);
});
test("the same start gives the same pile", () => {
  const a = pile(15), b = pile(15);
  a.settle(); b.settle();
  assert.deepEqual(a.bodies.map((x) => [x.x, x.y]), b.bodies.map((x) => [x.x, x.y]));
});
test("you can pick a stone up, and it follows the pointer", () => {
  const p = pile(8);
  p.settle(10);
  const b = p.bodies[7], id = p.at(b.x, b.y);
  assert.equal(id, b);
  p.grab(b, b.x, b.y);
  for (let i = 0; i < 90; i++) { b.hold.x = 450; b.hold.y = 300; p.tick(1 / 60); }
  assert.ok(Math.hypot(b.x - 450, b.y - 300) < 40, `at ${b.x.toFixed(0)}, ${b.y.toFixed(0)}`);
  b.hold = null;
  let t = 0;
  while (!p.asleep && t < 8) { p.tick(1 / 60); t += 1 / 60; }
  assert.ok(p.asleep);
});
test("a weighted body stands itself up", () => {
  const p = world();
  p.wall(0, -1, -400);
  const pts = hull([[-40, 20], [40, 20], [38, -10], [24, -44], [0, -50], [-24, -44], [-38, -10]]);
  const b = p.add({ pts, x: 0, y: 300, a: 1.4, upright: 90 });
  for (let i = 0; i < 400; i++) p.tick(1 / 60);
  assert.ok(Math.abs(Math.atan2(Math.sin(b.a), Math.cos(b.a))) < 0.12, `leans ${b.a.toFixed(2)}`);
});
