"""
The simulated clothes (take_*.npy, 32 bit floats: moments x points x 3) packed without losing a single bit, and back.
    python pack_takes.py pack FILE.npy ...        writes FILE.npy.xz beside it, reads it back and compares every bit; leaves FILE.npy where it is
    python pack_takes.py unpack FILE.npy.xz ...   writes FILE.npy again
How: of every number (taken as a whole number) only what the two moments before do not foretell is written, and of that only the difference to
the point beside it; x, y and z apart, their four bytes apart, then xz. About half the size.
"""
import json
import lzma
import os
import sys
import time
import numpy as np

I = np.int32


def pack(f):
    x = np.load(f, mmap_mode="r")
    assert x.dtype == np.float32 and x.ndim == 3 and x.shape[2] == 3
    out, a, b = f + ".xz.new", np.zeros(x.shape[1:], I), np.zeros(x.shape[1:], I)
    with lzma.open(out, "wb", preset=2) as o:
        o.write((json.dumps(list(x.shape)) + "\n").encode())
        for c in x:
            c = np.ascontiguousarray(c).view(I)
            d = c - (a + a - b)                                 # (all of it runs over at the ends, and back again when unpacked)
            d[1:] -= d[:-1].copy()
            z = ((d << 1) ^ (d >> 31)).view(np.uint32)          # small differences, up or down, are small numbers
            o.write(np.ascontiguousarray(z.T).reshape(-1).astype("<u4").view(np.uint8).reshape(-1, 4).T.tobytes())
            a, b = c, a
    y = unpack(out, save=False)
    same = y.shape == x.shape and all(np.array_equal(p.view(I), np.ascontiguousarray(q).view(I)) for p, q in zip(y, x))
    if same:
        os.replace(out, f + ".xz")
    return same, os.path.getsize(f), os.path.getsize(f + ".xz" if same else out)


def unpack(f, save=True):
    with lzma.open(f, "rb") as o:
        shape = json.loads(o.readline())
        x, n = np.empty(shape, np.float32), int(shape[1])
        a, b = np.zeros(shape[1:], I), np.zeros(shape[1:], I)
        for i in range(shape[0]):
            z = np.ascontiguousarray(np.frombuffer(o.read(12 * n), np.uint8).reshape(4, 3 * n).T).view("<u4").astype(np.uint32).reshape(3, n).T
            d = np.cumsum((z >> 1).astype(I) ^ -(z & 1).astype(I), axis=0, dtype=I)
            c = d + (a + a - b)
            x[i] = c.view(np.float32)
            a, b = c, a
        assert not o.read(1)
    if save:
        np.save(f[:-3] + ".tmp.npy", x)
        os.replace(f[:-3] + ".tmp.npy", f[:-3])
    return x


if __name__ == "__main__":
    for f in sys.argv[2:]:
        t = time.time()
        if sys.argv[1] == "pack":
            same, a, b = pack(f)
            print("%s  %.1f MB -> %.1f MB, every bit the same: %s  (%.0f s)" % (f, a / 1e6, b / 1e6, same, time.time() - t), flush=True)
            if not same:
                sys.exit(1)
        else:
            print(f, "->", f[:-3], unpack(f).shape, "%.0f s" % (time.time() - t), flush=True)
