from base import *
from flat import *
import newline as NL
B = NL.BTN
print("button middle", np.round(B["c"], 4), "right", np.round(B["right"], 3), "up", np.round(B["up"], 3), "out", np.round(B["out"], 3))
TH, LY, NR = (-12, 8, 8, -14), 30.0, 0.75
FULL = {n: FG[n] for n in FG}
FOR = {n: np.where(sum(part(f"f{n}{m}") for m in (2, 3)) > 0.75)[0] for n in (2, 3, 4, 5)}
RAD = 0.1060
def dome(p):
    """How far off the cushion points are (p: right, up, out from the button's middle); off its rim there is nothing."""
    q = np.hypot(p[:, 0], p[:, 1])
    hgt = np.where(q < RAD - 1e-4, 0.015 * np.maximum(1 - (q / RAD) ** 2, 0) ** 0.8, np.where(q < 0.1190, 0.0042, -0.05))       # (the cup's lip stands 4 mm)
    return p[:, 2] - hgt
def place(x, slope, az, ahead, side, up):
    """The hand's axes put over the button: `ahead` where its wrist is behind the middle, `side` to the right, up off its plane."""
    s, a = r(slope), r(az)
    F = np.array([np.sin(a) * np.cos(s), np.cos(a) * np.cos(s), -np.sin(s)])
    N = (np.array([0, 0, -1.0]) - F * np.sin(s)) / np.cos(s)
    T = np.cross(F, N)
    return x @ np.stack([F, N, T]) + np.array([side, -ahead, up])
best = []
ims = []
for slope, m0, mid, end, ahead in ((-5, -20, (12, 14, 14, 12), (5, 6, 6, 5), 0.140), (-3, -20, (14, 16, 16, 14), (6, 7, 7, 6), 0.140), (-5, -20, (10, 12, 12, 10), (4, 5, 5, 4), 0.134)):
    root = np.array([m0, m0 + 1, m0 + 1, m0 + 2], float)
    az, side = 4.0, -0.006
    for _ in range(3):
        x = skin_of(row_of(root, mid, end, TH, LY, NR))
        up = 0.06
        d = dome(place(x, slope, az, ahead, side, up))
        up -= d[PALM].min() + 0.0012
        H_ = lambda q: dome(place(q, slope, az, ahead, side, up))
        import flat
        flat.FG.update(FOR)
        root = fit(H_, mid, end, TH, LY, NR, root=root)
        flat.FG.update(FULL)
        root = np.clip(root, -30, 5)
    row = row_of(root, mid, end, TH, LY, NR)
    x = skin_of(row); p = place(x, slope, az, ahead, side, up); d = dome(p) * 1000
    print("up %.4f" % up, "slope", slope, "roots", np.round(root, 1), "wrist %.0f mm before the middle, %.0f mm off its plane" % (ahead * 1000, up * 1000), "off the glass: palm %.1f" % d[PALM].min(), [round(float(d[FG[n]].min()), 1) for n in (1, 2, 3, 4, 5)], "heel over the lip %.1f" % (1000 * (p[PALM, 2] - 0.004)[(np.hypot(p[PALM, 0], p[PALM, 1]) > 0.106) & (np.hypot(p[PALM, 0], p[PALM, 1]) < 0.119)].min()), "tips at", [round(float(p[TIP[n], 1].max()) * 1000) for n in (2, 3, 4, 5)])
    a = np.linspace(0, 2 * np.pi, 60)
    ring = np.stack([RAD * np.cos(a), RAD * np.sin(a), 0 * a], 1)
    # as the film sees it: from behind them, a little from the left and above (in the button's own axes)
    e = P.unit(np.array([11.75, -0.85, 1.99]) - np.array([8.97, -9.77, 3.6]))
    look = np.array([e @ B["right"], e @ B["up"], e @ B["out"]]); zz = np.array([B["right"][2], B["up"][2], B["out"][2]])
    ims += [draw(p, look, zz, others=[(ring, (110, 90, 245))], scale=1700), draw(p, (1.0, 0.0, 0.0), (0, 0, 1), others=[(ring + [0, 0, 0.001], (110, 90, 245)), ([[0, y_, 0.015 * max(1 - (y_ / RAD) ** 2, 0) ** 0.8] for y_ in np.linspace(-RAD, RAD, 40)], (110, 90, 245))], scale=1700)]
    best.append((slope, az, ahead, side, up, root, mid, end))
o = Image.new("RGB", (520 * 3, 1040))
for i, a in enumerate(ims): o.paste(a, (520 * (i // 2), 520 * (i % 2)))
o.save("C:/Nerodyn/story-film/out/day/flat2.jpg", quality=90)
