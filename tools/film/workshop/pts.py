import sys, numpy as np
from PIL import Image
a, b = [np.asarray(Image.open(p).convert("RGB")).astype(np.float32) for p in sys.argv[1:3]]
d = np.abs(a - b) @ np.array([.3, .59, .11])
boxes = []
for _ in range(6):
    y, x = np.unravel_index(d.argmax(), d.shape)
    print(int(x), int(y), round(float(d[y, x]), 1), a[y, x].astype(int).tolist(), b[y, x].astype(int).tolist())
    boxes.append((x, y)); d[max(0, y - 12):y + 12, max(0, x - 12):x + 12] = 0
s, z = 28, 8
o = Image.new("RGB", (6 * (2 * s * z // 2 + 6), 2 * (s * z + 6)), (200, 0, 120))
for i, (x, y) in enumerate(boxes):
    for j, p in enumerate(sys.argv[1:3]):
        c = Image.open(p).convert("RGB").crop((x - s // 2, y - s // 2, x + s // 2, y + s // 2)).resize((s * z, s * z), Image.NEAREST)
        o.paste(c, (i * (s * z + 6), j * (s * z + 6)))
o.save(sys.argv[3])
