from flat import *
# the card's top edge: level, 56 mm deep. The hand slopes down to it by `slope` degrees.
outp = []
TH, LY, NR = (-6, 10, 12, 10), 30.0, 0.9
for slope, m0, mid, end in ((12, -24, (6, 8, 8, 7), (3, 4, 4, 3)), (20, -22, (8, 10, 10, 8), (4, 5, 5, 4)), (26, -16, (10, 12, 12, 10), (5, 6, 6, 5))):
    dn = np.array([np.sin(r(slope)), np.cos(r(slope)), 0.0])
    st = (m0 - 1, m0, m0 - 1, m0 - 3)
    x0 = skin_of(row_of(st, mid, end, TH, LY, NR))
    D = (x0[FG[3]] @ dn).max()
    root = fit(lambda x: D - x @ dn, mid, end, TH, LY, NR, root=st)
    row = row_of(root, mid, end, TH, LY, NR)
    x = skin_of(row)
    fw = np.array([np.cos(r(slope)), -np.sin(r(slope)), 0.0])      # (ahead, level)
    tips = [round(float((x[TIP[n]] @ fw).max()) * 1000) for n in (1, 2, 3, 4, 5)]
    side = [round(float(x[TIP[n]][:, 2].mean()) * 1000) for n in (1, 2, 3, 4, 5)]
    off = [round(float((D - x[FG[n]] @ dn).min()) * 1000, 1) for n in (1, 2, 3, 4, 5)]
    laid = []
    for n in (2, 3, 4, 5):
        q = (x[FG[n]] @ fw)[(D - x[FG[n]] @ dn) < 0.0030]
        laid.append(round(float(np.ptp(q)) * 1000) if len(q) else 0)
    print("slope", slope, "roots", np.round(root, 1), "wrist", round(D * 1000), "mm above the edge; tips ahead of the wrist", tips, "to the thumb's side", side, "off", off, "laid down over (mm)", laid)
    outp.append((slope, row, D, dn, fw, x))
ims = []
for slope, row, D, dn, fw, x in outp:
    x = x[:]
    y = np.stack([-x[:, 2], x @ fw, D - x @ dn], 1)        # (x to the right, y ahead, z up from the edge)
    m = y[TIP[3]][:, 1].max()
    a, b = m - 0.050, m + 0.006
    edge = [([[-0.2, a, 0], [0.2, a, 0], [0.2, b, 0], [-0.2, b, 0]], (246, 240, 226)), ([[-0.2, a, 0], [0.2, a, 0], [0.2, a, -0.2], [-0.2, a, -0.2]], (232, 226, 212))]
    ims += [draw(y, (-0.55, 0.80, -0.20), (0, 0, 1), others=edge, scale=1700), draw(y, (-1.0, 0.0, -0.05), (0, 0, 1), others=edge[:1], scale=1700)]
o = Image.new("RGB", (520 * 3, 1040))
for i, a in enumerate(ims): o.paste(a, (520 * (i // 2), 520 * (i % 2)))
o.save("C:/Nerodyn/story-film/out/day/flat.jpg", quality=90)
