"""
Finds the single blows in a recording of a thing, so that clean ones can be cut out of it.

    python hits.py <file> [--gap 0.25] [--top 14] [--from s] [--to s]

For each: when it begins, how loud its peak is over the noise before it, how long it rings (to -40 dB), where its middle
is (Hz), how much of it lies under 300 Hz, its strongest partial, and how long until the next one.
"""
import sys

import numpy as np

from ears import RATE, db, envelope, name, read


def hits(x, gap=0.25, rate=RATE):
    m = x.mean(0)
    # (High-passed: rumble hides the blows.)
    from scipy import signal
    h = signal.sosfilt(signal.butter(2, 150, "high", fs=rate, output="sos"), m)
    e = envelope(h, 2, rate)
    floor = np.percentile(e, 20) + 1e-9
    n = int(gap / 0.002)
    out = []
    i = 5
    while i < len(e) - 5:
        # A blow: much louder than just before.
        before = e[max(0, i - 8) : i].mean() + 1e-9
        if e[i] > 4 * before and e[i] > 6 * floor:
            w = e[i : i + 15]
            top = w.max()
            j = i
            while j > 1 and e[j - 1] > 0.05 * top and e[j - 1] < e[j]:
                j -= 1
            out.append([j * 0.002, top])
            i += max(8, n // 4)
        else:
            i += 1
    # Near ones belong together: the loudest speaks for them.
    res = []
    for t, v in out:
        if res and t - res[-1][0] < gap * 0.5:
            continue
        res.append([t, v])
    rows = []
    for k, (t, v) in enumerate(res):
        nxt = res[k + 1][0] if k + 1 < len(res) else x.shape[1] / rate
        a = int(t * rate)
        room = min(nxt - t, 2.5)
        seg = m[a : a + int(room * rate)]
        if len(seg) < 800:
            continue
        pk = np.abs(seg[: int(0.05 * rate)]).max()
        pre = m[max(0, a - int(0.08 * rate)) : max(1, a - 200)]
        noise = np.sqrt(np.mean(pre**2)) if len(pre) > 100 else 1e-9
        ee = envelope(seg, 4, rate)
        q = np.argmax(ee)
        under = np.where(ee[q:] < ee[q] * 0.01)[0]
        ring = (under[0] * 0.004) if len(under) else room
        s = np.abs(np.fft.rfft(seg[: int(min(room, 0.35) * rate)] * np.hanning(int(min(room, 0.35) * rate))[: len(seg)], 1 << 16)) ** 2
        f = np.fft.rfftfreq(1 << 16, 1 / rate)
        cen = float((s * f).sum() / s.sum())
        low = float(s[f < 300].sum() / s.sum())
        g = f[int(np.argmax(s * (f > 60)))]
        rows.append((t, db(pk), db(pk / (noise + 1e-9)), ring, cen, low, g, nxt - t))
    return rows


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = {a[i][2:]: a[i + 1] for i in range(len(a) - 1) if a[i].startswith("--")}
    files = [v for i, v in enumerate(a) if not v.startswith("--") and (i == 0 or not a[i - 1].startswith("--"))]
    for f in files:
        x = read(f)
        t0, t1 = float(opt.get("from", 0)), float(opt.get("to", 1e9))
        rows = [r for r in hits(x, float(opt.get("gap", 0.25))) if t0 <= r[0] < t1]
        best = sorted(rows, key=lambda r: -min(r[2], 60) - 8 * min(r[7], 1))[: int(opt.get("top", 14))]
        print(f"{f}: {x.shape[0]} ch, {x.shape[1] / RATE:.1f} s, {len(rows)} blows")
        for t, pk, snr, ring, cen, low, g, nx in sorted(best):
            print(f"  {t:8.3f} s  peak {pk:6.1f}  over noise {snr:5.1f}  rings {ring:5.2f}  middle {cen:6.0f}  low {low:4.2f}  partial {g:6.0f} ({name(69 + 12 * np.log2(max(g, 1) / 440))})  next {nx:5.2f}")
