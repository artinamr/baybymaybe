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


def apart(x, over=4.0):
    """
    A quiet recording told apart in two: what stands out of its own noise (somebody calls, far off), and that noise by itself
    (the air it was recorded in). Moment by moment and pitch by pitch: what is `over` times as strong as is usual there begins
    to count as a call, what is twice that is one.
    """
    n = 2048
    _, _, z = signal.stft(x, RATE, "hann", n, n - n // 8)
    a = np.abs(z) + 1e-12
    usual = np.median(a, 1, keepdims=True)
    m = np.clip(a / usual / over - 1, 0, 1)
    # (Its edges in pitch and time are soft: what is cut out sharply rings.)
    for axis, k in ((0, 5), (1, 9)):
        w = np.hanning(k + 2)[1:-1]
        m = np.apply_along_axis(lambda v: np.convolve(v, w / w.sum(), "same"), axis, m)
    back = lambda y: signal.istft(y, RATE, "hann", n, n - n // 8)[1][: len(x)]
    return {"call": back(z * np.minimum(1, 1.5 * m)), "air": back(z * np.minimum(1, 1.5 * usual / a))}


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


def even(x, a, z, flat):
    """Its loudness evened out from `a` to `z` (no breathing from one round to the next), and gently up to there."""
    w = int(0.25 * RATE) | 1
    e = np.sqrt(np.maximum(1e-14, signal.fftconvolve(x**2, np.hanning(w) / np.hanning(w).sum(), "same")))
    g = np.clip((np.exp(np.mean(np.log(e[a:z]))) / e) ** flat, 0.4, 2.5)
    r = int(min(0.4 * RATE, a))
    m = np.ones(len(x))
    if r > 0:
        m[a - r : a] = 1 + (g[a] - 1) * ramp(r)
    m[a:] = g[a:]
    return x * m


def quicker(x, speaks, a, z):
    """
    A bow that takes its time: what comes before the last `speaks` seconds of its way to half its strength (6 dB under what
    it has between `a` and `z`) is cut off. Gives back the sound, and how much of it went (seconds).
    """
    w = int(0.02 * RATE)
    e = np.sqrt(np.maximum(1e-14, signal.fftconvolve(x[:z] ** 2, np.ones(w) / w, "same")))
    i = int(np.argmax(e > 0.5 * float(np.median(e[a:z]))))
    cut = max(0, i - int(speaks * RATE))
    return x[cut:], cut / RATE


def like(a, b):
    return float(np.sum(a * b) / (math.sqrt(float(np.sum(a * a) * np.sum(b * b))) + 1e-12))


def round_and_round(x, a, parts, cross=0.3, spread=0.4, flat=0.85):
    """
    Some stretches of x, about so many seconds long each (`parts`), the first beginning at sample `a` or a little after. Where
    one ends and the next begins there is a turning point, and all turning points sound the same: the moment round the first
    of them is laid over the others, melting in and out (`cross` seconds each way), where they are most alike anyway. So it
    can go from any turning point to any other without a seam: a held note never needs to go the same round twice (band.ts).
    Gives back (the whole up to the last turning point and a little beyond it; the turning points; how alike they were).
    The page lays the 20 ms on either side of them over each other once more after decoding (band.ts `ready`), so that not
    even the coder's own noise has a step in it.
    """
    X = int(cross * RATE)
    a = max(a, X + 2)
    if flat:
        x = even(x, a - X, min(len(x), a + int((sum(parts) + spread * len(parts)) * RATE) + X), flat)
    t = x[a - X : a + X].copy()
    y = x.copy()
    fo, fi = ramp(X)[::-1], ramp(X)
    points, alike = [a], []
    for n in parts:
        lo, hi = points[-1] + int((n - spread) * RATE), min(len(x) - X - 2, points[-1] + int((n + spread) * RATE))
        seg = x[lo - X : hi + X]
        # The moment round the first against every place it could be.
        c = signal.fftconvolve(seg, t[::-1], "valid")
        p = np.concatenate([[0], np.cumsum(seg**2)])
        q = np.sqrt(np.maximum(1e-14, (p[2 * X :] - p[: -2 * X]) * float(np.sum(t * t))))
        m = min(len(c), len(q))
        k = int(np.argmax(c[:m] / q[:m]))
        j = lo + k
        alike.append(float(c[k] / q[k]))
        # (Alike: the two add up by their size; unlike: by their power.)
        for own, laid, out, into, at in ((x[j - X : j], t[:X], fo, fi, j - X), (x[j : j + X], t[X:], fi, fo, j)):
            g = 1 / np.sqrt(out**2 + into**2 + 2 * max(0.0, like(own, laid)) * out * into)
            y[at : at + X] = (own * out + laid * into) * g
        points.append(j)
    return y[: points[-1] + int(0.012 * RATE)], points, min(alike)


def heard(x, near, inharmonic=False, window=None):
    """
    A note's own frequency by the turning of its partials' phases: each of the first six is brought down to nought, and how
    fast what is left turns, weighted by how strong it is at each moment, is how far off it is. (A second way of measuring
    what `pitch` measures by the peaks of a spectrum.)
    """
    t = np.arange(len(x)) / RATE
    got = []
    for k in range(1, 7):
        f = near * k
        if f > 9000:
            break
        z = x * np.exp(-2j * np.pi * f * t)
        w = min(int(RATE * max(6 / near, window or 0)), len(x) // 3)
        h = np.hanning(w)
        s = max(1, w // 16)
        z = signal.fftconvolve(z, h / h.sum(), "valid")[::s]
        got.append((k, f + float(np.angle(np.sum(z[1:] * np.conj(z[:-1])))) * RATE / (2 * np.pi * s), float(np.sqrt(np.mean(np.abs(z) ** 2)))))
    top = max(g[2] for g in got)
    got = [g for g in got if g[2] > 0.05 * top]
    k, v, w = (np.array([g[i] for g in got], float) for i in range(3))
    v = v / k
    if inharmonic and len(got) > 2:
        # (A struck string's partials are stretched, see `pitch`.)
        r = w**0.5
        A = np.stack([np.ones_like(k), k * k], 1) * r[:, None]
        c, *_ = np.linalg.lstsq(A, v * v * r, rcond=None)
        return math.sqrt(c[0]) * math.sqrt(1 + 0.5 * max(0.0, c[1] / c[0]) * float(np.sum(r * k * k) / np.sum(r)))
    return float(np.sum(w * v) / np.sum(w))


def voted(x, near):
    """
    A plucked note's frequency: every peak within a half-tone of one of its first five partials has a vote, as strong as it is,
    and where most of the votes lie close together, there it is. (Not led astray by the thump of the body, or by a player who
    is out.) Back: the frequency, and the share of all votes that lie within 20 cents of it.
    """
    n = 1 << 17
    s = np.abs(np.fft.rfft(x * np.hanning(len(x)), n))
    f = np.fft.rfftfreq(n, 1 / RATE)
    votes = []
    for k in range(1, 6):
        if near * k > 8000:
            break
        a, b = np.searchsorted(f, [near * k * 2 ** (-110 / 1200), near * k * 2 ** (110 / 1200)])
        q = s[a:b]
        i = np.arange(1, len(q) - 1)
        i = i[(q[i] > q[i - 1]) & (q[i] >= q[i + 1])]
        votes += [(1200 * math.log2(f[a + j] / (near * k)), q[j]) for j in i]
    c, w = (np.array([v[i] for v in votes]) for i in (0, 1))
    c, w = c[w > 0.05 * w.max()], w[w > 0.05 * w.max()]
    at = np.arange(-100, 100.5, 0.5)
    m = at[int(np.argmax((w[None] * np.exp(-0.5 * ((at[:, None] - c[None]) / 10) ** 2)).sum(1)))]
    close = np.abs(c - m) < 20
    return near * 2 ** (float(np.sum(w[close] * c[close]) / np.sum(w[close])) / 1200), float(w[close].sum() / w.sum())


def tuned(x, to, start=0.12, length=1.5, near=None, how="struck"):
    """
    Bent so that it sounds the note `to` (a number, 60 is C4), measured from `start` seconds after it begins, for `length`.
    Gives back the sound and how far off it was (cents). `how`: struck (a string's stretched partials), held, plucked, or a
    bell (a tubular bell's note is an octave under its strongest low partial).
    """
    o = onset(x)
    f0 = hz(to)

    def measure(y):
        a = onset(y) + int(start * RATE)
        seg = y[a : a + int(length * RATE)]
        if how == "plucked":
            return voted(seg, f0)[0]
        if how == "bell":
            low = signal.butter(4, [1.7 * f0, 2.4 * f0], "band", fs=RATE, output="sos")
            return heard(signal.sosfiltfilt(low, seg), 2 * f0, window=0.2) / 2
        f = pitch(seg, near or f0, inharmonic=how == "struck")[0]
        # (Many bows, and vibrato: two ways of measuring say it a cent or two apart. Between the two.)
        return math.sqrt(f * heard(seg, f0, window=0.25)) if how == "held" and start > 0.2 else f

    f = measure(x)
    off = 1200 * math.log2(f / f0)
    r = f0 / f
    # (Measured again once it is bent, and put right by what is left.)
    some = x[: o + int(1.1 * (start + length + 0.3) * RATE)]
    for _ in range(2):
        r *= f0 / measure(bend(some, r))
    return bend(x, r), off
