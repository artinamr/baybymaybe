"""light.py <folder> <first> <last>: how light each picture is, whole and in nine parts, one line a picture (to see what flickers)."""
import sys, os
import numpy as np
from PIL import Image
D, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
lin = np.where(np.arange(256) / 255 <= 0.04045, np.arange(256) / 255 / 12.92, ((np.arange(256) / 255 + 0.055) / 1.055) ** 2.4)
for n in range(a, b + 1):
    f = f"{D}/{n:05d}.jpg"
    if not os.path.exists(f): print(n, "missing"); continue
    p = np.asarray(Image.open(f).convert("RGB").resize((192, 108), Image.BOX))
    L = (lin[p] * [0.2126, 0.7152, 0.0722]).sum(axis=2)
    nine = [L[i * 36:(i + 1) * 36, j * 64:(j + 1) * 64].mean() for i in range(3) for j in range(3)]
    print(n, f"{n / 30:.3f} s", f"{L.mean():.3f}", " ".join(f"{x:.2f}" for x in nine))
