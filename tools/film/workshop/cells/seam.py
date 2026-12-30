"""The start screen's straight lamp against the way in's first picture, both real plates: python -B cells/seam.py"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/farm/tools"); sys.path.append("C:/Nerodyn/tools/pylib")
import numpy as np, cv2
import develop, keep
F = Path("C:/Nerodyn/story-film/final")
print([n for n in dir(develop) if not n.startswith("_")][:40])
