import sys
sys.dont_write_bytecode = True
import numpy as np
from camkeys import off
k = np.load("C:/Nerodyn/story-film/player/k60.npy")
V = k[:, 1:]
# (How far each key is from the middle of its two neighbours, less what a smooth way would give: the third difference.)
third = V[3:] - 3 * V[2:-1] + 3 * V[1:-2] - V[:-3]
f = 1100
t = k[:-3, 0]
turn = 2 * np.linalg.norm(third[:, 3:7], axis=1) * f; move = np.linalg.norm(third[:, :3], axis=1) * f / 1.5
for a in range(-4, 160, 8):
    m = (t >= a) & (t < a + 8)
    print(a, f"turn {np.median(turn[m]):.4f} {turn[m].max():.3f}   place {np.median(move[m]):.4f} {move[m].max():.3f}")
