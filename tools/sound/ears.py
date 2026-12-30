"""
What the sound tools share: reading any recording (through ffmpeg), and measuring it: how loud, how noisy, how it
begins and dies, and its exact pitch. Nothing here plays a sound: it is all numbers.

    FFMPEG   the folder of ffmpeg, if it isn't on the path
    PYLIB    where scipy is, if python doesn't find it by itself
"""
import math
import os
import re
import subprocess
import sys

for p in (os.environ.get("PYLIB"), "C:/Nerodyn/tools/pylib"):
    if p and os.path.isdir(p) and p not in sys.path:
        sys.path.append(p)
import numpy as np
from scipy import signal

RATE = 48000
_FF = os.environ.get("FFMPEG", "C:/Nerodyn/tools/ffmpeg/ffmpeg-n8.1-latest-win64-gpl-8.1/bin")
FFMPEG = os.path.join(_FF, "ffmpeg") if os.path.isdir(_FF) else "ffmpeg"
NAMES = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6, "Gb": 6, "G": 7, "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}


def read(path, rate=RATE, start=None, length=None):
    """A recording as float samples, channels first: (channels, n)."""
    head = subprocess.run([FFMPEG, "-hide_banner", "-i", path], capture_output=True, text=True, errors="replace").stderr
    m = re.search(r"Audio: .*?, (\d+) Hz, ([^,]+),", head)
    kind = m.group(2) if m else "stereo"
    ch = 1 if kind.startswith("mono") or kind.startswith("1 ") else 2
    cut = (["-ss", str(start)] if start else []) + (["-t", str(length)] if length else [])
    raw = subprocess.run([FFMPEG, "-v", "error", *cut, "-i", path, "-ac", str(ch), "-ar", str(rate), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<f4").astype(np.float64).reshape(-1, ch).T


def midi(name):
    """A note's number from its name as the libraries write it: C4 is 60."""
    m = re.fullmatch(r"([A-G][#b]?)(-?\d)", name)
    return NAMES[m.group(1)] + 12 * (int(m.group(2)) + 1)


def name(m):
    return ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"][int(round(m)) % 12] + str(int(round(m)) // 12 - 1)


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def db(x):
    return 20 * math.log10(max(1e-12, x))


def rms(x):
    return float(np.sqrt(np.mean(np.square(x)))) if len(x) else 0.0


def envelope(x, ms=10, rate=RATE):
    """How loud it is, a step every `ms`."""
    n = int(rate * ms / 1000)
    k = len(x) // n
    return np.sqrt(np.mean(x[: k * n].reshape(k, n) ** 2, axis=1))


def onset(x, rate=RATE, under=30):
    """The sample at which it begins: the first that comes within `under` dB of its first strong peak, walked back to the quiet before it."""
    e = envelope(x, 2, rate)
    if not len(e):
        return 0
    top = e[: max(1, int(len(e) * 0.6))].max()
    i = int(np.argmax(e > top * 10 ** (-under / 20)))
    return int(i * rate * 0.002)


def harmonics(x, f0, rate=RATE, n=10):
    """The exact places and strengths of the partials near the multiples of f0 (a long window, padded, its peaks fitted by a parabola)."""
    w = np.hanning(len(x))
    size = 1 << int(math.ceil(math.log2(len(x))) + 2)
    s = np.abs(np.fft.rfft(x * w, size))
    out = []
    for k in range(1, n + 1):
        f = f0 * k
        if f > rate * 0.45:
            break
        a, b = int(f * 0.985 * size / rate), int(f * 1.018 * size / rate) + 2
        if b - a < 3:
            continue
        i = a + int(np.argmax(s[a:b]))
        if 0 < i < len(s) - 1 and s[i] > 0:
            la, lb, lc = np.log(s[i - 1] + 1e-15), np.log(s[i] + 1e-15), np.log(s[i + 1] + 1e-15)
            d = 0.5 * (la - lc) / (la - 2 * lb + lc) if la - 2 * lb + lc else 0
            out.append((k, (i + d) * rate / size, float(s[i])))
    return out


def rough(x, rate=RATE, lo=25, hi=4500):
    """About how high it is (Hz): the first strong repeat of its shape."""
    x = x - x.mean()
    n = 1 << int(math.ceil(math.log2(len(x) * 2)))
    # (Whitened a little, so that one strong partial doesn't speak for the note.)
    s = np.fft.rfft(x * np.hanning(len(x)), n)
    p = np.abs(s) ** 1.1
    r = np.fft.irfft(p, n)[: len(x)]
    r /= r[0] + 1e-15
    a, b = int(rate / hi), min(len(r) - 2, int(rate / lo))
    seg = r[a:b]
    best = seg.max()
    # The first peak nearly as good as the best.
    for i in range(1, len(seg) - 1):
        if seg[i] > 0.88 * best and seg[i] >= seg[i - 1] and seg[i] >= seg[i + 1]:
            return rate / (a + i)
    return rate / (a + int(np.argmax(seg)))


def pitch(x, near=None, rate=RATE, inharmonic=False):
    """
    The note's own frequency. `near`: about what it should be (Hz). For strings that are struck the partials are stretched:
    f_n = n f sqrt(1 + B n^2) is fitted to them, and what is given back is the fundamental the ear hears from them all.
    """
    f = near or rough(x, rate)
    for _ in range(2):
        hs = harmonics(x, f, rate, 8 if f > 100 else 14)
        if not hs:
            return f, 0.0
        top = max(h[2] for h in hs)
        hs = [h for h in hs if h[2] > top * 0.03]
        k = np.array([h[0] for h in hs], float)
        v = np.array([h[1] for h in hs]) / k
        w = np.array([h[2] for h in hs]) ** 0.5
        if inharmonic and len(hs) > 2:
            # v^2 = f^2 (1 + B k^2): a straight line in k^2.
            A = np.stack([np.ones_like(k), k * k], 1) * w[:, None]
            c, *_ = np.linalg.lstsq(A, v * v * w, rcond=None)
            f1 = math.sqrt(max(1e-9, c[0]))
            B = c[1] / c[0]
            # What is heard as its pitch lies between the first and the stronger of the next partials.
            f = float(np.sum(w * v) / np.sum(w)) if B < 0 else float(f1 * math.sqrt(1 + B * float(np.sum(w * k * k) / np.sum(w)) * 0.5))
        else:
            B = 0.0
            f = float(np.sum(w * v) / np.sum(w))
    return f, B


def cents(f, m):
    return 1200 * math.log2(f / hz(m))


def loudness(x, rate=RATE):
    """How loud it is to the ear (LUFS, of what stands above its own gate): K-weighted. x: (channels, n) or (n,)."""
    x = np.atleast_2d(x)
    # (ITU-R BS.1770's two filters, for this rate.)
    def shelf():
        f0, g, q = 1681.974450955533, 3.999843853973347, 0.7071752369554196
        k = math.tan(math.pi * f0 / rate)
        vh, vb = 10 ** (g / 20), 10 ** (g / 20 * 0.4996667741545416)
        a0 = 1 + k / q + k * k
        return np.array([(vh + vb * k / q + k * k) / a0, 2 * (k * k - vh) / a0, (vh - vb * k / q + k * k) / a0]), np.array([1, 2 * (k * k - 1) / a0, (1 - k / q + k * k) / a0])

    def high():
        f0, q = 38.13547087602444, 0.5003270373238773
        k = math.tan(math.pi * f0 / rate)
        a0 = 1 + k / q + k * k
        return np.array([1.0, -2.0, 1.0]), np.array([1, 2 * (k * k - 1) / a0, (1 - k / q + k * k) / a0])

    y = x
    for b, a in (shelf(), high()):
        y = signal.lfilter(b, a, y, axis=-1)
    n, hop = int(0.4 * rate), int(0.1 * rate)
    if y.shape[1] < n:
        y = np.pad(y, ((0, 0), (0, n - y.shape[1])))
    p = np.array([np.sum(np.mean(y[:, i : i + n] ** 2, axis=1)) for i in range(0, y.shape[1] - n + 1, hop)])
    l = -0.691 + 10 * np.log10(np.maximum(p, 1e-15))
    keep = p[l > -70]
    if not len(keep):
        return -99.0
    gate = -0.691 + 10 * math.log10(keep.mean()) - 10
    keep = p[l > max(-70, gate)]
    return -0.691 + 10 * math.log10(keep.mean())


def true_peak(x):
    """The highest it goes between the samples, too (4 times as many)."""
    x = np.atleast_2d(x)
    top = 0.0
    for d in x:
        for i in range(0, len(d), 1 << 18):
            top = max(top, float(np.abs(signal.resample_poly(d[max(0, i - 64) : i + (1 << 18) + 64], 4, 1)).max()))
    return top
