"""The film's camera without Blender: its file's keys up to 13 s (what comes later hangs on things that need Blender)."""
import re, types
import numpy as np
def load(path="C:/Nerodyn/wt/farm/film/camera.py"):
    src = open(path, encoding="utf-8").read()
    # (keys measured from Sam's tile, and anything imported for them, are left out)
    keep = []
    for line in src.splitlines():
        if re.match(r"rel\(", line) or re.match(r"import (sam|timeline|newline)", line) or re.match(r"\s+import newline", line): continue
        keep.append(line)
    m = types.ModuleType("camera")
    m.SM = types.SimpleNamespace(at=lambda t: [np.zeros(3)])
    m.TM = types.SimpleNamespace()
    class Any:
        def __getattr__(self, k): return Any()
        def __call__(self, *a, **k): return np.zeros(3)
        def __getitem__(self, k): return 0.0
        def __float__(self): return 0.0
    m.NL = Any()
    code = "\n".join(keep)
    try: exec(compile(code, path, "exec"), m.__dict__)
    except Exception as e:
        print("stopped at:", repr(e)); raise
    return m
