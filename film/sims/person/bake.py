"""The simulated folds, taken back to the rest pose and packed: python bake.py [shapes]. Uses whichever takes are finished."""
import os
import sys
import time
import numpy as np
from sim import *
import timeline as TM
K = int(sys.argv[1]) if len(sys.argv) > 1 else 96
ct.windll.kernel32.SetPriorityClass(ct.windll.kernel32.GetCurrentProcess(), 0x4000)          # after everything else on this machine
t0 = time.time()
q = P.figure()["cloth"] if hasattr(P, "figure") else None
idx, wt = q["I"], q["W"]
w = P.WHEEL_RATE
th0 = float(TM.wheel(TM.LET_GO))
pose = {
    "start": lambda t: P.act(P.START_AT + t),
    "helm": lambda t: P.helm(t),
    "off": lambda t: P.act(TM.LET_GO + t),
    "stand": lambda t: P.stand(t % P.STAND_CYCLE),
    "end": lambda t: P.act(t),
}
def even(U, T, a, b, n, turn):
    """n moments spread evenly over a..b; for a cycle the run-over at the end is laid over the start, so that it closes."""
    def at(x):
        assert T[0] - 0.06 * (T[-1] - T[0]) <= x <= T[-1] + 0.02 * (T[-1] - T[0]), (name, x, T[0], T[-1])
        x = min(max(x, T[0]), T[-1])
        j = np.clip(np.searchsorted(T, x) - 1, 0, len(T) - 2)
        u = (x - T[j]) / (T[j + 1] - T[j])
        return U[j] * np.float32(1 - u) + U[j + 1] * np.float32(u)
    out = np.empty((n, *U.shape[1:]), np.float32)
    for i in range(n):
        x = a + (b - a) * i / (n if turn else n - 1)
        y = at(x)
        if turn:
            over = T[-1] - (x + (b - a))
            if over >= 0:
                full = T[-1] - b
                k = np.float32(0.5 - 0.5 * np.cos(np.pi * np.clip(over / max(full, 1e-9), 0, 1)))      # 1 at the very start, 0 where the run-over stops
                y = y * (1 - k) + at(x + (b - a)) * k
        out[i] = y
    return out


def load(name):
    f = WORK + ("v1/" if name in os.environ.get("OLD", "").split(",") else "") + f"take_{name}.npy"
    if not os.path.exists(f) or not os.path.exists(f[:-4] + "_t.npy"):
        return None
    X, T = np.load(f, mmap_mode="r"), np.load(f[:-4] + "_t.npy")
    keep = np.r_[True, np.diff(T) > 1e-7]
    X, T = X[keep], T[keep]
    if X.shape[1] != len(idx):
        print(name, "is of another cut: left out")
        return None
    U = np.empty(X.shape, np.float32)
    for i, t in enumerate(T):
        p = pose[name](t)
        U[i] = P.uncarry(P.blend(P.dual(*P.globals_of(p)), idx, wt), X[i].astype(float) + p.root)
    print(name, U.shape, "from", round(float(T[0]), 3), "to", round(float(T[-1]), 3), "; furthest from the hung shape", round(float(np.abs(U - q["V"]).max()), 3), round(time.time() - t0), "s", flush=True)
    return U, T


def turned(E, zero):
    """A loop that was begun part of the way round (zero: where), turned back to its own beginning."""
    n = len(E)
    tag = (np.arange(n) / n - zero % 1.0) % 1.0 * n
    i = np.floor(tag).astype(int)
    u = (tag - i)[:, None, None].astype(np.float32)
    return E[i % n] * (1 - u) + E[(i + 1) % n] * u


# the wheel and the standing go round: spread evenly over one round. The other two keep the film's own frames, every one.
def times(name):
    f = WORK + ("v1/" if name in os.environ.get("OLD", "").split(",") else "") + f"take_{name}_t.npy"
    T = np.load(f)
    return T[T <= P.OFF["stand"] + 0.99] if name == "off" else T


