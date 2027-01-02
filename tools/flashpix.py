"""
DOES ANYTHING IN THE FINISHED PICTURES FLASH? (WCAG 2.3.1, like flash.py, but read off the pictures themselves: tiles,
boards, lamps, screens, whatever it is.) A flash is two opposing turns of a tenth of full light or more, the darker under
0.8; not more than three may come in a second of life over a quarter of a field, a third by a third of the picture.

Three measures, each stricter than the one before:
  field   the light of a whole field goes up and down (what IRIS, the analyser Electronic Arts checks its games with, looks
          at; it takes the whole picture for one field, and starts anew at every little turn back: here neither)
  quarter a quarter of a field gets lighter or darker together from one frame shown to the next (Clippingdale and Isono, as
          the analysers for television do it): a crowd of light things that fly past a dark ground flickers in it
  patch   every patch by itself, whether its neighbours turn with it or not: how busy a place is, not whether it flashes

    python tools/flashpix.py <from s, -4 for the way in> <to s> [dir=C:/Nerodyn/story-film/final/look] [turn=0.1] [top=6] [paces=1,1.6,2.6] [all=1: the two others as well]
    ... ceiling=C:/Nerodyn/story-film/final/ceiling.json [shares=1,0.85,0.7]   as fast as the page lets the wheel go, place by
        place (tools/qa/film-ceiling.mjs in the site's tree writes that file), and at so much less than that
"""
import json
import os
import re
import sys

import numpy as np
from PIL import Image

PACE = 1.0                        # seconds of film in a second of life, as it plays by itself (timeline.ts: "as it was shot")
PACES = (1.0, 1.6, 2.6)           # ...and as fast as a reader can have it (paces=1,2.41: where timeline.ts `capAt` gives another)
B = 4                             # a patch: so many points of 640 by 360


def runs(ns):
    a = ns[0]
    for p, n in zip(ns, ns[1:] + [None]):
        if n != p + 1:
            yield a, p
            a = n


