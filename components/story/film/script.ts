import { clamp01, ease, lerp, range, smooth } from "./ease";
import { RING, X, bedAt, beltA, beltB, beltC, ringS } from "./line";

/**
 * THE FILM'S BEATS, in film time P (timeline.ts has the chapters and the
 * rests). Everything the factory does is timed here, so the picture, the
 * wall's clock, the camera and the score agree.
 */
export const B = {
  /** The wall writes the film's title, then clears. */
  title: [0.0, 0.94] as const,

  // THE WEBSITE: a phone for a gate, a page that will not load.
  tap: 2.62,
  tip: [3.14, 4.2] as const,
  open: [4.22, 4.42] as const,

  // THE INBOX: the climb, the drop into the tray, the night, the morning.
  drop: 5.24,
  land: 5.36,
  night: [5.6, 6.96] as const,
  slip: [6.3, 7.2] as const,
  morning: 7.04,
  out: [7.3, 7.52] as const,

  // THE ADMIN: the same details stamped three times, a claw between each.
  type: [
    [8.2, 8.56],
    [8.86, 9.16],
    [9.46, 9.76],
  ] as [number, number][],
  move: [
    [8.62, 8.82],
    [9.22, 9.42],
  ] as [number, number][],
  paid: 9.98,

  // THE FOLLOW-UP: the belt ends.
  edge: 11.92,
  fall: [11.98, 12.36] as const,

  // THE TURN.
  handsOff: [14.98, 15.12] as const,
  lampsOut: [15.12, 15.46] as const,
  rise: [15.5, 16.3] as const,
  wave: [16.34, 17.02] as const,
  grow: [16.62, 17.3] as const,
  settle: [16.84, 17.5] as const,
  back: [17.06, 17.62] as const,

  // THE NEW LINE.
  nTap: 18.3,
  nPass: 18.72,
  nSent: 19.2,
  nReply: 20.14,
  nPick: 20.72,
  nNight: [20.94, 21.22] as const,
  nAsk: 21.2,
  nMorning: 21.62,
  nBook: 21.96,
  nQuote: 22.36,
  nAccept: 22.8,
  nInvoice: 23.08,
  nPaid: 23.34,
  nStars: [24.0, 24.28] as const,
  nYear: [24.62, 25.02] as const,
  nRemind: 25.06,
  nBooked: 25.34,
  nSix: 26.4,
  nLamp: 26.66,
  nLeave: [26.74, 28.9] as const,
  /** On the way out they stop and look up at the clock. */
  nPause: [27.5, 27.88] as const,
  end: [28.3, 29.5] as const,
};

/** Monotone pieces through (P, value) points, eased between them. */
function along(P: number, pts: [number, number][], p = 1.6) {
  if (P <= pts[0][0]) return pts[0][1];
  for (let i = 1; i < pts.length; i++)
    if (P <= pts[i][0]) {
      const k = (P - pts[i - 1][0]) / (pts[i][0] - pts[i - 1][0]);
      return lerp(pts[i - 1][1], pts[i][1], ease(k, p));
    }
  return pts[pts.length - 1][1];
}

/** Where the queue's head has got to (the old line, before the gate opens). */
export const headAt = (P: number) => (P < 0 ? -4 : lerp(-4, X.head, 1 - Math.pow(1 - clamp01(P / 2.78), 1.5)));
/** The queue closes up as it stops. */
export const spacingAt = (P: number) => lerp(1.34, 0.76, smooth((P - 1.9) / 0.95));

/** Sam's tile along the first belt once the gate has let it through. */
export const samX = (P: number) => along(P, [[4.24, X.head - 3 * 0.76], [4.42, 5.9], [4.74, 9.3], [4.9, 9.8], [5.24, X.lip]], 1.5);
/** …along the second, to the first bed's edge. */
export const samB = (P: number) => along(P, [[7.52, 19.4], [7.72, 19.9], [8.12, 28.2]], 1.6);
/** …and along the last one, which ends. */
export const samC = (P: number) => along(P, [[10.42, X.last + 0.2], [11.02, 40.3], [11.2, 40.5], [11.62, 42.5], [11.72, 42.62], [B.edge, X.end - 0.05]], 1.5);

/** Sam's tile round the new loop (metres along it). */
export function samRing(P: number) {
  const s = ringS;
  return along(
    P,
    [
      [17.62, s(1.6)],
      [18.3, s(4.4)],
      [18.52, s(4.7)],
      [18.92, s(8.9)],
      [19.6, s(10.4)],
      [20.1, s(17)],
      [21.5, s(17)],
      [21.9, s(29)],
      [22.12, s(29)],
      [22.42, s(33)],
      [22.86, s(33)],
      [23.12, s(37)],
      [23.52, s(37)],
      [23.98, s(41.2)],
      [24.5, s(41.9)],
      [25.02, s(43.4)],
      [25.44, s(44.4)],
      [25.9, s(46.6)],
    ],
    1.7
  );
}

