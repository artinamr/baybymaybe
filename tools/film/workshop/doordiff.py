import json, sys
a, b = (json.load(open(p)) for p in sys.argv[1:3])
for size in a:
    if size not in b:
        continue
    d = []
    for k, v in a[size].items():
        w = b[size][k]
        if v == w:
            continue
        if isinstance(v, list) and isinstance(w, list) and k != "after":
            m = [round(y - x, 1) for x, y in zip(v, w)]
            if max(map(abs, m)) > 0.15:
                d.append(f"{k} {m}")
        else:
            d.append(f"{k} {v} -> {w}")
    print(size, "same" if not d else "; ".join(d))
