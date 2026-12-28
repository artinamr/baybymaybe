"""wavband.py <wav> <from> <to> <step> <f0,f1> ...: how loud (dB) the score is in some bands, step by step (seconds of film; the file starts at -4)"""
import sys, wave
import numpy as np
w = wave.open(sys.argv[1]); n = w.getnframes(); r = w.getframerate()
d = np.frombuffer(w.readframes(n), dtype=np.int16).reshape(-1, 2).astype(np.float64) / 32768
a, z, st = (float(v) for v in sys.argv[2:5])
bands = [tuple(float(x) for x in b.split(",")) for b in sys.argv[5:]]
t = a
while t < z - 1e-9:
    i0, i1 = int((t + 4) * r), int((t + 4 + st) * r)
    x = d[i0:i1] * np.hanning(i1 - i0)[:, None]
    F = np.abs(np.fft.rfft(x, axis=0)) ** 2 / (i1 - i0) ** 2 * 8 / 1.5
    f = np.fft.rfftfreq(i1 - i0, 1 / r)
    print(f"{t:7.2f}", *(f"{10*np.log10(F[(f>=lo)&(f<hi)].sum()+1e-12):6.1f}" for lo, hi in bands))
    t += st
