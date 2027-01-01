"""
WHERE THE PICTURE IS READ. (encode.py, --reads)

What a reader looks at are the names on the cards, and they are what an encoder gives least to: a block full of dark strokes
on white is busy, so it is coded more coarsely than the bare wall beside it, and while the camera travels "Priya" goes to fluff
and the plaster keeps its grain. So the print is looked at by itself (`left`), and where too little of it is left the blocks it
stands in, and no others, are made finer (`graph`: a region of interest, for x264 and x265). In the fastest stretch of the film
fifteen per cent more bytes bring what eighty would if the whole picture were made finer.

Print is, here: thin dark strokes on ground that is bright and even. It takes some joints and edges for print as well. That does
no harm: they get a few bytes, and only in cells whose print is in need.
"""

import numpy as np

# Changed here, everything that was made by it is made anew.
MADE = 1
# Blocks of so many points: the encoders' own.
N = 16
# What the eye doesn't see of a stroke: as in faith.py.
FAINT = (0.03 * 1023) ** 2


def spread(a, op):
    """The largest (or smallest) of the nine by nine points around each."""
    for k in (0, 1):
        b = np.pad(a, [(4, 4) if k == i else (0, 0) for i in (0, 1)], mode="edge")
        for by in (1, 2, 4, 1):
            b = op(b[:-by], b[by:]) if k == 0 else op(b[:, :-by], b[:, by:])
        a = b
    return a


def blocks(y):
    """A picture (h, w) in blocks: (rows, columns, N * N)."""
    h, w = y.shape[0] // N * N, y.shape[1] // N * N
    return y[:h, :w].reshape(h // N, N, w // N, N).transpose(0, 2, 1, 3).reshape(h // N, w // N, N * N)


def where(y):
    """Of a brightness in ten bits, as it is coded: in which blocks is there print? (rows, columns)"""
    y = np.clip(y.astype(np.int16) - 64, 0, 876)
    dark = blocks(spread(spread(y, np.maximum), np.minimum) - y)
    b = blocks(y)
    at = N * N * 7 // 10
    ground = np.partition(b, at, axis=2)[..., at][..., None]
    even = (b > ground * 0.94).mean(2)
    strokes = (dark > ground * 0.16).mean(2)
    return (ground[..., 0] > 0.42 * 876) & (even > 0.5) & (strokes > 0.015) & (strokes < 0.35)


def kept(a, b, at):
    """How much of the print in the blocks `at` of `a` is still there in `b`, point against point (as in SSIM), where it is worst: a tenth is no better than this."""
    a, b = blocks(a)[at].astype(np.float32), blocks(b)[at].astype(np.float32)
    a -= a.mean(1, keepdims=True)
    b -= b.mean(1, keepdims=True)
    return float(np.quantile((2 * (a * b).mean(1) + FAINT) / ((a * a).mean(1) + (b * b).mean(1) + FAINT), 0.1))


def left(each):
    """Of a stretch, as what is left of the print in some of its pictures (None: there is too little of it to count): the mean of the worst quarter."""
    v = sorted(x for x in each if x is not None)
    return float(np.mean(v[: max(1, round(len(v) / 4))])) if v else 1.0


def boxes(masks, every=4):
    """The blocks with print as boxes (x, y, w, h, in blocks), for every so many pictures together: what moves is somewhere else in each of them."""
    out = []
    for g in range(0, len(masks), every):
        m = np.any(masks[g : g + every], axis=0)
        got, going = [], {}
        for r in range(m.shape[0] + 1):
            row = m[r] if r < m.shape[0] else np.zeros(m.shape[1], bool)
            d = np.flatnonzero(np.diff(np.concatenate([[0], row.astype(np.int8), [0]])))
            now = {(p, q): going.pop((p, q), r) for p, q in zip(d[::2].tolist(), d[1::2].tolist())}
            got += [(p, top, q - p, r - top) for (p, q), top in going.items()]
            going = now
        out.append(got)
    return out


def graph(src, dst, groups, steps, bits, every=4):
    """ffmpeg's filters from `src` to `dst` that say so to the encoder: these boxes so many steps of quality finer."""
    by, k = -steps / (51 + 6 * (bits - 8)), range(len(groups))
    some = (
        f"[i{g}]trim=start_frame={g * every}:end_frame={(g + 1) * every},setpts=PTS-STARTPTS"
        + "".join(f",addroi={x * N}:{y * N}:{w * N}:{h * N}:{by:.4f}" for x, y, w, h in groups[g])
        + f"[o{g}]"
        for g in k
    )
    return ";".join([f"{src}split={len(groups)}" + "".join(f"[i{g}]" for g in k), *some, "".join(f"[o{g}]" for g in k) + f"concat=n={len(groups)}{dst}"])
