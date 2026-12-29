"""shine.py <numbers..>: what the shine's colours are: is it (0.04 grey) or (the colour of a metal), or anything between?"""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/farm/film")
import numpy as np, pack
for k in sys.argv[1:]:
    a = pack.unpack(f"C:/Nerodyn/story-film/surfaces/rests/{int(k):05d}.g.jxl").astype(np.float32) / 65535
    h = a.shape[0] // 4
    m, s, n, l = [a[i * h:(i + 1) * h] for i in range(4)]
    M, S = m ** 2, s ** 2
    Y = S.max(-1)
    print(k, a.shape, "shine: part under .03", round(float((Y < .03).mean()), 3), " .03-.06", round(float(((Y >= .03) & (Y < .06)).mean()), 3), " .06-.15", round(float(((Y >= .06) & (Y < .15)).mean()), 3), " over", round(float((Y >= .15).mean()), 3))
    met = Y >= .15
    if met.any():
        c = S[met] / Y[met][:, None]
        print("   metals: colour (g/r, b/r) deciles", np.round(np.quantile(S[met][:, 1] / S[met][:, 0], [.05, .25, .5, .75, .95]), 2), np.round(np.quantile(S[met][:, 2] / S[met][:, 0], [.05, .25, .5, .75, .95]), 2), " their matt colour, brightest", np.round(np.quantile(M[met].max(-1), [.5, .9, .99]), 3))
    print("   last: r (rough)", np.round(np.quantile(l[..., 0], [0, .1, .5, .9, 1]), 2), " g (near)", np.round(np.quantile(l[..., 1], [0, .1, .5, .9, 1]), 3), " b", np.round(np.quantile(l[..., 2], [0, .5, 1]), 3))
    ln = np.linalg.norm(n * 2 - 1, axis=-1); print("   facing: length", np.round(np.quantile(ln, [0, .01, .05, .5, 1]), 3), " towards us (z)", np.round(np.quantile(n[..., 2] * 2 - 1, [0, .01, .1, .5]), 2))
