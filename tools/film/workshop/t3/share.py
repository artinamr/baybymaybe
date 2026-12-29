"""share.py: how heavy the stretches with real plates are beside the whole film, taken from the preview's own streams (to reckon a film from a stretch)."""
import json, struct
from pathlib import Path
P = Path("C:/Nerodyn/story-film/player/p3/site/story")
F = json.loads((P / "film.json").read_text())
fps, lead = F["fps"], F.get("lead", 0)
print("pictures a second", fps, "lead", lead, "frames", F["frames"])
for s in F["streams"]:
    size = {}
    for f, b, first in s["chunks"]:
        d = (P / f).read_bytes()
        _, a, n, at = struct.unpack_from("<4sIII", d, 0)
        for i, v in enumerate(struct.unpack_from(f"<{n}I", d, 16)):
            size[a + i] = v & 0x7fffffff
    whole = [size[k] for k in sorted(size)]
    mean = sum(whole) / len(whole)
    row = []
    for t in (17.0, 106.4, 131.5):
        ks = [k for k in size if t - 0.4 <= (k - lead) / fps < t + 1.2]
        row.append(sum(size[k] for k in ks) / len(ks) / mean)
    night = [size[k] for k in size if 0 <= (k - lead) / fps < 80]; day = [size[k] for k in size if (k - lead) / fps >= 100]
    print(f"{s['name']:9s} mean {mean / 1024:5.1f} KB a picture; 17.0 s {row[0]:.2f}, 106.4 s {row[1]:.2f}, 131.5 s {row[2]:.2f} of it; night {sum(night) / len(night) / mean:.2f}, day {sum(day) / len(day) / mean:.2f}")