/** The film's clock (hours after the first midnight; the wall and the overlay read it). */
export function hoursAt(P: number): number {
  if (P < 5.24) return 19 + (7 + 33 * clamp01(P / 5.24)) / 60;
  if (P < B.night[0]) return 19 + 40 / 60;
  if (P < B.morning) return lerp(19 + 40 / 60, 33 + 13 / 60, smooth(range(P, B.night[0], B.night[1])));
  if (P < 7.9) return 33 + 13 / 60;
  if (P < 12.6) return lerp(33.3, 40, (P - 7.9) / 4.7);
  if (P < B.back[0]) return 47 + 47 / 60;
  if (P < B.back[1]) return lerp(47 + 47 / 60, 19 + 38 / 60, ease(range(P, B.back[0], B.back[1]), 2));
  if (P < B.nSent) return 19 + 38 / 60 + (2 / 60) * range(P, 18.2, B.nSent);
  if (P < B.nNight[0]) return 19 + 40 / 60 + (1 / 60) * range(P, 19.6, B.nReply - 0.1);
  if (P < B.nMorning) return lerp(19 + 41 / 60, 27, smooth(range(P, B.nNight[0], B.nNight[1])));
  if (P < 25.9) return lerp(27, 32, range(P, B.nMorning, 21.9));
  return 41 + (P >= B.nSix ? 1 : lerp(0.75, 0.99, range(P, 25.9, B.nSix)));
}

/** Which bed Sam's tile is on (0..2), and how far between two (for the claw and the tile). */
export function samBed(P: number): { from: number; to: number; k: number } {
  if (P < B.move[0][0]) return { from: 0, to: 0, k: 0 };
  if (P < B.move[1][0]) return { from: 0, to: 1, k: range(P, ...B.move[0]) };
  return { from: 1, to: 2, k: range(P, ...B.move[1]) };
}
/** A stamp's stroke: 0 lifted, 1 down on the tile (it comes down again and again while it types). */
export function stampAt(i: number, P: number, time: number) {
  const [a, b] = B.type[i];
  if (P < a - 0.04 || P > b + 0.05) {
    // PAID: one last blow, by the third stamp.
    if (i === 2 && P > B.paid - 0.07 && P < B.paid + 0.1) return P < B.paid ? smooth(range(P, B.paid - 0.07, B.paid)) : 1 - smooth(range(P, B.paid, B.paid + 0.1));
    return 0.06 * (0.5 + 0.5 * Math.sin(time * 1.1 + i * 2));
  }
  const k = clamp01((P - a) / (b - a));
  // Five blows across the typing.
  const f = (k * 5) % 1;
  const edge = smooth(range(P, a - 0.04, a)) * (1 - smooth(range(P, b, b + 0.05)));
  return edge * (0.32 + 0.68 * Math.pow(Math.max(0, Math.sin(f * Math.PI)), 0.8));
}

/** Roughly where Sam's tile is, for the camera (its middle; the falls and the turn have shots of their own). */
export function samNear(P: number): [number, number, number] {
  if (P < 3) {
    const x = headAt(P) - 3 * spacingAt(P);
    return [x, beltA(x) + 0.27, 0];
  }
  if (P < B.drop) {
    const x = samX(P);
    return [x, beltA(x) + 0.27, 0];
  }
  if (P < B.out[0]) return [X.tray, 0.6, 0];
  if (P < B.type[0][0]) {
    const x = samB(P);
    return [x, beltB(x) + 0.27, 0];
  }
  if (P < 10.3) {
    const b = samBed(P);
    return [lerp(X.beds[b.from], X.beds[b.to], smooth(b.k)), 1.3, 0];
  }
  if (P < B.fall[0]) {
    const x = samC(P);
    return [x, beltC(x) + 0.27, 0];
  }
  if (P < 17) return [X.heap, 1.1, 0.8];
  return [Math.min(RING.x1, RING.x0 + samRing(P)), RING.y0 + 0.36, 0.3];
}

export { bedAt };

/** The new place's one night (0..1): the lights go down for 3:12am, and come up on the morning. */
export const nightAt = (P: number) => smooth(range(P, B.nNight[0], B.nNight[1])) * (1 - smooth(range(P, B.nMorning - 0.02, B.nMorning + 0.22)));
