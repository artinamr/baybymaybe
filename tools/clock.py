"""The cards' windows and the rests, from seconds of film to the page's screens of scroll; and how long the film plays."""
import os, sys
from unittest.mock import MagicMock
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "film"))
for k in ("bpy", "bmesh", "mathutils", "mathutils.noise"): sys.modules[k] = MagicMock()
import cards as K
P = lambda t: round(K.P(t), 2)
# (seconds of film, seconds held there when it plays by itself)
RESTS = [(0, 1.0), (3.4, 2.6), (8.4, 2.6), (12.0, 3.0), (14.2, 3.4), (18.6, 3.6), (25.6, 3.6), (30.8, 3.4), (34.6, 2.4), (39.4, 2.6), (42.7, 3.4), (47.2, 3.2), (50.7, 2.2), (54.1, 2.4), (56.0, 3.0), (61.4, 3.6),
         (63.1, 2.0), (67.2, 3.8), (74.6, 3.8), (78.4, 3.2), (81.4, 4.0), (85.0, 2.2), (91.8, 2.6), (97.8, 4.0), (101.1, 3.4), (103.6, 1.8), (110.8, 3.8), (116.2, 3.8), (121.9, 3.8), (125.6, 2.4), (129.6, 3.2),
         (135.4, 3.6), (140.3, 3.6), (148.6, 4.2), (155.2, 4.4), (160, 0)]
if __name__ == "__main__":
    for c in K.CARDS: print(f'  {{ id: "{c[0]}", part: "{c[1]}", in: {P(c[2])}, out: {P(c[3])} }},')
    print("rests", [P(t) for t, _ in RESTS])
    pace = lambda p: 6.2 if 5 < p < 5.7 else 7.0 if 5.7 < p < 7 else 11 if 16.36 < p < 16.94 else 7.4 if 15 < p < 17.4 else 6.4 if 9 < p < 9.6 else 6.4 if 11 < p < 12 else 6.6 if 26.4 < p < 27.6 else 5.4
    film = 160 + sum(d for _, d in RESTS)
    ps = [K.P(t) for t, _ in RESTS]
    old = sum(d for _, d in RESTS) + sum(max(1.2, (b - a) * pace((a + b) / 2) - max(0, b - a - 1) * .9) for a, b in zip(ps, ps[1:]))
    print("plays at its own speed:", round(film), "s =", round(film / 60, 2), "min; by the page's pace:", round(old), "s =", round(old / 60, 2), "min")
    print("light (ink words):", [(P(a), P(b)) for a, b in K.LIGHT])
