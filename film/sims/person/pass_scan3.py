"""The gentlest way for that arm to stay back: random tries, scored by the hardest push on the hand, with the table and the leg left clear."""
from pass_try import *
rng = np.random.default_rng(3)
T = np.arange(151.45, 153.05, 1 / 30)
def score(q):
    P.PAST = q
    a, b, X = [], [], []
    for t in T:
        p = P.act(float(t))
        e, v = edge(p)
        a.append(e); b.append(-P._into(P.walk.last, "r") * 1000); X.append(v.mean(0))
    X = np.array(X)
    A = np.diff(X, 2, axis=0) * 900
    J = np.diff(A, axis=0)
    i, j = int(np.argmin(a)), int(np.argmin(b))
    return a[i], T[i], b[j], T[j], np.linalg.norm(A, axis=1).max(), np.linalg.norm(J, axis=1).max()
out = []
base = [(-17.0, -3.0, 0.0, 0.02, 0.24, 0.46, 0.90), (0.0, 0.0, 0.0, 0.02, 0.24, 0.46, 0.90)]
import time
t0 = time.time()
n = 0
while time.time() - t0 < 150:
    q = base[n] if n < len(base) else (round(rng.uniform(-22, -11), 1), round(rng.uniform(-6, 2), 1), 0.0, round(rng.uniform(0.0, 0.03), 3), round(rng.uniform(0.22, 0.42), 3), round(rng.uniform(0.30, 0.50), 3), round(rng.uniform(0.80, 1.15), 3))
    n += 1
    if q[5] < q[4] - 0.06:
        continue
    r = score(q)
    out.append((r, q))
    if n <= 2:
        print(q, "table %.0f at %.2f, leg %.0f at %.2f, push %.1f, change of push %.1f" % r, flush=True)
good = sorted((o for o in out if o[0][0] > 9 and o[0][2] > 9.5), key=lambda o: o[0][4] + 1.5 * o[0][5])
print(n, "tries,", len(good), "clear")
for r, q in good[:10]:
    print(q, "table %.0f at %.2f, leg %.0f at %.2f, push %.1f, change of push %.1f" % r)
