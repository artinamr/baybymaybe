"""How far the film's curve on grey differs from rest to rest (what the lamp adds goes through it): python -B cells/curves.py"""
import sys, importlib.util
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/farm/tools"); sys.path.append("C:/Nerodyn/tools/pylib")
import numpy as np
import handlamp as by
base = None
for k in (504, 721, 850, 1117, 1307, 1518, 1849, 2055, 2364, 2540, 2844, 3060, 3252, 3375, 3753, 4031, 4410, 4704, 4884, 5139, 5580):
    x, y = by.curve(k / 60)
    if base is None: base = y
    d = np.abs(y - base); i = int(d.argmax())
    # as an exposure: how many stops the curve is shifted at the middle
    mid = np.interp(0.4, base, x); now = np.interp(0.4, y, x)
    print(k, f"{k/60:6.2f} s  at most {d.max():.3f} (at light {x[i]:.2f}, {base[i]:.2f} -> {y[i]:.2f}); at the middle {now - mid:+.2f} of its scale")
