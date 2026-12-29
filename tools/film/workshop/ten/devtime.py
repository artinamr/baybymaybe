"""devtime.py <plate> <seconds>: how long the studio's developing of one plate takes at its size, and the most memory it needs."""
import sys, time, ctypes, ctypes.wintypes as w
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film")
import encode as E
import numpy as np
class PMC(ctypes.Structure):
    _fields_ = [("cb", w.DWORD), ("PageFaultCount", w.DWORD)] + [(n, ctypes.c_size_t) for n in ("Peak", "Working", "a", "b", "c", "d", "Pagefile", "PeakPagefile")]
def mem():
    c = PMC(); c.cb = ctypes.sizeof(c)
    k = ctypes.windll.kernel32; k.GetCurrentProcess.restype = ctypes.c_void_p
    ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(k.GetCurrentProcess()), ctypes.byref(c), c.cb)
    return c.Peak / 1e6
dev = E.Develop("C:/Nerodyn/wt/farm/tools/develop.py", 1)
f, t = sys.argv[1], float(sys.argv[2])
print("ready", round(mem()), "MB")
for i in range(3):
    a = time.time(); p = dev.by.read16(f); b = time.time(); d = np.clip(dev.by.develop(p, t), 0, 1).astype(np.float32); c = time.time(); q = (d * 65535 + 0.5).astype("<u2").tobytes(); e = time.time()
    print(p.shape, p.dtype, d.dtype, f"read and held {b - a:.2f} s, developed {c - b:.2f}, packed {e - c:.2f}; the most memory {mem():.0f} MB", flush=True)
