"""
HOW MUCH OF THE PICTURE IS LEFT WHERE LEAST IS. (encode.py, --floor)

An encoder spends its bytes where they buy most, and a mean over a stretch says that all is well while the blossom of a
tree in full motion has gone soft. So the worst counts here, not the mean: the picture is cut into fields of 64 x 64
points, and of every picture only the worst tenth of them is looked at; of a stretch only the worst quarter of its pictures.

What is measured is how much of what is drawn in a field is still there: its structure, point against point, as in SSIM, in
blocks of 8 x 8 (1: all of it; 0: something else is there). Of the brightness, as it is coded: with the shadows lifted, so
what is faint in the dark counts as it does for the eye.
"""

import numpy as np

# Changed here, everything that was judged by it is judged anew.
MADE = 1
# What the eye doesn't see of a structure: a hundredth and a bit of the whole range (as in SSIM; 0.03 of it, squared).
FAINT = (0.03 * 1023) ** 2


def blocks(y):
    """A brightness (h, w) in blocks of 8 x 8: (rows, columns, 64)."""
    h, w = y.shape[0] // 8 * 8, y.shape[1] // 8 * 8
    return y[:h, :w].reshape(h // 8, 8, w // 8, 8).transpose(0, 2, 1, 3).reshape(h // 8, w // 8, 64)


def fields(a, b):
    """Of two brightnesses (ten bits): for every field of 64 x 64 points, how much of `a` is left in `b`."""
    a, b = blocks(a.astype(np.float32)), blocks(b.astype(np.float32))
    a -= a.mean(2, keepdims=True)
    b -= b.mean(2, keepdims=True)
    both = 2 * np.einsum("ijk,ijk->ij", a, b) / 64 + FAINT
    each = (np.einsum("ijk,ijk->ij", a, a) + np.einsum("ijk,ijk->ij", b, b)) / 64 + FAINT
    s = both / each
    h, w = s.shape
    # (The last row of fields is as high as what is left: 1080 is not sixteen and a bit of 64.)
    rows = [s[i : i + 8] for i in range(0, h, 8) if h - i >= 4]
    return np.array([[r[:, j : j + 8].mean() for j in range(0, w, 8) if w - j >= 4] for r in rows])


def worst(f, share=0.1):
    """The mean of the worst tenth."""
    v = np.sort(np.ravel(f))
    return float(v[: max(1, round(len(v) * share))].mean())


def left(pairs):
    """Of a stretch, as (as it was, as it is) for some of its pictures: the worst quarter of what is left in their worst fields."""
    got = [worst(fields(a, b)) for a, b in pairs]
    return worst(got, 0.25), got
