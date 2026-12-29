// The bar at the top: a line under it once the page moves, which part you are in, and a
// button that is quiet while the page shows a bigger one of its own.
import { $, $$, onFrame, view } from "./loop.js";
import { page } from "./page.js";

export function startTop() {
  const bar = $("[data-top]"), links = $$("nav a", bar).map((a) => [a, a.hash.slice(1)]);
  let down = null, now = null;
  onFrame(() => {
    const { y } = view;
    if (down !== y > 8) bar.toggleAttribute("data-down", (down = y > 8));
    const line = y + page.vh * 0.4, at = page.clips.findLast((c) => c.y0 <= line)?.id ?? "";
    if (at !== now) { now = at; for (const [a, id] of links) { if (id === at) a.setAttribute("aria-current", "true"); else a.removeAttribute("aria-current"); } }
    return false;
  });
  const seen = new Set();
  const watch = new IntersectionObserver((list) => {
    for (const e of list) { if (e.isIntersecting) seen.add(e.target); else seen.delete(e.target); }
    bar.toggleAttribute("data-quiet", seen.size > 0);
  }, { rootMargin: "-64px 0px -76px 0px" });
  $$("[data-get]", $("#main")).forEach((b) => watch.observe(b));
}
