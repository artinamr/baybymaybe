"""
WHAT LIES UNDER THE PICTURE in every coded frame: how near everything is (the light of it), and how far each thing goes by
itself in a sixtieth of a second (its two colours). With both the page moves two neighbouring pictures to any moment between
them, instead of fading the one into the other (components/story/film/glsl.ts, MOVE and TO_MOVE).

THE LIGHT: 0 (far) to 1 (near) over the range an encoder has for light, 480 x 270. What is near is given one cell more ground
than it has, for an encoder spills across every edge, and there it is the near thing that must win; then all of it is made
a little softer, so there is nothing hard to ring on.

THE COLOURS: 240 x 135, one for every four cells, and always what the nearest thing in them does: across in the first (blue
less light), down in the second (red less light), right and down being more. They hold the root of it, so that small moves
are fine and large ones coarse:

    c = sign(v) * sqrt(min(|v| / 256, 1))        v: points of a picture 1920 wide, in a sixtieth of a second
    128 + 112 c in eight bits, 512 + 448 c in ten; nothing goes: the middle

HOW THEY LIE. An encoder's frame has no room for 480 x 270 in one piece, so it is cut into four, side by side: 68 rows each,
the last one shorter. What an encoder spills across the edge between two of them must not be seen as a line across the
picture's middle: each piece's own first row is repeated above it, its last one below.

The film at 1280 x 720 has them two thirds as large: 320 x 180, in pieces of 46 rows; colours 160 x 90.
"""
import numpy as np

# (How it is made: another number here, and everything is encoded anew.)
MADE = "one cell wider, soft 0.6, moves by the root of 256"
DW, DH = 480, 270
TOP = 256.0
SOFT = 0.6


def points(raw):
    """The studio's pictures of the moves (tools/moves.py: sixteen bits, 32768 and 64 a point; across in the red, down in the green) as points."""
    return (raw[..., :2].astype(np.float32) - 32768) / 64


def code(v):
    return np.sign(v) * np.sqrt(np.minimum(np.abs(v) / TOP, 1))


def nearest(best, own, k):
    """Of every k x k cells, what the nearest one of them does."""
    h, w = DH // k, DW // k
    a = best.reshape(h, k, w, k).transpose(0, 2, 1, 3).reshape(h, w, k * k)
    b = own.reshape(h, k, w, k, 2).transpose(0, 2, 1, 3, 4).reshape(h, w, k * k, 2)
    return np.take_along_axis(b, a.argmax(-1)[..., None, None], 2)[:, :, 0]


def soft(p, sigma=SOFT):
    a = np.exp(-(np.arange(-2, 3) ** 2) / (2 * sigma * sigma)).astype(np.float32)
    a /= a.sum()
    q = np.pad(p, ((2, 2), (0, 0)), "edge")
    p = sum(a[i] * q[i : i + p.shape[0]] for i in range(5))
    q = np.pad(p, ((0, 0), (2, 2)), "edge")
    return sum(a[i] * q[:, i : i + p.shape[1]] for i in range(5))


def third(p):
    """Two for every three, each the mean of what it covers."""
    q = p.reshape(-1, 3, p.shape[1])
    p = np.stack([(2 * q[:, 0] + q[:, 1]) / 3, (q[:, 1] + 2 * q[:, 2]) / 3], 1).reshape(-1, p.shape[1])
    q = p.reshape(p.shape[0], -1, 3)
    return np.stack([(2 * q[..., 0] + q[..., 1]) / 3, (q[..., 1] + 2 * q[..., 2]) / 3], -1).reshape(p.shape[0], -1)


class Under:
    """One picture's strip, for any size of the film. `z`: how near everything is (0..1, 270 x 480); `v`: how far each thing goes (points; None: nothing is known of that)."""

    def __init__(self, z, v=None):
        z = z.astype(np.float32)
        best = z.copy()
        own = v.copy() if v is not None else None
        c = np.pad(z, 1, "edge")
        q = np.pad(v, ((1, 1), (1, 1), (0, 0)), "edge") if own is not None else None
        for y in range(3):
            for x in range(3):
                n = c[y : y + DH, x : x + DW]
                m = n > best + 0.004
                best = np.where(m, n, best)
                if own is not None:
                    own[m] = q[y : y + DH, x : x + DW][m]
        self.light = np.clip(soft(best), 0, 1)
        self.best, self.own = best, own

    def lay(self, shape, bits):
        """Its rows as bytes: all of the light, then the first colour, then the second."""
        (cw, ch), (dw, dh) = shape.coded, shape.depth
        room, step = ch - shape.size[1], 1 << (bits - 8)
        small = dw != DW
        light = third(self.light) if small else self.light
        planes = [(16 + 219 * light) * step]
        if self.own is None:
            planes += [None, None]
        else:
            c = (128 + 112 * code(nearest(self.best, self.own, 3 if small else 2))) * step
            planes += [c[..., 0], c[..., 1]]
        out = []
        for i, p in enumerate(planes):
            k = 2 if i else 1
            page = np.full((room // k, cw // k), (128 if i else 16) * step, np.float32)
            if p is not None:
                rows, guard, w = shape.rows // k, shape.guard // k, dw // k
                for j in range(4):
                    a = p[j * rows : (j + 1) * rows]
                    page[:, j * w : (j + 1) * w] = np.concatenate([np.repeat(a[:1], guard, 0), a, np.repeat(a[-1:], room // k - guard - len(a), 0)])
            out.append(np.clip(np.floor(page + 0.5), 0, (256 << (bits - 8)) - 1).astype(np.uint8 if bits == 8 else "<u2").tobytes())
        return b"".join(out)
