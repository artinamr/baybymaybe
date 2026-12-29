"""feed.py <threads>: how many large plates a second the encoder develops, and the memory it needs for it."""
import sys, time, ctypes, ctypes.wintypes as w
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film")
import encode as E
from pathlib import Path
class PMC(ctypes.Structure):
    _fields_ = [("cb", w.DWORD), ("PageFaultCount", w.DWORD)] + [(n, ctypes.c_size_t) for n in ("Peak", "Working", "a", "b", "c", "d", "Pagefile", "PeakPagefile")]
def mem():
    c = PMC(); c.cb = ctypes.sizeof(c)
    k = ctypes.windll.kernel32; k.GetCurrentProcess.restype = ctypes.c_void_p
    ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(k.GetCurrentProcess()), ctypes.byref(c), c.cb)
    return c.Peak / 1e6
dev = E.Develop("C:/Nerodyn/wt/farm/tools/develop.py", int(sys.argv[1]))
fs = [Path("C:/Nerodyn/story-film/out/hiA/006500.png"), Path("C:/Nerodyn/story-film/out/hiA/110817.png")] * 6
src = E.Plates(fs, [6.5 + i for i in range(12)], 60, dev)
a = time.time(); n = 0
for b in src.feed(0, 12): n += len(b)
b = time.time()
print(f"{sys.argv[1]} threads: {(b - a) / 12:.2f} s a plate, the most memory {mem():.0f} MB")