ROUND = {"helm": (100, np.pi), "stand": (148, P.STAND_CYCLE)}
n_of = {k: ROUND[k][0] if k in ROUND else len(times(k)) for k in pose}
m = sum(n_of.values())
A = np.empty((m, len(idx) * 3), np.float32)
S, span, i = {}, {}, 0
for name, c in n_of.items():
    U, T = load(name)
    if name in ROUND:
        S = turned(even(U, T, T[0], T[0] + ROUND[name][1], c, True), T[0] / ROUND[name][1])
        span[name] = (0, 1)
    else:
        S = U[:c]
        span[name] = (float(T[0]), float(T[c - 1]))
        gap = np.diff(T[:c])
        assert gap.max() - gap.min() < 1e-6, (name, "is not evenly timed", gap.min(), gap.max())
    A[i:i + c] = S.reshape(c, -1)
    i += c
    del U, S
mean = A.mean(0)
A -= mean
C = np.empty((m, m))
for a in range(0, A.shape[1], 20000):
    if a == 0:
        C[:] = 0
    b = A[:, a:a + 20000].astype(np.float64)
    C += b @ b.T
ev, vec = np.linalg.eigh(C)
o = np.argsort(-ev)[:min(K, m)]
sv = np.sqrt(np.maximum(ev[o], 1e-12))
es = np.sort(ev)[::-1]
print("rms with so many shapes, mm:", {k: round(float(np.sqrt(np.maximum(es[k:], 0).sum() / (m * len(idx)))) * 1000, 2) for k in (100, 150, 200, 250, 300, 350, 400, 450) if k < m}, flush=True)
B = (vec[:, o] / sv).T.astype(np.float32) @ A                  # shapes (each of length 1)
co = vec[:, o] * sv


def errors(B):
    """How far the shapes miss, in metres: root mean square, 99.9%, worst (a few moments at a time: little memory)."""
    ss, big, w = 0.0, [], 0.0
    c = co.astype(np.float32)
    for i in range(0, m, 16):
        e = np.linalg.norm((A[i:i + 16] - c[i:i + 16] @ B).reshape(-1, len(idx), 3), axis=2)
        ss += float((e.astype(float) ** 2).sum())
        w = max(w, float(e.max()))
        big.append(np.quantile(e[:, ::4], 0.999))
        assert np.isfinite(e).all()
    return (ss / (m * len(idx))) ** 0.5, float(np.mean(big)), w


say = lambda t, e: print(t, "rms %.2f mm; 99.9%% %.2f mm; worst %.1f mm" % tuple(1000 * x for x in e), round(time.time() - t0), "s", flush=True)
say(f"moments {m} shapes {len(o)}", errors(B))
H = 24                                                # the first shapes carry the big moves: 16 bits; the rest 8
m0, m1 = np.abs(B[:H]).max(1) / 32767, np.abs(B[H:]).max(1) / 127
D = {"B0": np.round(B[:H] / m0[:, None]).astype(np.int16), "s0": m0.astype(np.float32), "B1": np.round(B[H:] / m1[:, None]).astype(np.int8), "s1": m1.astype(np.float32), "mean": mean.astype(np.float32)}
B[:H] = D["B0"] * m0[:, None]
B[H:] = D["B1"] * m1[:, None]
last = errors(B)
say("as packed:", last)
i = 0
for k, c in n_of.items():
    D["c_" + k] = co[i:i + c].astype(np.float32)
    D["t_" + k] = np.array(span[k], float)
    i += c
assert all(np.isfinite(v).all() for v in D.values()) and last[2] < 0.05, "not written: something in it is broken"
assert os.environ.get("NEW"), "bake into the next version (NEW=1)"
tmp = P.DATA + "/folds.npz"
np.savez_compressed(P.DATA + "/folds_making.npz", **D)
os.replace(P.DATA + "/folds_making.npz", tmp)
print("folds", tmp, round(os.path.getsize(tmp) / 1e6, 1), "MB", round(time.time() - t0), "s; has", n_of)
