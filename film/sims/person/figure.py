"""Everything that stays the same from picture to picture: the parts, their weights, the clothes hung at rest. Writes film/data/person/figure.npz"""
import os
import numpy as np
from sim import *
OUTD = P.DATA + "/"
g = P.rig()
G = np.load(WORK + "garb.npz")
B = Body()
parts = {}


def part(name, V, F, W=None, idx=None, wt=None, **extra):
    if W is not None:
        idx, wt = top(W, 6)
    F = np.asarray(F, np.int32)
    parts[name] = dict(V=np.asarray(V, np.float32), F=F, I=idx.astype(np.uint8), W=np.asarray(wt, np.float32), **extra)
    print(name, len(V), "points", len(F), "faces")


# ---- the clothes: how each point follows the bones (the skin under it, evened out over the cloth)
X = np.load(WORK + "dressed.npz")["x"]
r0 = REST.root - g.head[0]
b, d = B.at(REST)
bi, bw = B.idx, B.wt
n = len(X)
cw = os.path.join(WORK, "cloth_w.npy")
if os.path.exists(cw) and np.load(cw, mmap_mode="r").shape[0] == n:
    W = np.load(cw)
else:
    BWB = B.W
    W = np.empty((n, g.n), np.float32)
    mk, bm = G["mask"], np.zeros(len(B.V), np.uint8)
    np.bitwise_or.at(bm, B.T.ravel(), np.repeat(B.M, 3))
    for q in np.unique(mk):
        me = np.where(mk == q)[0]
        R = np.where((bm & q) > 0)[0]
        for a in range(0, len(me), 500):
            i = me[a:a + 500]
            D2 = ((X[i, None] - b[R][None]) ** 2).sum(-1)
            m = D2.min(1, keepdims=True)
            w = np.exp(-(D2 - m) / (2 * 0.020 ** 2))
            W[i] = (w @ BWB[R]) / w.sum(1, keepdims=True)
    E = G["E"]
    dg = np.maximum(np.bincount(E.ravel(), minlength=n), 1)[:, None]
    for _ in range(14):
        o = np.zeros_like(W)
        np.add.at(o, E[:, 0], W[E[:, 1]])
        np.add.at(o, E[:, 1], W[E[:, 0]])
        W = 0.5 * W + 0.5 * o / dg
    # held points follow what holds them
    pin, kind = G["pin"], G["pinkind"]
    W[pin[kind <= 1]] = belt_weights(1)[0]
    np.save(cw, W)
import details as DT
sd, hm = DT.lines()
part("cloth", X - r0, G["F"], W, S=sd.astype(np.float32), H=hm.astype(np.float32), U=DT.cloth_uv().astype(np.float32))
J, off, NB, PF = DT.pockets()
parts["pockets"] = dict(J=J.astype(np.int32), O=off.astype(np.float32), N=NB.astype(np.int32), F=PF.astype(np.int32), V=(X - r0)[J].astype(np.float32), S=DT.pockets.S.astype(np.float32), H=np.full(len(J), 0.06, np.float32))
print("pockets", len(J), "points", len(PF), "faces")

# ---- what is under them
part("belt", *B.belt, belt_weights(len(B.belt[0])))
z = np.load(WORK + "boots.npz")
V, F, Wb = [], [], []
k = 0
mat_ = []
for j, (a, bb, c) in enumerate((("U", "UF", "UW"), ("S", "SF", "SW"))):
    for v, f, w in ((z[a], z[bb], z[c]), mirror(z[a], z[bb], z[c])):
        V.append(v); F.append(np.asarray(f) + k); Wb.append(w); k += len(v)
        mat_.append(np.full(len(f), j, np.uint8))
part("boots", np.concatenate(V), np.concatenate(F), np.concatenate(Wb), M=np.concatenate(mat_))
# forearms and hands: the skin itself
hand = BW[:, [j for j, nme in enumerate(g.names) if nme.startswith(("hand", "fore", "meta")) or (nme[0] == "f" and nme[1].isdigit())]].sum(1)
F = BF[(hand[BF] > 0.55).all(1)]
u = np.unique(F)
mp = -np.ones(len(BV), int)
mp[u] = np.arange(len(u))
import fuller as FL
part("hands", FL.fuller(BV)[u], mp[F], BW[u])
if os.path.exists(WORK + "head.npz"):
    h = np.load(WORK + "head.npz")
    part("head", h["V"], h["F"], h["W"])
# ---- the bands: neck and cuffs; the belt's loops and buckle
part("collar", *DT.collar(), U=DT.loft.uv.astype(np.float32))
a = DT.cuff("R"); ua = DT.loft.uv
c = DT.cuff("L"); uc = DT.loft.uv
# (and as they lie when the arms hang: come down to their full length; the ribs as far apart as the collar's, 76 round the arm)
a2, c2 = DT.cuff("R", True), DT.cuff("L", True)
i2, w2 = top(np.concatenate([a2[2], c2[2]]), 6)
part("cuffs", np.concatenate([a[0], c[0]]), np.concatenate([a[1], c[1] + len(a[0])]), np.concatenate([a[2], c[2]]), U=(np.concatenate([ua, uc]) * [76 / 132, 1]).astype(np.float32), V2=np.concatenate([a2[0], c2[0]]).astype(np.float32), I2=i2.astype(np.uint8), W2=np.asarray(w2, np.float32))
part("loops", *DT.loops(None))
os.makedirs(OUTD, exist_ok=True)
flat = {f"{a}_{b}": v for a, q in parts.items() for b, v in q.items()}
assert os.environ.get("NEW"), "NEW=1: into the next version"
np.savez_compressed(OUTD + "figure.npz", **flat)
print("figure.npz", round(os.path.getsize(OUTD + "figure.npz") / 1e6, 2), "MB")
