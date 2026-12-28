"""takemeta.py <film folder> <folder with a newer film.json>: the newer one's tracks (not its pictures) into the first; then throw out files nobody names."""
import json, sys
from pathlib import Path
a, b = Path(sys.argv[1]), Path(sys.argv[2])
A, B = (json.loads((x / "film.json").read_text(encoding="utf-8")) for x in (a, b))
for k in ("map", "focus", "lamp", "dust", "parallax", "creep", "spots", "counts", "paper", "camera"):
    if A.get(k) != B.get(k):
        print("new:", k)
        if k == "camera" and k in B:
            f = B[k]["file"]
            (a / f).write_bytes((b / f).read_bytes())
        if k in B: A[k] = B[k]
(a / "film.json").write_text(json.dumps(A, separators=(",", ":")), encoding="utf-8")
text = json.dumps(A)
n = 0
for f in (a / "film").iterdir():
    if f.name not in text:
        n += f.stat().st_size
        f.unlink()
print(f"{n / 1e6:.1f} MB of files nobody names thrown out")
