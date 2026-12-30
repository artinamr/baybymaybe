import { make, run, frame, wheel, key, pointer, touch, native, stage, window, f, film, tl } from "./sim.mjs";
const at = (c) => `P ${f(c.P)} Ps ${f(c.Ps)}`;
// E1: the picture dragged by a mouse, 300 px up in half a second (a move a frame).
for (const [px, s] of [[300, 0.5], [600, 1.5]]) {
  const c = make({ alone: false });
  c.jump(5.98);
  run(c, 1);
  pointer("pointerdown", { clientY: 700 }, stage);
  const n = Math.round(s * 60);
  for (let i = 1; i <= n; i++) { pointer("pointermove", { clientY: 700 - (px * i) / n }); frame(c); }
  const held = at(c);
  run(c, 0.6);
  const rest = at(c);
  pointer("pointerup", {});
  run(c, 6);
  console.log(`dragged ${px} px in ${s} s from 5.98: ${held}; held still ${rest}; it should have gone ${f((px * 2.2) / 900)} screens; let go, after 6 s ${at(c)}`);
}
// E2: a finger's swipe on the picture ends in pointercancel. Afterwards: does the film go on by itself by day?
for (const cancelled of [false, true]) {
  const c = make({ w: 390, h: 740 });
  c.jump(17.9);
  run(c, 1);
  touch("touchstart", 500);
  pointer("pointerdown", { pointerType: "touch", clientY: 500, pointerId: 5 }, stage);
  pointer("pointermove", { pointerType: "touch", clientY: 490, pointerId: 5 });
  const y = window.scrollY;
  for (let i = 1; i <= 6; i++) { touch("touchmove", 490 - i * 8); native(y + i * 8); frame(c); }
  pointer(cancelled ? "pointercancel" : "pointerup", { pointerType: "touch", pointerId: 5 });
  touch("touchend");
  run(c, 30);
  console.log(`a finger's swipe by day, the pointer ${cancelled ? "cancelled (as browsers do when they scroll)" : "lifted"}: 30 s later ${at(c)}, playing ${film.playing}, still dragging ${!!c.drag}`);
}
// E3: ...and then a mouse on the same machine is moved, no button down.
{
  const c = make({ alone: false });
  c.jump(17.98);
  run(c, 1);
  pointer("pointerdown", { pointerType: "touch", clientY: 500, pointerId: 5 }, stage);
  pointer("pointercancel", { pointerType: "touch", pointerId: 5 });
  run(c, 2);
  const was = at(c);
  for (let i = 1; i <= 60; i++) { pointer("pointermove", { buttons: 0, clientY: 500 - i * 5 }); frame(c); }
  run(c, 1);
  console.log(`a touch, then a mouse moved 300 px with no button down: from ${was} to ${at(c)}`);
}
// E4: a wheel's stop between far rests.
for (const [P, dir] of [[28.2, 1], [28.3, 1], [28.5, 1], [29.1, -1], [29.2, -1]]) {
  const c = make();
  c.jump(P);
  c.dir = dir;
  c.lastInput = -1e9;
  run(c, 12);
  console.log(`left at ${P}, going ${dir > 0 ? "on" : "back"}: 12 s later ${at(c)}, playing ${film.playing}`);
}
