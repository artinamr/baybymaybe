"""make.py: 96 plates that say which they are, by one grey of the whole picture and the same number in the depth: does the encoder keep them together?"""
import sys
sys.path.insert(0, "C:/Nerodyn/tools/pylib")
import cv2, numpy as np
out = "C:/Nerodyn/story-film/player/p2/plates/"
for i in range(96):
    k = (i * 37) % 96  # (in no order that a neighbour could pass for)
    cv2.imwrite(f"{out}{i:05d}.png", np.full((1080, 1920, 3), 14000 + k * 380, np.uint16), [cv2.IMWRITE_PNG_COMPRESSION, 1])
    cv2.imwrite(f"{out}{i:05d}.z.png", np.full((270, 480), 20 + 2 * k, np.uint8))
