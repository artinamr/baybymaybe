"""bands.py <wav> <from s of the film> <a z> [<a z> ...]: how loud each octave is in these stretches (dB)."""
import sys, wave
import numpy as np
w = wave.open(sys.argv[1]); r = w.getframerate()
x = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, 2).astype(float) / 32768
f0 = float(sys.argv[2]); z = [float(v) for v in sys.argv[3:]]
edges = [40, 80, 160, 320, 640, 1280, 2560, 5120, 10240, 20000]
print("s of film".ljust(16) + "".join(f"{a:>8}" for a in edges[:-1]) + "     all")
for a, b in zip(z[::2], z[1::2]):
    s = x[int((a - f0) * r) : int((b - f0) * r)]
    n = len(s); F = np.abs(np.fft.rfft(s * np.hanning(n)[:, None], axis=0)) ** 2
    q = np.fft.rfftfreq(n, 1 / r)
    row = [10 * np.log10(F[(q >= lo) & (q < hi)].sum() / n / n * 8 / 3 * 2 / 2 + 1e-12) for lo, hi in zip(edges, edges[1:])]
    print(f"{a:.1f} to {b:.1f}".ljust(16) + "".join(f"{v:8.1f}" for v in row) + f"{10*np.log10((s**2).mean()+1e-12):8.1f}")
