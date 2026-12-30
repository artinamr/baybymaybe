"""What person.slim moves: how many points of each part, how far, which way (away from the skin's outer side?), and whether the fours of the faces are what they should be."""
import sys
sys.argv = sys.argv[:1]
from poke_all import *
for k in ("hands", "head"):
    V = fg[k]["V"]; W = P.slim(k, V, [("under " + k, 1.0, 0.0)]); d = V - W; n = np.linalg.norm(d, axis=1); m = n > 1e-5
    N = vw.normals(V, vw.tris(fg[k]["F"])); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    print(k, fg[k]["F"].shape, "moved", m.sum(), "of", len(V), "at most %.1f mm" % (1000 * n.max()), "outward (1 = straight against the outer side):", np.round(np.percentile((d[m] / n[m][:, None] * N[m]).sum(1), [0, 1, 5, 50, 100]), 2), "z %.3f..%.3f" % (V[m, 2].min(), V[m, 2].max()))
print("no mark, nothing moves:", all((P.slim(k, fg[k]["V"], []) == fg[k]["V"]).all() for k in ("hands", "head", "boots")))
print(P.act(88.89).cloth, P.act(88.9).cloth, P.act(118.3).cloth, P.act(148.2).cloth, P.act(155.0).cloth, sep="\n")
