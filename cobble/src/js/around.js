// The wall round the phone at the top of the page: twenty stones, and whose picture is in
// which. The film (stage.js) sets it moving; without the film still.js draws it once.
import { PLAYS, WALL } from "../content/cast.mjs";
import { clamp } from "./loop.js";
import { wall } from "./wall.js";

/** Swap two at a time for as long as that helps. */
export function better(list, helps) {
  for (let pass = 0, any = true; any && pass < 12; pass++) {
    any = false;
    for (let i = 0; i < list.length; i++) for (let j = i + 1; j < list.length; j++) if (helps(i, j)) { [list[i], list[j]] = [list[j], list[i]]; any = true; }
  }
}

/** `w`, `h`: the stage. `bar`, `foot`: what can be seen of it. `ax`, `ay`, `pw`, `ph`: the
 *  phone's middle and size. `text`: where the headline ends. `ends`: where the wall does. */
export function around({ w, h, bar, foot, big, ax, ay, pw, ph, text, ends = Math.max(h + 70, ay + ph / 2 + 30) }) {
  const n = WALL.length, joint = big ? clamp(w * 0.007, 9, 16) : 8, round = big ? clamp(w * 0.019, 22, 44) : 20;
  // On a wide screen it runs off the right side; on a phone, off both.
  const box = big
    ? [Math.min(Math.max(w * 0.46, text + 24), ax - pw / 2 - 96), bar + 6, w + clamp(w * 0.07, 60, 160), ends]
    : [-w * 0.16, ay - ph / 2 - 6, w * 1.16, ends];
  const hole = [ax - pw / 2 - 2, box[1] - 1, ax + pw / 2 + 2, ay + ph / 2 + 2];
  const stones = wall({ box, hole, see: [box[0], box[1], w, foot], n, joint, round });
  const area = ((box[2] - box[0]) * (box[3] - box[1]) - (hole[2] - hole[0]) * (hole[3] - hole[1])) / n;

  // The best pictures on the biggest stones, and no two alike side by side.
  const seen = (s) => Math.max(0, Math.min(s.x + s.right, w) - Math.max(s.x + s.left, 0)) * Math.max(0, Math.min(s.y + s.down, foot) - Math.max(s.y + s.up, bar));
  const size = stones.map(seen), wear = [];
  stones.map((_, i) => i).sort((p, q) => size[q] - size[p]).forEach((i, k) => { wear[i] = k; });
  const near = stones.map((p, i) => stones.map((_, j) => j).filter((j) => j !== i && Math.hypot(p.x - stones[j].x, p.y - stones[j].y) < (p.w + stones[j].w) * 0.62));
  const clash = (i) => near[i].reduce((k, j) => k + (WALL[wear[i]][2] === WALL[wear[j]][2] ? 40 : 0), 0);
  const plain = (i) => (wear[i] * size[i]) / (area * 0.6);
  better(wear, (i, j) => { const was = clash(i) + clash(j) + plain(i) + plain(j); [wear[i], wear[j]] = [wear[j], wear[i]]; const is = clash(i) + clash(j) + plain(i) + plain(j); [wear[i], wear[j]] = [wear[j], wear[i]]; return is < was - 0.01; });
  return { stones, pictures: wear.map((k) => WALL[k]), near, box, area, joint, round };
}

/** What the ten that play show in every shot of the reel: all ten clips, each on a stone of its
 *  own. None shows what it has just shown, and two that look alike keep apart if they can.
 *  `near[k]`: which of the ten stand next to the one that starts with clip k. */
export function bill(near, shots) {
  const rows = [PLAYS.map((_, k) => k)];
  for (let r = 1; r < shots; r++) {
    const was = rows[r - 1], before = rows[r - 2] ?? [], row = was.map((c) => (c + 3) % PLAYS.length);
    const bad = () => row.reduce((n, c, k) => n + (c === was[k] ? 1000 : 0) + (c === before[k] ? 5 : 0) + near[k].reduce((m, j) => m + (PLAYS[c] === PLAYS[row[j]] ? 10 : 0), 0), 0);
    better(row, (i, j) => { const now = bad(); [row[i], row[j]] = [row[j], row[i]]; const then = bad(); [row[i], row[j]] = [row[j], row[i]]; return then < now; });
    rows.push(row);
  }
  return rows;
}
