"""Film seconds of a place in the scroll (the page's own table).   pt.py P ..."""
import sys
SP = [(18.0, 19.8, 98, 108), (19.8, 21.8, 108, 120), (21.8, 23.8, 120, 131), (23.8, 25.8, 131, 143), (25.8, 28.0, 143, 156)]
for p in map(float, sys.argv[1:]):
    for a, b, s, e in SP:
        if a <= p <= b:
            print(p, "=", round(s + (p - a) / (b - a) * (e - s), 2)); break
