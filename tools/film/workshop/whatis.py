"""whatis.py <film.json>...: what a published film holds."""
import json, sys, os, datetime
for p in sys.argv[1:]:
    d = json.load(open(p, encoding="utf-8"))
    print(p, datetime.datetime.fromtimestamp(os.path.getmtime(p)).strftime("%d %b %H:%M"), "id", d["id"], "fps", d["fps"], "frames", d["frames"], "lead", d.get("lead"), "way", d.get("way"), "deep", d.get("deep"))
    print("  streams", [(s["name"], round(s["bytes"] / 1e6, 1), len(s["chunks"]), s["crf"], s["gop"]) for s in d["streams"]], "tape", (d.get("tape") or {}).get("bytes"))
    print("  door", {k: (v if not isinstance(v, (list, dict)) else len(v)) for k, v in (d.get("door") or {}).items()}, "rest", len((d.get("rest") or {}).get("items", [])), "camera", d.get("camera", {}).get("file"), "ungrade", bool(d.get("ungrade")), "keys", sorted(d.keys()))
