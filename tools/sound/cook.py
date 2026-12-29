"""
What is done to a recording on its way into a pack: bent to pitch, cut, faded, filtered, made to go round without a seam,
set to one loudness. (bank.py uses these; recipe.py says what is done to which.)
"""
import math

from ears import RATE, hz, onset, pitch, rms  # (First: it knows where scipy is.)

import numpy as np
from scipy import signal


def one(x):
    """One channel of a recording: both together where they agree, else the stronger (two that don't agree would thin each other out)."""
    if len(x) == 1:
        return x[0].copy()
    a, b = x[0], x[1]
    c = float(np.sum(a * b) / (math.sqrt(float(np.sum(a * a) * np.sum(b * b))) + 1e-12))
    if c > 0.5:
        return (a + b) / 2
    return (a if rms(a) >= rms(b) else b).copy()


def sieve(x, low=None, high=None, order=2):
    """`low`: nothing under it (Hz); `high`: nothing over it."""
    if low:
        x = signal.sosfilt(signal.butter(order, low, "high", fs=RATE, output="sos"), x)
    if high:
        x = signal.sosfilt(signal.butter(order, high, "low", fs=RATE, output="sos"), x)
    return x


def shelf(x, f, gain, high=True):
    """Everything over (or under) `f` turned by `gain` dB (a gentle step, RBJ's)."""
    A = 10 ** (gain / 40)
    w = 2 * math.pi * f / RATE
    c, s = math.cos(w), math.sin(w)
    al = s / 2 * math.sqrt(2.0)
    k = 2 * math.sqrt(A) * al
    if high:
        b = [A * ((A + 1) + (A - 1) * c + k), -2 * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - k)]
        a = [(A + 1) - (A - 1) * c + k, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - k]
    else:
        b = [A * ((A + 1) - (A - 1) * c + k), 2 * A * ((A - 1) - (A + 1) * c), A * ((A + 1) - (A - 1) * c - k)]
        a = [(A + 1) + (A - 1) * c + k, -2 * ((A - 1) + (A + 1) * c), (A + 1) + (A - 1) * c - k]
    return signal.lfilter(np.array(b) / a[0], np.array(a) / a[0], x)


def tame(x, k):
    """What sticks out (a drop close by) is rounded off: nothing goes much over `k` times the sound's own strength."""
    top = k * rms(x)
    return top * np.tanh(x / top)


def bend(x, r):
    """Played `r` times as fast (and that much higher). Four times the samples first, then a cubic between them."""
    if abs(r - 1) < 1e-6:
        return x.copy()
    if r > 1.02:
        x = signal.sosfiltfilt(signal.butter(8, min(0.98, 0.94 / r), "low", output="sos"), x)
    up = signal.resample_poly(np.pad(x, 64), 4, 1)
    n = int(len(x) / r)
    at = (np.arange(n) * r + 64) * 4
    i = at.astype(np.int64)
    t = at - i
    i = np.clip(i, 1, len(up) - 3)
    a, b, c, d = up[i - 1], up[i], up[i + 1], up[i + 2]
    return b + 0.5 * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a)))


def ramp(n):
    return 0.5 - 0.5 * np.cos(np.pi * np.arange(n) / max(1, n))


def fades(x, ins=0.003, outs=0.05):
    x = x.copy()
    a, b = int(ins * RATE), int(min(outs, len(x) / RATE) * RATE)
    if a > 1:
        x[:a] *= ramp(a)
    if b > 1:
        x[-b:] *= ramp(b)[::-1]
    return x


def ear(x):
    """x as the ear weighs it (ITU's K)."""
    b1, a1 = [1.53512485958697, -2.69169618940638, 1.19839281085285], [1.0, -1.69065929318241, 0.73248077421585]
    b2, a2 = [1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621]
    return signal.lfilter(b2, a2, signal.lfilter(b1, a1, x))


def loud(x, window=0.4):
    """How loud it gets: the loudest `window` seconds of it (LUFS)."""
    y = ear(np.pad(x, (0, int(window * RATE)))) ** 2
    c = np.concatenate([[0], np.cumsum(y)])
    n = int(window * RATE)
    return -0.691 + 10 * math.log10(max(1e-12, float(((c[n:] - c[:-n]) / n).max())))


def level(x, to=-23.0, top=-1.5, window=0.4):
    """Set to one loudness (its loudest moment), its peak never over `top` dB."""
    g = 10 ** ((to - loud(x, window)) / 20)
    pk = float(np.abs(x).max()) * g
    return x * g * min(1.0, 10 ** (top / 20) / max(pk, 1e-9))


def round_and_round(x, a, n, cross=0.35, spread=0.6, flat=0.85):
    """
    A stretch of x, about `n` seconds long and beginning at sample `a` or a little after, that goes round without a seam. Its
    end melts into what came before its beginning; where exactly it ends is chosen so that the two are most alike there.
    Gives back (the whole up to the loop's end and a little beyond it, which is the loop's beginning again; start; end; how alike).
    What leads up to the start is also what leads up to the end: the page lays the last 20 ms of the one over the other once
    more after decoding (band.ts `seam`), so that not even the coder's own noise has a step in it.
    """
    X = int(cross * RATE)
    x = x.copy()
    a = max(a, X + 2)
    # Its loudness evened out from there on (no breathing from one round to the next).
    if flat:
        w = int(0.25 * RATE) | 1
        e = np.sqrt(np.maximum(1e-14, signal.fftconvolve(x**2, np.hanning(w) / np.hanning(w).sum(), "same")))
        z = min(len(x), a + int((n + spread) * RATE) + X)
        mean = np.exp(np.mean(np.log(e[a - X : z])))
        g = (mean / e) ** flat
        g = np.clip(g, 0.4, 2.5)
        w0 = a - X
        r = int(min(0.4 * RATE, w0))
        m = np.ones(len(x))
        if r > 0:
            m[w0 - r : w0] = 1 + (g[w0] - 1) * ramp(r)
        m[w0:] = g[w0:]
        x *= m
    lo, hi = a + int((n - spread) * RATE), min(len(x) - 2, a + int((n + spread) * RATE))
    t = x[a - X : a]
    seg = x[lo - X : hi]
    # How alike: the template against every place it could end.
    c = signal.fftconvolve(seg, t[::-1], "valid")
    p = np.concatenate([[0], np.cumsum(seg**2)])
    q = np.sqrt(np.maximum(1e-14, (p[X:] - p[:-X]) * float(np.sum(t * t))))
    m = min(len(c), len(q))
    r = c[:m] / q[:m]
    k = int(np.argmax(r))
    b = lo + k
    like = float(r[k])
    fo, fi = ramp(X)[::-1], ramp(X)
    # (Alike: the two add up by their size; unlike: by their power.)
    g = 1 / np.sqrt(fo**2 + fi**2 + 2 * max(0.0, like) * fo * fi)
    y = x[:b].copy()
    y[b - X : b] = (x[b - X : b] * fo + t * fi) * g
    over = int(0.012 * RATE)
    y = np.concatenate([y, y[a : a + over]])
    return y, a, b, like


def tuned(x, to, start=0.12, length=1.5, near=None, inharmonic=False):
    """Bent so that it sounds the note `to` (a number, 60 is C4). Gives back the sound and how far off it was (cents)."""
    o = onset(x)
    a = o + int(start * RATE)
    seg = x[a : a + int(length * RATE)]
    f, _ = pitch(seg, near or hz(to), inharmonic=inharmonic)
    off = 1200 * math.log2(f / hz(to))
    return bend(x, hz(to) / f), off
