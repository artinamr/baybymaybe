import { make, run, wheel, native, touch, key, window, page, f, film, T } from "./sim.mjs";
// A: past the film's end.
{
  const c = make();
  c.jump(29.6);
  run(c, 1.5);
  console.log("at the end: P", f(c.P), "Ps", f(c.Ps));
  let max = 0;
  for (let i = 0; i < 40; i++) { wheel(120); run(c, 0.1, () => (max = Math.max(max, window.scrollY / 900))); }
  run(c, 2);
  console.log("40 notches of the wheel in 4 s: P", f(c.P), "page", f(window.scrollY / 900), "farthest", f(max), "of", f(page.height() / 900 - 1));
}
{
  const c = make();
  c.jump(29.6);
  run(c, 1.5);
  native(36.5 * 900);
  run(c, 0.05);
  console.log("#contact pressed (the browser jumps to 36.5): two frames later the page is at", f(window.scrollY / 900));
  run(c, 1.5);
  console.log("  1.5 s later", f(window.scrollY / 900));
}
{
  const c = make({ w: 390, h: 740 });
  c.jump(29.6);
  run(c, 1.5);
  touch("touchstart", 600);
  let y = window.scrollY;
  for (let i = 1; i <= 20; i++) { touch("touchmove", 600 - i * 25); native(y + i * 25); run(c, 1 / 60); }
  console.log("a finger, still down:", f(window.scrollY / 740));
  touch("touchend");
  // inertia: the browser goes on
  let v = 25;
  for (let i = 0; i < 60; i++) { native(window.scrollY + v); v *= 0.95; run(c, 1 / 60); }
  console.log("lifted, with its inertia:", f(window.scrollY / 740));
}
{
  const c = make();
  c.jump(29.6);
  run(c, 1.5);
  for (const k of ["ArrowDown", "PageDown", " ", "End"]) {
    const e = key(k);
    run(c, 1.5);
    console.log("at the end, key", JSON.stringify(k), "taken from the browser:", e.defaultPrevented, "page", f(window.scrollY / 900));
  }
}
