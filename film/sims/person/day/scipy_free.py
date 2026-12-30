"""How far every pixel is from a mask (0 in it), as far as `most`, in plain numpy: exact, row by row and then column by column."""
import numpy as np


def edt(m, most=40):
    """Straight distance in pixels to the nearest True, no more than `most` (99 where there is nothing that near)."""
    h, w = m.shape
    big = 1e6
    # along the rows
    x = np.arange(w)[None]
    last = np.where(m, x, -big)
    last = np.maximum.accumulate(last, 1)
    nxt = np.where(m, x, big)
    nxt = np.minimum.accumulate(nxt[:, ::-1], 1)[:, ::-1]
    d = np.minimum(x - last, nxt - x).astype(float)
    d2 = np.minimum(d, big) ** 2
    out = d2.copy()
    for k in range(1, most + 1):
        out[k:] = np.minimum(out[k:], d2[:-k] + k * k)
        out[:-k] = np.minimum(out[:-k], d2[k:] + k * k)
    out = np.sqrt(out)
    return np.where(out > most, 99.0, out)
