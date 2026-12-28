import sys, numpy as np
from PIL import Image, ImageDraw
Z = np.load("C:/Nerodyn/story-film/tree/parts.npz")
S = 0.62; BX, BY = 28.2, 3.35
tV = Z["tV"].astype(float) * S; bV = Z["bV"].astype(float) * S; bP = Z["bP"]; n = np.bincount(bP); limb = bV[n[bP] > 400]; twig = bV[n[bP] <= 400][::3]; foot = Z["foot"] * S
K = 42; E = np.array([24.0, -13.0, 4.8]); 
def view(deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a)
    W = lambda V: np.stack([BX + V[:, 0] * c - V[:, 1] * s, BY + V[:, 0] * s + V[:, 1] * c, 0.9 + V[:, 2]], 1)
    im = np.full((13 * K, 20 * K, 3), 255, np.float32)
    def put(P, col, al):
        d = P - E; z = d[:, 1]; k = 16.4 / z       # as seen, brought to the tree's own depth
        x, h = E[0] + d[:, 0] * k, E[2] + d[:, 2] * k
        i, j = ((13.2 - h) * K).astype(int), ((x - 16) * K).astype(int); ok = (i >= 0) & (i < im.shape[0]) & (j >= 0) & (j < im.shape[1])
        np.add.at(im, (i[ok], j[ok]), -np.array(col) * al)
    put(W(foot), (30, 70, 10), 0.9); put(W(twig), (120, 130, 150), 0.05); put(W(limb), (110, 140, 150), 0.12); put(W(tV), (110, 150, 160), 0.12)
    I = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)); D = ImageDraw.Draw(I)
    # the line, front and back, and the bubble
    pt = lambda x, y, z: ((E[0] + (x - E[0]) * 16.4 / (y - E[1]) - 16) * K, (13.2 - (E[2] + (z - E[2]) * 16.4 / (y - E[1]))) * K)
    path = [(x, 0.75) for x in np.linspace(14, 27.5, 30)] + [(27.5 + 2.75 * np.cos(t), 3.35 + 2.6 * np.sin(t)) for t in np.linspace(-np.pi / 2, np.pi / 2, 30)] + [(x, 5.95) for x in np.linspace(27.5, 14, 30)]
    for z in (3.35, 3.87): D.line([pt(x, y, z) for x, y in path], fill=(80, 40, 255), width=2)
    b = [pt(24.3 - 1.81, 3.35, 4.2), pt(24.3 + 1.81, 3.35, 7.02)]; D.rectangle([b[0][0], b[1][1], b[1][0], b[0][1]], outline=(255, 0, 0), width=3); D.text((8, 8), str(deg), fill=(255, 0, 0))
    return I
ims = [view(int(d)) for d in sys.argv[2:]]
c = 2; w, h = ims[0].size; T = Image.new("RGB", (c * w, (len(ims) + 1) // 2 * h))
for i, m in enumerate(ims): T.paste(m, (i % c * w, i // c * h))
T.save(sys.argv[1]); print(T.size)
