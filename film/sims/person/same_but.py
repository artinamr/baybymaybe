"""
Is one set the same as another to the last bit, outside some seconds? Over the whole film.
    same_but.py OLDFOLDER NEWFOLDER t0 t1 [rate=240] [parts=4]        (both folders with person.py and data/person)
1. the files: which lines of person.py, which arrays differ;  2. every pose there is, `rate` a second (every bone, where they stand, which folds and how much of every shape);
3. the finished figure, every point of every part, at every picture near those seconds (30 a second, and the 60ths between) and once a second everywhere else.
Exit code 0 only if nothing outside t0..t1 differs in a single bit. (parts: how many programs share the work; four need about eight minutes)
"""
import difflib
import importlib.util
import os
import subprocess
import sys
import time
import numpy as np
sys.path.insert(0, "C:/Nerodyn/wt/farm/film")
a = [x for x in sys.argv[1:] if "=" not in x]
o = dict(x.split("=") for x in sys.argv[1:] if "=" in x)
OLD, NEW, T0, T1 = a[0], a[1], float(a[2]), float(a[3])
RATE, PARTS, ME = int(o.get("rate", 240)), int(o.get("parts", 4)), int(o.get("me", -1))
FROM, TO = -4.5, 164.0


def load(name, folder):
    sp = importlib.util.spec_from_file_location(name, folder + "/person.py")
    m = importlib.util.module_from_spec(sp)
    sys.modules[name] = m
    sp.loader.exec_module(m)
    return m


bits = lambda a, b: a.shape == b.shape and a.dtype == b.dtype and a.tobytes() == b.tobytes()
began = time.time()
if ME < 0:
    print("old", OLD, "\nnew", NEW)
    la, lb = (open(f + "/person.py", encoding="utf-8").read().splitlines() for f in (OLD, NEW))
    for d in difflib.unified_diff(la, lb, lineterm="", n=0):
        if d[0] in "+-" and d[:3] not in ("+++", "---"):
            print("  ", d[:170])
    for n in ("rig", "moves", "figure", "folds"):
        A, B = np.load(OLD + f"/data/person/{n}.npz"), np.load(NEW + f"/data/person/{n}.npz")
        d = []
        for k in sorted(set(A.files) | set(B.files)):
            if k not in A.files or k not in B.files:
                d.append(k + (" only in the new one" if k in B.files else " ONLY IN THE OLD ONE"))
            elif not bits(A[k], B[k]):
                x, y = A[k], B[k]
                if n == "folds" and k.startswith("c_"):
                    m = x.shape[1]
                    r = np.nonzero(y[:, m:].any(1))[0]
                    d.append(f"{k}: the first {m} weights {'the same' if bits(x, np.ascontiguousarray(y[:, :m])) else 'NOT THE SAME'}, the new ones not nought in rows {(int(r.min()), int(r.max())) if len(r) else 'none'} of {len(y)}")
                elif x.shape == y.shape:
                    r = np.nonzero((x != y).reshape(len(x), -1).any(1))[0]
                    d.append(f"{k}: rows {int(r.min())} to {int(r.max())} of {len(x)}")
                else:
                    d.append(k + f": {x.shape} {y.shape}")
        print("  ", n + ":", "the same to the last bit" if not d else "; ".join(d))
    sys.stdout.flush()
    E = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
    R = [subprocess.Popen([sys.executable, os.path.abspath(__file__), *sys.argv[1:], f"me={k}"], env=E, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True, creationflags=0x4000) for k in range(PARTS)]
    N, pics, lo, hi, bad = 0, 0, [], [], 0
    for r in R:
        s = r.communicate()[0]
        for line in s.splitlines():
            w = line.split()
            if w and w[0] == "SUM":
                N, pics, bad = N + int(w[1]), pics + int(w[2]), bad + int(w[3])
                lo += [float(w[4])] if w[4] != "None" else []
                hi += [float(w[5])] if w[5] != "None" else []
            else:
                print("  ", line)
        if r.returncode:
            bad += 1
            print("   a part of the work ended with", r.returncode)
    print(f"poses: {N} moments, {RATE} a second, {FROM} to {TO} s: different from {min(lo) if lo else None} to {max(hi) if hi else None} s, nowhere else")
    print(f"figures: {pics} pictures outside {T0} to {T1} s, every point of every part")
    print("OUTSIDE THOSE SECONDS THE SAME TO THE LAST BIT" if not bad and N == int(round((TO - FROM) * RATE)) + 1 else f"NOT THE SAME: {bad} (moments compared: {N})", "|", round(time.time() - began), "s")
    sys.exit(1 if bad else 0)

A, B = load("p_old", OLD), load("p_new", NEW)
fa, fb = A.Folds(), B.Folds()
nb = [len(q[0]) for q in fa.B]
assert all(bits(np.asarray(x[i]), np.asarray(y[i])) for x, y in zip(fa.B, fb.B) for i in (0, 1)) and bits(fa.mean, fb.mean), "the old shapes are not the same any more"


def weights(P, f, p):
    whole, c = sum(w for _, _, w in p.cloth) or 1.0, 0.0
    for n, x, w in p.cloth:
        n, x = P.FOLD[n](x) if n in P.FOLD else (n, x)
        if n in f.takes and w > 1e-4:
            c = c + f._at(n, x) * (w / whole)
    return np.asarray(c)


K, first, last, N, bad = sum(nb), None, None, 0, 0
for i in range(int(round(FROM * RATE)) + ME, int(round(TO * RATE)) + 1, PARTS):
    t = i / RATE
    p, q = A.act(t), B.act(t)
    a, b = weights(A, fa, p), weights(B, fb, q)
    same = bits(np.asarray(p.root), np.asarray(q.root)) and bits(np.asarray(p.q), np.asarray(q.q)) and p.cloth == q.cloth and bits(a, b[:K]) and not b[K:].any()
    N += 1
    if not same:
        first, last = t if first is None else first, t
        if t < T0 - 1e-9 or t > T1 + 1e-9:
            bad += 1
            if bad < 4:
                print("A POSE IS DIFFERENT at", t)
near = [i / 60 for i in range(int(round(FROM * 60)), int(TO) * 60 + 1) if (T0 - 1.0 <= i / 60 < T0 - 1e-9) or (T1 + 1e-9 < i / 60 <= T1 + 1.0) or i % 60 == 0 and not T0 <= i / 60 <= T1][ME::PARTS]
for t in near:
    a, b = A.shapes(A.act(t), fa), B.shapes(B.act(t), fb)
    for k in a:
        if not bits(a[k], b[k]):
            bad += 1
            print("THE FIGURE IS DIFFERENT at", t, k, float(np.abs(a[k] - b[k]).max()), "m")
print("SUM", N, len(near), bad, first, last)
