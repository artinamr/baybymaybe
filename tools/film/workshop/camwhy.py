import sys, json, struct
sys.dont_write_bytecode = True
import numpy as np
P = "C:/Nerodyn/story-film/player/"
b = open(P + "cam-sixty.bin", "rb").read()
k = np.frombuffer(b, "<f4").reshape(-1, 9)
truth = json.load(open(P + "cam-truth.json"))
for i in range(8564, 8576):
    r = k[i + 241]; t = truth[str(i)]
    print(i, f"{r[0]:.6f} {i/60:.6f}", "place off", np.round(np.abs(r[1:4] - np.array(t[:3])).max() * 1e6, 2), "um; q", np.round(r[4:8], 5), "eye", np.round(r[1:4], 3), "fov", r[8])
sys.path.insert(0, "C:/Nerodyn/wt/farm/tools")
import meta as M
for t in (142.816666, 142.816667, 142.8166666667, 142.833333, 142.8333333, 142.833334):
    print(t, np.round(M.basis(t)[0], 7), np.round(M.basis(t)[3], 7))
