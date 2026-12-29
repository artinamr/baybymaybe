import re
import sys
for f in sys.argv[1:]:
    R = [(int(m[2]) / int(m[3]) * 100, float(m[1]), int(m[2])) for m in re.finditer(r"^\s*([\d.]+)\s+(\d+) of\s+(\d+) px", open(f, encoding="utf-8", errors="replace").read(), re.M)]
    print(f, "worst:", ["%.2f %% (%d px) at %.1f" % (a, c, b) for a, b, c in sorted(R, reverse=True)[:5]])
