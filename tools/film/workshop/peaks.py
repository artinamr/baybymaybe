"""peaks.py <wav> [dB]: where the score is loudest: every second of film whose peak is above so many dB, and its loudness"""
import sys, wave
import numpy as np
w = wave.open(sys.argv[1]); n = w.getnframes(); r = w.getframerate()
d = np.frombuffer(w.readframes(n), dtype=np.int16).reshape(-1, 2).astype(np.float64) / 32768
lim = float(sys.argv[2]) if len(sys.argv) > 2 else -6
off = float(sys.argv[3]) if len(sys.argv) > 3 else -4
out = []
for k in range(n // r + 1):
    x = d[k * r:(k + 1) * r]
    if not len(x): break
    p = 20 * np.log10(np.abs(x).max() + 1e-9); m = 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)
    if p > lim: out.append(f"{k + off:.0f}s {p:.1f}/{m:.0f}")
print(f"seconds with a peak over {lim} dB (peak/mean):", len(out)); print("  ".join(out))
q = np.sort(np.abs(d).max(axis=1))
print("99.9% of all samples are under", round(20 * np.log10(q[int(len(q) * .999)]), 1), "dB; 99%:", round(20 * np.log10(q[int(len(q) * .99)]), 1))