def light(f):
    im = np.asarray(Image.open(f).convert("RGB").resize((640 // B, 360 // B), Image.BOX), np.float32) / 255
    lin = np.where(im <= 0.04045, im / 12.92, ((im + 0.055) / 1.055) ** 2.4)
    return lin @ np.float32([0.2126, 0.7152, 0.0722])


def main():
    a, z = float(sys.argv[1]), float(sys.argv[2])
    o = dict(x.split("=", 1) for x in sys.argv[3:])
    global PACES
    PACES = tuple(float(x) for x in o["paces"].split(",")) if "paces" in o else PACES
    D, turn, top = o.get("dir", "C:/Nerodyn/story-film/final/look"), float(o.get("turn", 0.1)), int(o.get("top", 6))
    # (The way in comes before nought, and its names are milliseconds before it: n04000 to n00017.)
    name = lambda n: f"{n:05d}" if n >= 0 else f"n{round(-n * 1000 / 60):05d}"
    there = set(os.listdir(D))
    ns = [n for n in range(int(np.ceil(a * 60)), int(z * 60) + 1) if name(n) + ".jpg" in there]
    if not ns:
        sys.exit("no pictures there")
    print(len(ns), "pictures,", ", ".join(f"{x}-{y}" for x, y in runs(ns)))
    V = [(lo, np.stack([light(f"{D}/{name(n)}.jpg") for n in range(lo, hi + 1)])) for lo, hi in runs(ns)]
    h3, w3 = V[0][1].shape[1] // 3, V[0][1].shape[2] // 3
    fields = [(y, x) for y in range(0, V[0][1].shape[1] - h3 + 1, h3 // 2) for x in range(0, V[0][1].shape[2] - w3 + 1, w3 // 2)]
    step = lambda p: PACE * p         # (pictures of film from one frame shown to the next, at sixty a second)
    shown = lambda v, p: np.unique(np.minimum(np.round(np.arange(0, len(v), max(step(p), 1))).astype(int), len(v) - 1))

    def count(turns, p):
        w, T = 60 * PACE * p, np.array(turns, float)
        return [(((T >= n) & (T < n + w)).sum() / 2, (n + w / 2) / 60) for n in T]

    def turned(m):
        """Which of the frames shown have turned a field's light round."""
        last, way, out = m[0], 0, []
        for i, q in enumerate(m):
            last = max(last, q) if way > 0 else min(last, q) if way < 0 else last
            if abs(q - last) >= turn and min(q, last) < 0.8 and way * (q - last) <= 0:
                last, way = q, 1 if q > last else -1
                out.append(i)
        return out

    if "ceiling" in o:
        c = np.array(json.load(open(o["ceiling"])))
        for share in [float(x) for x in o.get("shares", "1,0.85,0.7").split(",")]:
            worst = []
            for lo, v in V:
                n = np.arange(lo, lo + len(v))
                k = np.where(n < 0, 1.0, np.maximum(1.0, c[np.clip(n, 0, len(c) - 1)] * share))
                life = np.concatenate([[0], np.cumsum(2 / (60 * (k[:-1] + k[1:])))])
                at = np.round(np.interp(np.arange(0, life[-1], 1 / 60), life, np.arange(len(v)))).astype(int)
                for y, x in fields:
                    T = np.array(turned(v[at][:, y:y + h3, x:x + w3].mean((1, 2))), float) / 60
                    got = [(((T >= q) & (T < q + 1)).sum() / 2, float(np.interp(q + 0.5, life, n)) / 60) for q in T]
                    worst += got
                    if "turns" in o and got and max(g[0] for g in got) >= 3:
                        print("   field", x * B * 3, y * B * 3, "turns at", " ".join(f"{np.interp(q, life, n) / 60:.2f}" for q in T))
            say(f"the page's ceiling x {share:g}:", worst, top)
        return
    for p in PACES:
        worst = []
        for lo, v in V:
            at = shown(v, p)
            for y, x in fields:
                turns = [lo + at[i] for i in turned(v[at][:, y:y + h3, x:x + w3].mean((1, 2)))]
                worst += count(turns, p)
                if "turns" in o and turns and max(c for c, _ in count(turns, p)) >= 3: print("   field", x * B * 3, y * B * 3, "turns at", " ".join(f"{t / 60:.2f}" for t in turns))
        say(p, worst, top)
    if "all" not in o:
        return
    for p in PACES:
        worst = []
        for lo, v in V:
            at = shown(v, p)
            if len(at) < 3:
                continue
            for y, x in fields:
                f = v[at][:, y:y + h3, x:x + w3].reshape(len(at), -1)
                d = np.diff(f, axis=0)
                k = d.shape[1] // 4
                s = np.partition(d, (k, d.shape[1] - k - 1), axis=1)
                up, dn = s[:, -k:], s[:, :k]
                go = np.where((up.min(1) > 0) & (up.mean(1) >= -dn.mean(1)), up.mean(1), np.where(dn.max(1) < 0, dn.mean(1), 0))
                turns, acc, way = [], 0.0, 0
                for i, g in enumerate(go):
                    was = 0.0 if g * acc < 0 else acc
                    acc = was + g
                    if abs(acc) >= turn > abs(was) and f[i + (acc < 0)].mean() < 0.8 and way != (1 if acc > 0 else -1):
                        way = 1 if acc > 0 else -1
                        turns.append(lo + at[i])
                worst += count(turns, p)
        say(p, worst, top, "  quarter:")
    for p in PACES:
        worst = []
        for lo, v in V:
            last, way, sums = v[0].copy(), np.zeros(v[0].shape, np.int8), [np.zeros(v[0].shape, np.uint16)]
            for now in v[1:]:
                # (`last`: the highest or lowest it has been since it turned.)
                last = np.where(way > 0, np.maximum(last, now), np.where(way < 0, np.minimum(last, now), last))
                up = (now - last >= turn) & (last < 0.8) & (way <= 0)
                down = (last - now >= turn) & (now < 0.8) & (way >= 0)
                way = np.where(up, 1, np.where(down, -1, way)).astype(np.int8)
                last = np.where(up | down, now, last)
                sums.append(sums[-1] + (up | down))
            S = np.stack(sums)
            w = min(len(S) - 1, round(60 * PACE * p))
            for i in range(0, len(S) - w, 2):
                fl = (S[i + w] - S[i]) / 2
                worst.append((max(float(np.partition(c := fl[y:y + h3, x:x + w3].ravel(), k := int(0.75 * c.size))[k]) for y, x in fields), (lo + i + w / 2) / 60))
        say(p, worst, top, "  patch:")


def say(p, worst, top, what=""):
    seen = []
    for q, t in sorted(worst, reverse=True):
        if all(abs(t - s) > 0.8 for _, s in seen):
            seen.append((q, t))
        if len(seen) == top:
            break
    print((p if isinstance(p, str) else f"{what} at {p} times its pace,") + " flashes in the worst seconds: " + (", ".join(f"{q:.1f} at {t:.1f}" for q, t in seen) or "none"), "" if what or not seen or seen[0][0] <= 3 else "  TOO MANY")


main()
