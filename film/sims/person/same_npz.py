"""Are two .npz files the same? same_npz.py a.npz b.npz (largest difference of every array)"""
import sys
import numpy as np
a, b = np.load(sys.argv[1]), np.load(sys.argv[2])
print("only in one:", sorted(set(a.files) ^ set(b.files)))
for k in a.files:
    if k in b.files:
        x, y = a[k], b[k]
        if x.shape != y.shape:
            print(k, "shapes", x.shape, y.shape)
        elif x.dtype.kind in "US":
            print(k, "same" if (x == y).all() else "DIFFERENT")
        else:
            d = float(np.abs(x.astype(float) - y.astype(float)).max()) if x.size else 0.0
            print(k, x.shape, "largest difference %.3g" % d)
