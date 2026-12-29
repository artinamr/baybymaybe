# ticks.py <wav> <from s of film> <first> <step> <count> [skip]: how far a run of ticks stands out of what is round it, band by band (just after each against just before it)
import sys, wave
import numpy as np
f, t0, a, step, n = sys.argv[1], *map(float, sys.argv[2:6]); n = int(n); skip = [int(x) for x in sys.argv[6].split(",")] if len(sys.argv) > 6 else []
w = wave.open(f); r = w.getframerate(); ch = w.getnchannels()
x = np.frombuffer(w.readframes(w.getnframes()), {2: np.int16, 4: np.int32}[w.getsampwidth()]).reshape(-1, ch).astype(float)
x /= {2: 32768.0, 4: 2147483648.0}[w.getsampwidth()]
m = x.mean(1); L = int(0.03 * r); win = np.hanning(L)
spec = lambda s: np.abs(np.fft.rfft(m[int(s * r):int(s * r) + L] * win)) ** 2
hz = np.fft.rfftfreq(L, 1 / r)
ts = [a + i * step - t0 for i in range(n) if i not in skip]
on, off = np.mean([spec(t + 0.004) for t in ts], 0), np.mean([spec(t - 0.034) for t in ts], 0)
for lo, hi in ((300, 600), (600, 900), (900, 1300), (1300, 1700), (1700, 2300), (2300, 3200), (3200, 4500), (4500, 6500), (6500, 9000)):
    k = (hz >= lo) & (hz < hi)
    print(f"{lo:5d} to {hi:5d} Hz: {10 * np.log10(on[k].mean() / off[k].mean()):5.1f} dB over what was there   (it: {10 * np.log10(on[k].mean()):.0f})")
